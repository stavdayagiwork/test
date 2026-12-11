import { buildView, SKIN } from './build.js';

// Hand-drawn schematic, front view. Paths are the half on the viewer's left
// (= patient's RIGHT in a front view).
const paired = [
  { id: 'temple', d: 'M84 14 C79 20 79 34 85 42 L92 37 L92 16 Z' },
  { id: 'scm', d: 'M92 50 L99 66 L96 68 L89 53 Z' },
  { id: 'trap-upper', d: 'M90 56 L66 70 L74 72 L93 64 Z' },
  { id: 'deltoid', d: 'M70 70 C58 70 50 82 51 98 L60 106 C62 94 66 84 76 77 Z' },
  { id: 'pec-major', d: 'M77 76 L99 72 L99 104 C88 109 76 105 63 98 C64 88 70 80 77 76 Z' },
  { id: 'biceps', d: 'M53 102 C49 116 49 130 53 142 L64 140 C66 128 66 114 61 106 Z' },
  { id: 'forearm-flexors', d: 'M53 147 C47 166 45 186 47 204 L57 204 C61 186 64 166 64 146 Z' },
  { id: 'serratus-anterior', d: 'M64 100 C70 106 76 108 80 110 L76 126 C70 122 66 116 64 100 Z' },
  { id: 'ext-oblique', d: 'M76 112 C82 114 86 114 89 113 L90 166 C82 162 74 156 72 142 C72 132 74 122 76 112 Z' },
  { id: 'rectus-abdominis', d: 'M90 108 L99 108 L99 168 L92 168 C90 150 89 128 90 108 Z' },
  { id: 'tfl', d: 'M72 172 L82 178 L76 200 L69 190 Z' },
  { id: 'quadriceps', d: 'M76 182 C68 204 66 240 72 272 L89 274 C93 246 95 214 96 194 L84 184 Z' },
  { id: 'adductors', d: 'M97 194 C95 214 93 240 91 262 L99 258 L99 196 Z' },
  { id: 'tibialis-anterior', d: 'M75 296 C72 320 74 350 78 380 L86 380 C88 350 90 322 88 296 Z' },
  { id: 'gastrocnemius', d: 'M89 298 C94 314 94 338 89 362 L87 330 Z' },
];

const midline = [
  { id: 'forehead', d: 'M93 12 C96 10 104 10 107 12 L107 24 L93 24 Z' },
];

export default buildView({ view: 'front', viewerLeftSide: 'R', paired, midline, skin: SKIN });
