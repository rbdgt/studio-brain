import { useCallback, useEffect, useMemo, useRef, useState } from 'react';
import { Background, Controls, MiniMap, ReactFlow, useEdgesState, useNodesState } from '@xyflow/react';
import { MachineNode } from './MachineNode.jsx';
import { CableEdge } from './CableEdge.jsx';
import { CableTab, Counts, DeviceTab, FindingsTab, RigTab, Tabs } from './panels.jsx';
import { laneOffsets, obstaclesOf, routeAll, handlePoints } from './routing.js';
import { CanvasMenu, DevicePalette } from './editing.jsx';
import { ClassEditor } from './classeditor.jsx';
import { MenuBar, ShortcutsDialog } from './menu.jsx';
import { DeviceWizard } from './onboarding.jsx';
import { SIGNAL_DASH, severityClass, severityIcon } from './severity.js';
import { SheetDialog } from './sheet.jsx';

const NODE_TYPES = { machine: MachineNode };
const EDGE_TYPES = { cable: CableEdge };
const TABS = [
  ['rig', 'Rig'],
  ['device', 'Device'],
  ['cable', 'Cable'],
  ['findings', 'Findings'],
];

async function readJson(response) {
  const payload = await response.json().catch(() => ({}));
  if (!response.ok) {
    const error = new Error(payload.error || `HTTP ${response.status}`);
    error.payload = payload;
    throw error;
  }
  return payload;
}

function toFlowNodes(model) {
  return model.nodes.map((node) => ({
    id: node.unit_id,
    type: 'machine',
    position: { x: node.layout.x, y: node.layout.y },
    data: node,
    style: { width: node.size.width },
  }));
}

/**
 * Every cable as a drawn edge. Lanes and routes are decided in `drawnEdges`, from the whole rig.
 */
function toFlowEdges(model) {
  return model.edges.map((edge) => ({
    id: edge.id,
    type: 'cable',
    source: edge.from.unit_id,
    target: edge.to.unit_id,
    sourceHandle: edge.from.port_id,
    targetHandle: edge.to.port_id,
    data: edge,
    style: { strokeDasharray: SIGNAL_DASH[edge.signal] },
  }));
}

/** Where every machine sits, as the layout endpoint wants it: unit_id -> {x, y}. */
function positionsOf(drawn) {
  const positions = {};
  for (const node of drawn) {
    positions[node.id] = { x: Math.round(node.position.x), y: Math.round(node.position.y) };
  }
  return positions;
}

/** The layout schema's coordinate limit, so a far-panned view cannot be refused (schema.NodePosition). */
const LAYOUT_LIMIT = 100000;

/**
 * The middle of the visible canvas, in flow coordinates - where a machine added from the
 * palette lands. Without it the new card appears at its derived spot, which is wherever the
 * connection graph happens to put it, not where the person is looking.
 */
function canvasCentre(instance, element) {
  if (!instance || !element) return null;
  const rect = element.getBoundingClientRect();
  const point = instance.screenToFlowPosition({
    x: rect.left + rect.width / 2,
    y: rect.top + rect.height / 2,
  });
  const clamp = (value) => Math.max(-LAYOUT_LIMIT, Math.min(LAYOUT_LIMIT, Math.round(value)));
  return { x: clamp(point.x), y: clamp(point.y) };
}

function VerdictBar({ verdict, onClear }) {
  return (
    <div className={`verdict ${severityClass(verdict.severity)}`}>
      <div className="verdict-head">
        <strong>{verdict.ok ? 'legal' : 'blocked'}</strong>
        <span className="verdict-route">
          {verdict.from.unit_id}.{verdict.from.port_id} &rarr; {verdict.to.unit_id}.{verdict.to.port_id}
        </span>
        <button type="button" className="verdict-dismiss" onClick={onClear}>
          Dismiss
        </button>
      </div>
      {verdict.findings.length === 0 ? (
        <p className="muted">The validator found nothing to say about this cable.</p>
      ) : (
        <ul className="verdict-findings">
          {verdict.findings.map((finding) => (
            <li key={`${finding.code}:${finding.message}`}>
              {severityIcon(finding.severity)} <strong>{finding.code}</strong> {finding.message}
            </li>
          ))}
        </ul>
      )}
      <p className="hint">A preview only — the cable is written when you save it, and an illegal one is never written.</p>
    </div>
  );
}

export function App() {
  const [catalogue, setCatalogue] = useState(null);
  const [setupId, setSetupId] = useState(null);
  const [revision, setRevision] = useState(0);
  const [model, setModel] = useState(null);
  const [problem, setProblem] = useState(null);
  const [verdict, setVerdict] = useState(null);
  const [picked, setPicked] = useState(null);
  const [tab, setTab] = useState('rig');
  const [form, setForm] = useState(null);
  const [save, setSave] = useState(null);
  const [history, setHistory] = useState({ revision: 0, can_undo: false, can_redo: false });
  const [menuAt, setMenuAt] = useState(null);
  const [paletteOpen, setPaletteOpen] = useState(false);
  const [edgeDraft, setEdgeDraft] = useState(null);
  const [busy, setBusy] = useState(false);
  const [notice, setNotice] = useState(null);
  const [shortcutsOpen, setShortcutsOpen] = useState(false);
  const [sheetOpen, setSheetOpen] = useState(false);
  const [nodes, setNodes, onNodesChange] = useNodesState([]);
  const [edges, setEdges, onEdgesChange] = useEdgesState([]);
  const nodesRef = useRef([]);
  const flowRef = useRef(null);
  const canvasRef = useRef(null);
  const saveTimer = useRef(null);
  const saveNoteTimer = useRef(null);

  /**
   * Every cable, routed around the cards and around each other.
   *
   * The route is decided for the whole rig in one pass (`routeAll`), because a cable cannot be
   * routed alone: two cables that each dodge a machine are perfectly happy to end up on the same
   * line. Lanes come first - so cables sharing a corridor are already apart - and then each cable
   * avoids the cards and the ink already laid down, in cable-id order, which is what makes the
   * picture stable across renders, drags and undo.
   *
   * The rectangles come from the drawn nodes (measured by the browser, the model's own estimate
   * while the first frame is still unmeasured), so a cable steps aside as a machine is dragged.
   * All of it is derived on every render and stored nowhere: where a cable runs is presentation,
   * and `setups/<id>.layout.yaml` remains the only thing on disk that says how a rig is drawn.
   */
  const drawnEdges = useMemo(() => {
    const obstacles = obstaclesOf(nodes);
    const lanes = laneOffsets(
      edges.map((edge) => ({ id: edge.id, from: edge.source, to: edge.target })),
    );
    const routes = routeAll({
      cables: edges
        .filter((edge) => !edge.data?.pending)
        .map((edge) => ({
          id: edge.id,
          from: { unit: edge.source, port: edge.sourceHandle },
          to: { unit: edge.target, port: edge.targetHandle },
        })),
      obstacles,
      anchors: handlePoints(nodes),
      lanes,
    });
    return edges.map((edge) => ({
      ...edge,
      data: {
        ...edge.data,
        lane: lanes.get(edge.id) ?? 0,
        points: routes.get(edge.id) || null,
      },
    }));
  }, [edges, nodes]);

  useEffect(() => {
    nodesRef.current = nodes;
  }, [nodes]);

  useEffect(() => () => {
    if (saveTimer.current) clearTimeout(saveTimer.current);
    if (saveNoteTimer.current) clearTimeout(saveNoteTimer.current);
  }, []);

  useEffect(() => {
    let live = true;
    fetch('/api/setups')
      .then(readJson)
      .then((data) => {
        if (!live) return;
        setCatalogue(data);
        setSetupId(data.active_setup || data.setups[0]?.setup_id || null);
      })
      .catch((error) => live && setProblem(String(error)));
    return () => {
      live = false;
    };
  }, []);

  useEffect(() => {
    if (!setupId) return undefined;
    let live = true;
    fetch(`/api/setups/${encodeURIComponent(setupId)}/graph`)
      .then(readJson)
      .then((data) => {
        if (!live) return;
        setModel(data);
        setNodes(toFlowNodes(data));
        setEdges(toFlowEdges(data));
        setPicked(null);
        setTab('rig');
        setForm(null);
        setVerdict(null);
        setProblem(null);
      })
      .catch((error) => live && setProblem(String(error)));
    return () => {
      live = false;
    };
  }, [setupId, revision, setNodes, setEdges]);

  /** Dismiss a drag verdict and its ghost edge - locally, without reloading the rig. */
  const clearPreview = useCallback(() => {
    setVerdict(null);
    setEdges((current) => current.filter((edge) => !edge.data?.pending));
  }, [setEdges]);

  /** A click on the bare canvas: nothing stays selected, and no popover outlives it. */
  const clearCanvas = useCallback(() => {
    setPicked(null);
    setVerdict(null);
    setMenuAt(null);
    setEdges((current) => current.filter((edge) => !edge.data?.pending));
    setTab((current) => (current === 'device' || current === 'cable' ? 'rig' : current));
  }, [setEdges]);

  const fitView = useCallback(() => {
    flowRef.current?.fitView({ duration: 300, padding: 0.15 });
  }, []);

  /** Every write answers with the whole graph, so the canvas re-renders the server's truth. */
  const applyGraph = useCallback(
    (payload, pick = null) => {
      setModel(payload.graph);
      setNodes(toFlowNodes(payload.graph));
      setEdges(toFlowEdges(payload.graph));
      setHistory({ revision: payload.revision, can_undo: payload.can_undo, can_redo: payload.can_redo });
      setPicked(pick);
      setNotice(null);
    },
    [setNodes, setEdges],
  );

  const send = useCallback(async (method, path, body) => {
    setBusy(true);
    try {
      const response = await fetch(path, {
        method,
        headers: { 'Content-Type': 'application/json' },
        body: body === undefined ? undefined : JSON.stringify(body),
      });
      return await readJson(response);
    } finally {
      setBusy(false);
    }
  }, []);

  const rigUrl = useCallback(
    (tail = '') => `/api/setups/${encodeURIComponent(model.setup_id)}${tail}`,
    [model],
  );

  /** Write positions beside the rig - one PUT, presentation only, the rig file is never opened. */
  const saveLayout = useCallback(
    async (positions) => {
      if (!model) return;
      setSave('saving');
      try {
        const response = await fetch(`/api/setups/${encodeURIComponent(model.setup_id)}/layout`, {
          method: 'PUT',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({ positions }),
        });
        await readJson(response);
        setSave('saved');
        if (saveNoteTimer.current) clearTimeout(saveNoteTimer.current);
        saveNoteTimer.current = setTimeout(() => setSave(null), 2000);
      } catch (error) {
        setSave('failed');
        setProblem(String(error));
      }
    },
    [model],
  );

  /**
   * Save the canvas layout after a drag: positions only, beside the rig. The dragged node is
   * taken from the event so the last frame always wins; every other node comes from state.
   */
  const savePositions = useCallback(
    (node) => {
      if (!model || nodesRef.current.length === 0) return;
      const positions = positionsOf(nodesRef.current);
      if (node) {
        positions[node.id] = { x: Math.round(node.position.x), y: Math.round(node.position.y) };
      }
      if (saveTimer.current) clearTimeout(saveTimer.current);
      saveTimer.current = setTimeout(() => saveLayout(positions), 250);
    },
    [model, saveLayout],
  );

  /**
   * Create an empty rig and open it: one `setups/<setup_id>.yaml`, and nothing else. The id comes
   * from the name - the server refuses a clash rather than inventing `_2`, because ids are quoted
   * in prose - and the new rig is not made active, since "active" means the rig in the room.
   */
  const createRig = useCallback(async () => {
    const name = window.prompt('Name the new rig', '');
    if (!name || !name.trim()) return;
    try {
      const created = await send('POST', '/api/setups', { name });
      const data = await readJson(await fetch('/api/setups'));
      setCatalogue(data);
      setSetupId(created.created);
    } catch (error) {
      setNotice(String(error.message || error));
    }
  }, [send]);

  /** Re-read the rig list after a lifecycle operation; the server is the only source of it. */
  const reloadCatalogue = useCallback(async () => {
    const data = await readJson(await fetch('/api/setups'));
    setCatalogue(data);
    return data;
  }, []);

  /**
   * Copy the open rig: its file and its layout, under a new id, and open the copy. The copy is
   * never made active, because "active" means the rig the room is actually carrying.
   */
  const duplicateRig = useCallback(async () => {
    if (!model) return;
    const name = window.prompt('Name the copy', `${model.name || model.setup_id} copy`);
    if (!name || !name.trim()) return;
    try {
      const created = await send('POST', rigUrl('/duplicate'), { name: name.trim() });
      await reloadCatalogue();
      setSetupId(created.created);
    } catch (error) {
      setNotice(String(error.message || error));
    }
  }, [model, send, rigUrl, reloadCatalogue]);

  /**
   * Rename the open rig. The server moves the file, the layout and `inventory.active_setup`; a name
   * that slugs to the same id is a relabel, so the rig is reloaded in place instead of reopened.
   */
  const renameRig = useCallback(async () => {
    if (!model) return;
    const name = window.prompt('Rename this rig', model.name || model.setup_id);
    if (!name || !name.trim()) return;
    try {
      const renamed = await send('POST', rigUrl('/rename'), { name: name.trim() });
      await reloadCatalogue();
      if (renamed.setup_id === model.setup_id) setRevision((value) => value + 1);
      else setSetupId(renamed.setup_id);
    } catch (error) {
      setNotice(String(error.message || error));
    }
  }, [model, send, rigUrl, reloadCatalogue]);

  /** Delete the open rig - its file, its layout and its sheets - and open whatever is left. */
  const deleteRig = useCallback(async () => {
    if (!model) return;
    const label = model.name || model.setup_id;
    const confirmed = window.confirm(
      `Delete the rig “${label}”?\n\nIts file, its layout and its build sheets are removed. ` +
        'The canvas cannot undo this.',
    );
    if (!confirmed) return;
    try {
      await send('DELETE', rigUrl());
      const data = await reloadCatalogue();
      const next = data.setups[0]?.setup_id ?? null;
      if (!next) {
        setModel(null);
        setNodes([]);
        setEdges([]);
        setPicked(null);
      }
      setSetupId(next);
    } catch (error) {
      setNotice(String(error.message || error));
    }
  }, [model, send, rigUrl, reloadCatalogue, setNodes, setEdges]);

  const [wizard, setWizard] = useState(null);
  const createdDevice = useRef(null);

  /**
   * Open the onboarding wizard. The option lists come from the server (`GET /api/vocabulary`), so
   * the form cannot offer a connector or a category the schema does not have.
   */
  const openWizard = useCallback(async () => {
    createdDevice.current = null;
    try {
      const vocabulary = await readJson(await fetch('/api/vocabulary'));
      setWizard({ vocabulary });
    } catch (error) {
      setNotice(String(error.message || error));
    }
  }, []);

  /**
   * Create the class, then the unit - two layers, two operations. The class is the machine's spec;
   * the unit is the fact that this one exists, which is exactly what makes the palette offer it.
   *
   * A class that was created while its unit failed is remembered, so a retry adds only the unit
   * instead of asking the server to create a class that is already there.
   */
  const createMachine = useCallback(
    async ({ identity, ports, unit }) => {
      if (!createdDevice.current) {
        const device = await send('POST', '/api/devices', { identity, ports });
        createdDevice.current = device.created;
      }
      const created = await send('POST', '/api/units', {
        device_id: createdDevice.current,
        label: unit.label,
        owned: unit.owned,
      });
      createdDevice.current = null;
      setWizard(null);
      await reloadCatalogue();
      if (model) setRevision((value) => value + 1);
      setNotice(
        `${created.created} is in the inventory now — open “Add device” and it is in the list.`,
      );
      return created.created;
    },
    [send, reloadCatalogue, model],
  );

  const [classForm, setClassForm] = useState(null);

  /**
   * Open the class editor for one unit's class. The form comes from the server (`GET /api/devices/:id`),
   * which hands out only the sections it may edit plus a fingerprint; the option lists come from
   * `GET /api/vocabulary`, the schema's own.
   */
  const openClassEditor = useCallback(async (deviceId) => {
    if (!deviceId) return;
    try {
      const [deviceResponse, vocabularyResponse] = await Promise.all([
        fetch(`/api/devices/${encodeURIComponent(deviceId)}`),
        fetch('/api/vocabulary'),
      ]);
      const form = await readJson(deviceResponse);
      const vocabulary = await readJson(vocabularyResponse);
      setClassForm({ device_id: deviceId, form, vocabulary });
    } catch (error) {
      setNotice(String(error.message || error));
    }
  }, []);

  /**
   * Save the class: one `PATCH` carrying the fingerprint the form was opened with, then re-read the
   * rig - the canvas draws from the class, so a renamed port or a corrected model has to appear.
   * A refusal is thrown back into the dialog, which is where the person can act on it.
   */
  const saveClass = useCallback(
    async ({ changes }) => {
      if (!classForm) return null;
      const payload = await send('PATCH', `/api/devices/${encodeURIComponent(classForm.device_id)}`, {
        fingerprint: classForm.form.fingerprint,
        ...changes,
      });
      setClassForm(null);
      setNotice(
        `${payload.device_id}: the class was rewritten (${payload.changed.join(', ')}). Other blocks are untouched.`,
      );
      if (model) setRevision((value) => value + 1);
      return payload;
    },
    [classForm, send, model],
  );

  /**
   * Land a newly added card where the person is looking, not at its derived spot, and save that one
   * position (item 64b).
   */
  const landCard = useCallback(
    async (unitId) => {
      const spot = canvasCentre(flowRef.current, canvasRef.current);
      if (!spot) return;
      setNodes((drawn) =>
        drawn.map((node) => (node.id === unitId ? { ...node, position: spot } : node)),
      );
      await saveLayout({ [unitId]: spot });
    },
    [saveLayout, setNodes],
  );

  const addDevice = useCallback(
    async (unitId) => {
      if (!model) return;
      try {
        applyGraph(await send('POST', rigUrl('/participants'), { unit_id: unitId }));
        setPaletteOpen(false);
        setMenuAt(null);
        await landCard(unitId);
      } catch (error) {
        setNotice(String(error.message || error));
      }
    },
    [model, send, rigUrl, applyGraph, landCard],
  );

  /**
   * A class the studio knows but the inventory has no unit for: create the unit (layer 2), then add
   * it to the rig. Two steps because they are two facts - a machine exists, and it is in this rig -
   * and the palette invents neither.
   */
  const addUnitOfClass = useCallback(
    async (deviceId) => {
      if (!model) return;
      try {
        const created = await send('POST', '/api/units', { device_id: deviceId });
        await addDevice(created.created);
        setNotice(`${created.created}: a new unit of ${deviceId}, now in this rig.`);
      } catch (error) {
        setNotice(String(error.message || error));
      }
    },
    [model, send, addDevice],
  );

  const removeDevice = useCallback(
    async (unitId, cascade = false) => {
      if (!model) return;
      try {
        applyGraph(
          await send(
            'DELETE',
            rigUrl(`/participants/${encodeURIComponent(unitId)}${cascade ? '?cascade=true' : ''}`),
          ),
        );
      } catch (error) {
        if (!cascade && error.payload?.hint?.cascade) {
          if (window.confirm(`${error.message}\n\nRemove those cables with it?`)) {
            await removeDevice(unitId, true);
          }
          return;
        }
        setNotice(String(error.message || error));
      }
    },
    [model, send, rigUrl, applyGraph],
  );

  const removeCable = useCallback(
    async (connectionId) => {
      if (!model) return;
      try {
        applyGraph(await send('DELETE', rigUrl(`/connections/${encodeURIComponent(connectionId)}`)));
      } catch (error) {
        if (error.payload?.hint?.reload) {
          setNotice(`${error.message} Reloading the canvas.`);
          setRevision((current) => current + 1);
          return;
        }
        setNotice(String(error.message || error));
      }
    },
    [model, send, rigUrl, applyGraph],
  );

  const travel = useCallback(
    async (direction) => {
      if (!model) return;
      try {
        applyGraph(await send('POST', rigUrl(`/${direction}`)));
      } catch (error) {
        setNotice(String(error.message || error));
      }
    },
    [model, send, rigUrl, applyGraph],
  );

  /** A cable's type comes from the catalogue, so a legal drop is saved at once - no prompt. */
  const onConnect = useCallback(
    async (connection) => {
      if (!model) return;
      const from = `${connection.source}.${connection.sourceHandle}`;
      const to = `${connection.target}.${connection.targetHandle}`;
      const ghost = {
        id: `preview:${from}->${to}`,
        type: 'cable',
        source: connection.source,
        target: connection.target,
        sourceHandle: connection.sourceHandle,
        targetHandle: connection.targetHandle,
        selectable: false,
        data: { cable: null, length_cm: null, from: { label: from }, to: { label: to }, findings: [], pending: true },
      };
      setEdges((current) => [...current.filter((edge) => !edge.data?.pending), ghost]);
      try {
        const verdict = await readJson(
          await fetch('/api/link-ok', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ setup_id: model.setup_id, from, to }),
          }),
        );
        setVerdict(verdict);
        if (!verdict.ok) {
          setEdges((current) =>
            current.map((edge) =>
              edge.id === ghost.id ? { ...edge, data: { ...edge.data, findings: verdict.findings } } : edge,
            ),
          );
          return;
        }
        applyGraph(await send('POST', rigUrl('/connections'), { from, to }));
        setVerdict(null);
      } catch (error) {
        setEdges((current) => current.filter((edge) => !edge.data?.pending));
        setNotice(String(error.message || error));
      }
    },
    [model, send, rigUrl, applyGraph, setEdges],
  );

  const saveEdgeCable = useCallback(async () => {
    if (!model || !edgeDraft || picked?.kind !== 'edge') return;
    const edgeId = picked.id;
    try {
      applyGraph(
        await send('PATCH', rigUrl(`/connections/${encodeURIComponent(edgeId)}`), {
          cable: edgeDraft.cable || null,
          length_cm: edgeDraft.length === '' ? null : Number(edgeDraft.length),
        }),
        { kind: 'edge', id: edgeId },
      );
    } catch (error) {
      setNotice(String(error.message || error));
    }
  }, [model, edgeDraft, picked, send, rigUrl, applyGraph]);

  /** The form is the server's: a setting edit is one PATCH, and the answer is the whole graph. */
  const saveSetting = useCallback(
    async (unitId, key, value) => {
      if (!model) return;
      try {
        applyGraph(
          await send('PATCH', rigUrl(`/participants/${encodeURIComponent(unitId)}/settings`), {
            key,
            value,
          }),
          { kind: 'node', id: unitId },
        );
      } catch (error) {
        if (error.payload?.hint?.reload) {
          setNotice(`${error.message} Reloading the canvas.`);
          setRevision((current) => current + 1);
          return;
        }
        setNotice(String(error.message || error));
      }
    },
    [model, send, rigUrl, applyGraph],
  );

  /** A colour lives in the layout file; the server echoes the saved map, so paint that. */
  const paintTone = useCallback(
    (kind, id, tone) => {
      setModel((current) =>
        current
          ? {
              ...current,
              nodes:
                kind === 'device'
                  ? current.nodes.map((node) => (node.unit_id === id ? { ...node, tone } : node))
                  : current.nodes,
              edges:
                kind === 'cable'
                  ? current.edges.map((edge) => (edge.id === id ? { ...edge, tone } : edge))
                  : current.edges,
            }
          : current,
      );
      if (kind === 'device') {
        setNodes((current) =>
          current.map((node) => (node.id === id ? { ...node, data: { ...node.data, tone } } : node)),
        );
      } else {
        setEdges((current) =>
          current.map((edge) => (edge.id === id ? { ...edge, data: { ...edge.data, tone } } : edge)),
        );
      }
    },
    [setNodes, setEdges],
  );

  const saveTone = useCallback(
    async (kind, id, tone) => {
      if (!model) return;
      const body =
        kind === 'device' ? { device_colors: { [id]: tone } } : { cable_colors: { [id]: tone } };
      try {
        await send('PUT', rigUrl('/layout'), body);
        paintTone(kind, id, tone);
      } catch (error) {
        setNotice(String(error.message || error));
      }
    },
    [model, send, rigUrl, paintTone],
  );

  /**
   * A sheet URL carrying the parts the person ticked.
   *
   * The selection rides in the query string because the server renders it, and the ids are the
   * model's own (`panels.runbook_sections`) - nothing about a print-out is stored beside the rig.
   */
  const runbookUrl = useCallback(
    (format, sections) => {
      const base = `/api/setups/${encodeURIComponent(model.setup_id)}/runbook.${format}`;
      if (!sections || sections.length === 0) return base;
      return `${base}?sections=${encodeURIComponent(sections.join(','))}`;
    },
    [model],
  );

  const menus = [
    [
      'Rig',
      [
        { label: 'New rig…', run: createRig, disabled: busy },
        { label: 'Duplicate rig…', run: duplicateRig, disabled: !model || busy },
        { label: 'Rename rig…', run: renameRig, disabled: !model || busy },
        { label: 'Delete rig…', run: deleteRig, disabled: !model || busy },
        null,
        {
          label: 'Add device…',
          hint: 'Ctrl+Shift+A',
          run: () => setPaletteOpen(true),
          disabled: !model || busy,
        },
        { label: 'Add a machine that isn’t listed…', run: openWizard, disabled: busy },
        null,
        {
          label: 'Build sheet…',
          hint: 'Choose the parts',
          run: () => setSheetOpen(true),
          disabled: !model,
        },
      ],
    ],
    [
      'Edit',
      [
        { label: 'Undo', hint: 'Ctrl+Z', run: () => travel('undo'), disabled: !history.can_undo || busy },
        {
          label: 'Redo',
          hint: 'Ctrl+Shift+Z',
          run: () => travel('redo'),
          disabled: !history.can_redo || busy,
        },
        null,
        {
          label:
            picked?.kind === 'edge'
              ? 'Remove cable'
              : picked?.kind === 'node'
                ? 'Remove machine'
                : 'Remove selected',
          hint: 'Delete',
          run: () => {
            if (picked?.kind === 'edge') removeCable(picked.id);
            if (picked?.kind === 'node') removeDevice(picked.id);
          },
          disabled: !picked || busy,
        },
        { label: 'Clear selection', hint: 'Esc', run: () => setPicked(null), disabled: !picked },
      ],
    ],
    [
      'View',
      [
        { label: 'Rig', hint: '1', run: () => setTab('rig') },
        { label: 'Device', hint: '2', run: () => setTab('device') },
        { label: 'Cable', hint: '3', run: () => setTab('cable') },
        { label: 'Findings', hint: '4', run: () => setTab('findings') },
        null,
        { label: 'Fit the rig to the window', hint: 'F', run: fitView, disabled: !model },
      ],
    ],
    ['Help', [{ label: 'Keyboard shortcuts', hint: '?', run: () => setShortcutsOpen(true) }]],
  ];

  useEffect(() => {
    const isTyping = (target) =>
      target instanceof HTMLElement &&
      (['INPUT', 'SELECT', 'TEXTAREA'].includes(target.tagName) || target.isContentEditable);

    const onKeyDown = (event) => {
      if (isTyping(event.target)) return;
      const key = event.key;
      const command = event.ctrlKey || event.metaKey;

      if (shortcutsOpen) {
        if (key === 'Escape') setShortcutsOpen(false);
        return;
      }
      if (command && key.toLowerCase() === 'z') {
        event.preventDefault();
        if (event.shiftKey ? history.can_redo : history.can_undo) {
          travel(event.shiftKey ? 'redo' : 'undo');
        }
        return;
      }
      if (command && key.toLowerCase() === 'y') {
        event.preventDefault();
        if (history.can_redo) travel('redo');
        return;
      }
      if (command && event.shiftKey && key.toLowerCase() === 'a') {
        event.preventDefault();
        if (model) setPaletteOpen(true);
        return;
      }
      if (key === 'Escape') {
        setShortcutsOpen(false);
        setSheetOpen(false);
        setMenuAt(null);
        setVerdict(null);
        return;
      }
      if (key === '?') {
        setShortcutsOpen((current) => !current);
        return;
      }
      if (key === 'Delete' && picked && !busy) {
        if (picked.kind === 'edge') removeCable(picked.id);
        else removeDevice(picked.id);
        return;
      }
      if (key === 'f' || key === 'F') {
        fitView();
        return;
      }
      if (['1', '2', '3', '4'].includes(key)) {
        setTab({ 1: 'rig', 2: 'device', 3: 'cable', 4: 'findings' }[key]);
      }
    };

    window.addEventListener('keydown', onKeyDown);
    return () => window.removeEventListener('keydown', onKeyDown);
  }, [travel, picked, busy, removeCable, removeDevice, fitView, history, model, shortcutsOpen]);

  useEffect(() => {
    if (picked?.kind !== 'node' || !model) {
      setForm(null);
      return undefined;
    }
    let live = true;
    setForm((current) => (current?.unit_id === picked.id ? current : null));
    fetch(
      `/api/setups/${encodeURIComponent(model.setup_id)}/participants/${encodeURIComponent(picked.id)}/settings`,
    )
      .then(readJson)
      .then((data) => live && setForm(data))
      .catch((error) => live && setNotice(String(error.message || error)));
    return () => {
      live = false;
    };
  }, [picked, model]);

  useEffect(() => {
    if (picked?.kind !== 'edge' || !model) {
      setEdgeDraft(null);
      return;
    }
    const edge = model.edges.find((item) => item.id === picked.id);
    setEdgeDraft(edge ? { cable: edge.cable || '', length: edge.length_cm ?? '' } : null);
  }, [picked, model]);

  return (
    <div className="shell">
      <MenuBar menus={menus} />
      <div className="app">
      <main className="canvas" ref={canvasRef}>
        {model ? (
          <ReactFlow
            key={model.setup_id}
            nodes={nodes}
            edges={drawnEdges}
            nodeTypes={NODE_TYPES}
            edgeTypes={EDGE_TYPES}
            onNodesChange={onNodesChange}
            onEdgesChange={onEdgesChange}
            onInit={(instance) => {
              flowRef.current = instance;
            }}
            onConnect={onConnect}
            onNodeClick={(_event, node) => {
              setMenuAt(null);
              setPicked({ kind: 'node', id: node.id });
              setTab('device');
            }}
            onNodeDragStop={(_event, node) => savePositions(node)}
            onEdgeClick={(_event, edge) => {
              setMenuAt(null);
              setPicked({ kind: 'edge', id: edge.id });
              setTab('cable');
            }}
            onPaneClick={clearCanvas}
            onPaneContextMenu={(event) => {
              event.preventDefault();
              setMenuAt({ x: event.clientX, y: event.clientY });
            }}
            fitView
            minZoom={0.1}
            nodesConnectable
          >
            <Background gap={24} />
            <Controls />
            <MiniMap pannable zoomable />
          </ReactFlow>
        ) : catalogue && catalogue.setups.length === 0 ? (
          <div className="loading">
            <p>
              No rigs yet. A rig is one <code>setups/&lt;id&gt;.yaml</code> — start one here, then add
              machines from the panel.
            </p>
            <button type="button" className="link" onClick={createRig} disabled={busy}>
              New rig…
            </button>
          </div>
        ) : (
          <p className="loading">{problem || 'loading the rig…'}</p>
        )}
        {verdict ? <VerdictBar verdict={verdict} onClear={clearPreview} /> : null}
        {menuAt ? (
          <CanvasMenu
            at={menuAt}
            onClose={() => setMenuAt(null)}
            onAddDevice={() => {
              setMenuAt(null);
              setPaletteOpen(true);
            }}
          />
        ) : null}
      </main>

      <aside className="panel">
        <header className="panel-head">
          <div className="panel-title">
            <h1>Studio-Brain</h1>
            {save ? (
              <span className={`save-chip is-${save}`}>
                {save === 'saving'
                  ? 'saving positions…'
                  : save === 'saved'
                    ? 'positions saved'
                    : 'positions not saved'}
              </span>
            ) : null}
          </div>
          <select
            aria-label="Rig"
            value={setupId || ''}
            onChange={(event) => setSetupId(event.target.value)}
          >
            {(catalogue?.setups || []).map((row) => (
              <option key={row.setup_id} value={row.setup_id}>
                {row.name}
                {row.active ? ' (active)' : ''}
              </option>
            ))}
          </select>
          {model ? <Counts counts={model.panels.counts} onPick={() => setTab('findings')} /> : null}
          <p className="hint">
            Right-click the canvas to add a machine; drag a socket onto another socket to draw a cable.
            Positions are saved beside the rig.
          </p>
          {model ? (
            <details className="palette-panel" open={paletteOpen} onToggle={(event) => setPaletteOpen(event.currentTarget.open)}>
              <summary>Add device</summary>
              <DevicePalette
                classes={model.panels.classes}
                onPickUnit={addDevice}
                onAddUnit={addUnitOfClass}
                onEditClass={openClassEditor}
                onAddNew={openWizard}
              />
            </details>
          ) : null}
        </header>

        {problem ? <p className="problem">{problem}</p> : null}
        {notice ? <p className="problem">{notice}</p> : null}

        {model ? (
          <>
            <Tabs tabs={TABS} active={tab} onPick={setTab} />
            <div className="tab-body">
              {tab === 'rig' ? <RigTab model={model} /> : null}

              {tab === 'device' ? (
                <DeviceTab
                  node={
                    picked?.kind === 'node'
                      ? model.nodes.find((item) => item.unit_id === picked.id)
                      : null
                  }
                  form={form}
                  tones={model.panels.tones}
                  busy={busy}
                  onPickSetting={(key, value) => saveSetting(picked.id, key, value)}
                  onPickTone={saveTone}
                  onEditClass={openClassEditor}
                  onRemove={() => removeDevice(picked.id)}
                  onClear={() => setPicked(null)}
                />
              ) : null}

              {tab === 'cable' ? (
                <CableTab
                  edge={
                    picked?.kind === 'edge'
                      ? model.edges.find((item) => item.id === picked.id)
                      : null
                  }
                  cablebox={model.panels.cablebox}
                  tones={model.panels.tones}
                  draft={edgeDraft}
                  busy={busy}
                  onDraft={setEdgeDraft}
                  onSave={saveEdgeCable}
                  onPickTone={saveTone}
                  onRemove={() => removeCable(picked.id)}
                  onClear={() => setPicked(null)}
                />
              ) : null}

              {tab === 'findings' ? <FindingsTab panels={model.panels} /> : null}
            </div>
          </>
        ) : null}
      </aside>
      </div>
      {shortcutsOpen ? <ShortcutsDialog onClose={() => setShortcutsOpen(false)} /> : null}
      {sheetOpen && model ? (
        <SheetDialog
          sections={model.panels.runbook_sections || []}
          busy={busy}
          onClose={() => setSheetOpen(false)}
          onOpen={(sections) => {
            window.open(runbookUrl('html', sections), '_blank', 'noreferrer');
            setSheetOpen(false);
          }}
          onDownload={(sections) => {
            window.location.href = runbookUrl('md', sections);
            setSheetOpen(false);
          }}
        />
      ) : null}
      {wizard ? (
        <DeviceWizard
          vocabulary={wizard.vocabulary}
          busy={busy}
          onCancel={() => setWizard(null)}
          onSubmit={createMachine}
        />
      ) : null}
      {classForm ? (
        <ClassEditor
          form={classForm.form}
          vocabulary={classForm.vocabulary}
          busy={busy}
          onCancel={() => setClassForm(null)}
          onSubmit={saveClass}
        />
      ) : null}
    </div>
  );
}
