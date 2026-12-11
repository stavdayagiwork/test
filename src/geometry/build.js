// Geometry contract (the only thing the rest of the app depends on):
//   { view, viewBox, skin: [svg markup strings], regions: [{ id, side, d, mirrored }] }
// - id      : catalog id (src/data/catalog.js)
// - side    : ANATOMICAL side of the patient: 'R' | 'L' | 'C' (midline, unpaired)
// - d       : SVG path in viewBox coordinates (0..200 x 0..440, midline x=100)
// - mirrored: true -> rendered with MIRROR transform (reflected around x=100)
//
// front.js / back.js are GENERATED from the BodyParts3D-based OrganUI model by
// scripts/build_geometry.py (CC BY-SA 2.1 Japan, see docs/MODEL_ATTRIBUTION.md).
// Front view: patient's RIGHT on the screen's left. Back view: patient's LEFT on the screen's left.

export const MIRROR = 'translate(200 0) scale(-1 1)';
export const FIGURE_WIDTH = 200;
