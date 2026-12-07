// Muted auditor signal palette (Verdigris #2F6F62, Ochre #B8862B, Oxblood #A3321F)
export const ZONE_CLASS = {
  distress: 'stamp-chip stamp-oxblood',
  elevated: 'stamp-chip stamp-oxblood',
  gray: 'stamp-chip stamp-ochre',
  safe: 'stamp-chip stamp-verdigris',
  lower: 'stamp-chip stamp-verdigris',
}

export const ZONE_LABEL = {
  distress: 'Distress',
  elevated: 'Elevated',
  gray: 'Gray Zone',
  safe: 'Safe',
  lower: 'Lower Risk',
}

export const ZONE_GLYPH = {
  distress: '▲',
  elevated: '▲',
  gray: '~',
  safe: '✓',
  lower: '✓',
  incompatible: '⊘',
  not_computable: '—',
}

export const ZONE_COLOR = {
  distress: '#A3321F',  // oxblood
  elevated: '#A3321F',
  gray: '#B8862B',  // ochre
  safe: '#2F6F62',  // verdigris
  lower: '#2F6F62',
}

export const DQ_LABEL = {
  high_quality: 'High Quality',
  partial: 'Partial Data',
  not_computable: 'Not Computable',
  incompatible_type: 'Incompatible Type',
}

export const DQ_CLASS = {
  high_quality: 'stamp-chip stamp-verdigris',
  partial: 'stamp-chip stamp-ochre',
  not_computable: 'stamp-chip stamp-neutral',
  incompatible_type: 'stamp-chip stamp-incompat',
}

export const DIRECTION_ICON = {
  up: '↑',
  increased: '↑',
  down: '↓',
  decreased: '↓',
  flat: '→',
  unchanged: '→',
  baseline: '→',
}

export const EFFECT_CLASS = {
  positive: 'text-[var(--verdigris)]',
  negative: 'text-[var(--oxblood)]',
  neutral: 'text-[var(--ink-muted)]',
}

// Altman thresholds (manufacturing: distress<1.81, gray 1.81-2.99, safe>2.99)
export const ALTMAN = {
  DISTRESS_CUTOFF: 1.81,
  SAFE_CUTOFF: 2.99,
}

// Beneish thresholds
export const BENEISH = {
  MANIPULATION_CUTOFF: -1.78,
  GRAY_LOWER: -2.22,
}

export const DISCLAIMER = 'Screening signal, never a verdict — not fraud detection, bankruptcy prediction or investment advice.'
