// The renderer's only opinion about a finding is how it looks. The severity itself is the
// model's, so these three keys are the words the validator emits - nothing here decides
// whether a rig is legal, and no finding code is ever named in this app.

export const SEVERITY_CLASS = {
  error: 'sev-error',
  warning: 'sev-warning',
  info: 'sev-info',
  none: 'sev-none',
};

export const SEVERITY_ICON = {
  error: '✕',
  warning: '!',
  info: 'i',
  none: '·',
};

const ORDER = { error: 0, warning: 1, info: 2 };

export function severityClass(severity) {
  return SEVERITY_CLASS[severity] || SEVERITY_CLASS.none;
}

export function severityIcon(severity) {
  return SEVERITY_ICON[severity] || SEVERITY_ICON.none;
}

export function worstSeverity(findings) {
  let worst = null;
  for (const finding of findings || []) {
    if (worst === null || (ORDER[finding.severity] ?? 3) < ORDER[worst]) {
      worst = finding.severity;
    }
  }
  return worst;
}

// Cable styling by signal, also data: the model names the signal, the app only draws it.
export const SIGNAL_DASH = {
  audio: undefined,
  midi: '6 4',
  clock: '2 6',
  usb_data: '2 3',
  power: '1 4',
};
