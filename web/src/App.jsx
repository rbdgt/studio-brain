import { useCallback, useEffect, useState } from 'react';
import { Background, Controls, MiniMap, ReactFlow, useEdgesState, useNodesState } from '@xyflow/react';
import { MachineNode } from './MachineNode.jsx';
import { CableEdge } from './CableEdge.jsx';
import { Acquisitions, Cables, ChannelMap, Counts, Detail, Findings, Timebase } from './panels.jsx';
import { SIGNAL_DASH, severityClass, severityIcon } from './severity.js';

const NODE_TYPES = { machine: MachineNode };
const EDGE_TYPES = { cable: CableEdge };

async function readJson(response) {
  const payload = await response.json().catch(() => ({}));
  if (!response.ok) {
    throw new Error(payload.error || `HTTP ${response.status}`);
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

function VerdictBar({ verdict, onClear }) {
  return (
    <div className={`verdict ${severityClass(verdict.severity)}`}>
      <div className="verdict-head">
        <strong>{verdict.ok ? 'legal' : 'blocked'}</strong>
        <span className="verdict-route">
          {verdict.from.unit_id}.{verdict.from.port_id} &rarr; {verdict.to.unit_id}.{verdict.to.port_id}
        </span>
        <button type="button" className="link" onClick={onClear}>
          clear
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
      <p className="hint">Preview only — nothing is written. Connecting and saving are phase 4.</p>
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
  const [nodes, setNodes, onNodesChange] = useNodesState([]);
  const [edges, setEdges, onEdgesChange] = useEdgesState([]);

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
        setVerdict(null);
        setProblem(null);
      })
      .catch((error) => live && setProblem(String(error)));
    return () => {
      live = false;
    };
  }, [setupId, revision, setNodes, setEdges]);

  const onConnect = useCallback(
    async (connection) => {
      if (!model) return;
      const from = `${connection.source}.${connection.sourceHandle}`;
      const to = `${connection.target}.${connection.targetHandle}`;
      const ghostId = `preview:${from}->${to}`;
      const ghost = {
        id: ghostId,
        type: 'cable',
        source: connection.source,
        target: connection.target,
        sourceHandle: connection.sourceHandle,
        targetHandle: connection.targetHandle,
        selectable: false,
        data: {
          cable: null,
          length_cm: null,
          from: { label: from },
          to: { label: to },
          findings: [],
          pending: true,
        },
      };
      setEdges((current) => [...current.filter((edge) => !edge.data?.pending), ghost]);
      try {
        const response = await fetch('/api/link-ok', {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({ setup_id: model.setup_id, from, to }),
        });
        const payload = await readJson(response);
        setVerdict(payload);
        setEdges((current) =>
          current.map((edge) =>
            edge.id === ghostId ? { ...edge, data: { ...edge.data, findings: payload.findings } } : edge,
          ),
        );
      } catch (error) {
        setProblem(String(error));
        setEdges((current) => current.filter((edge) => edge.id !== ghostId));
      }
    },
    [model, setEdges],
  );

  const clearPreview = useCallback(() => {
    setVerdict(null);
    setRevision((current) => current + 1);
  }, []);

  return (
    <div className="app">
      <main className="canvas">
        {model ? (
          <ReactFlow
            key={model.setup_id}
            nodes={nodes}
            edges={edges}
            nodeTypes={NODE_TYPES}
            edgeTypes={EDGE_TYPES}
            onNodesChange={onNodesChange}
            onEdgesChange={onEdgesChange}
            onConnect={onConnect}
            onNodeClick={(_event, node) => setPicked({ kind: 'node', id: node.id })}
            onEdgeClick={(_event, edge) => setPicked({ kind: 'edge', id: edge.id })}
            onPaneClick={() => setPicked(null)}
            fitView
            minZoom={0.1}
            nodesConnectable
          >
            <Background gap={24} />
            <Controls />
            <MiniMap pannable zoomable />
          </ReactFlow>
        ) : (
          <p className="loading">{problem || 'loading the rig…'}</p>
        )}
        {verdict ? <VerdictBar verdict={verdict} onClear={clearPreview} /> : null}
      </main>

      <aside className="panel">
        <header className="panel-head">
          <h1>Studio-Brain</h1>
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
          <p className="hint">
            Drag a machine to rearrange the view; drag a socket onto another socket to ask the validator.
            Nothing is saved.
          </p>
        </header>

        {problem ? <p className="problem">{problem}</p> : null}

        {model ? (
          <>
            {model.summary ? <p className="lede">{model.summary}</p> : null}
            <p className="meta">
              {model.mode || 'no mode'} · require_owned {String(model.require_owned)}
            </p>

            <section>
              <h2>Findings</h2>
              <Counts counts={model.panels.counts} />
              <div className="scroll">
                <Findings findings={model.panels.rig_findings} />
              </div>
            </section>

            <section>
              <h2>Clock</h2>
              <Timebase timebase={model.panels.timebase} />
            </section>

            <section>
              <h2>Detail</h2>
              <Detail picked={picked} model={model} onClear={() => setPicked(null)} />
            </section>

            <section>
              <h2>Channel map</h2>
              <ChannelMap map={model.panels.channel_map} />
            </section>

            <section>
              <h2>Acquisitions</h2>
              <Acquisitions rows={model.panels.acquisitions} />
            </section>

            <section>
              <h2>Cables</h2>
              <Cables rows={model.panels.cables} />
            </section>
          </>
        ) : null}
      </aside>
    </div>
  );
}
