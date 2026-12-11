// Geometry contract (the only thing the rest of the app depends on):
//   { view, viewBox, skin: [svg markup strings], regions: [{ id, side, d, mirrored }] }
// - id      : catalog id (src/data/catalog.js)
// - side    : ANATOMICAL side of the patient: 'R' | 'L' | 'C' (midline, unpaired)
// - d       : SVG path in figure coordinates (0..200 x 0..440, midline x=100)
// - mirrored: true -> rendered with MIRROR transform (reflected around x=100)
//
// Paired paths are authored once, for the half of the figure on the VIEWER'S LEFT.
// Front view: viewer's left = patient's RIGHT. Back view: viewer's left = patient's LEFT.
// Replacing the hand-drawn paths with views generated from a real 3D model
// (e.g. Human Atlas / BodyParts3D) only requires producing this same shape.

export const MIRROR = 'translate(200 0) scale(-1 1)';
export const FIGURE_WIDTH = 200;

export function buildView({ view, viewerLeftSide, paired, midline, skin }) {
  const other = viewerLeftSide === 'R' ? 'L' : 'R';
  const regions = [
    ...paired.map((r) => ({ id: r.id, side: viewerLeftSide, d: r.d, mirrored: false })),
    ...paired.map((r) => ({ id: r.id, side: other, d: r.d, mirrored: true })),
    ...midline.map((r) => ({ id: r.id, side: 'C', d: r.d, mirrored: false })),
  ];
  return { view, viewBox: '-6 0 212 412', skin, regions };
}

// Shared outer silhouette (works for front and back).
export const SKIN = [
  '<ellipse cx="100" cy="31" rx="17" ry="21"/>',
  '<path d="M90 48 L110 48 L112 66 L88 66 Z"/>',
  '<path d="M70 68 L130 68 C136 90 134 120 130 140 C128 160 132 172 132 184 L68 184 C68 172 72 160 70 140 C66 120 64 90 70 68 Z"/>',
  '<path d="M51 96 C48 130 46 170 46 206 L58 206 C62 172 66 136 66 100 Z"/>',
  '<path d="M149 96 C152 130 154 170 154 206 L142 206 C138 172 134 136 134 100 Z"/>',
  '<ellipse cx="51" cy="217" rx="7" ry="12"/>',
  '<ellipse cx="149" cy="217" rx="7" ry="12"/>',
  '<path d="M68 180 L99 186 L98 280 L70 280 C64 240 64 206 68 180 Z"/>',
  '<path d="M132 180 L101 186 L102 280 L130 280 C136 240 136 206 132 180 Z"/>',
  '<path d="M72 280 L96 280 L92 384 L76 384 Z"/>',
  '<path d="M128 280 L104 280 L108 384 L124 384 Z"/>',
  '<ellipse cx="81" cy="285" rx="9" ry="9"/>',
  '<ellipse cx="119" cy="285" rx="9" ry="9"/>',
  '<path d="M75 382 L90 382 L94 404 L69 404 Z"/>',
  '<path d="M125 382 L110 382 L106 404 L131 404 Z"/>',
];
