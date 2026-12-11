import { buildView, SKIN } from './build.js';

// Hand-drawn schematic, back view. Paths are the half on the viewer's left
// (= patient's LEFT in a back view).
const paired = [
  { id: 'levator-scapulae', d: 'M93 48 L90 50 L83 62 L87 64 L93 57 Z' },
  { id: 'trap-upper', d: 'M99 44 L94 46 L94 58 L72 70 L99 76 Z' },
  { id: 'trap-midlower', d: 'M99 76 L72 70 L80 82 L92 100 L99 128 Z' },
  { id: 'deltoid', d: 'M70 70 C58 70 50 82 51 98 L60 106 C62 94 66 84 74 78 Z' },
  { id: 'infraspinatus', d: 'M79 84 L91 101 L89 112 C82 112 75 108 70 100 C72 92 75 87 79 84 Z' },
  { id: 'teres-major', d: 'M69 103 C76 110 83 114 88 116 L85 122 C78 120 72 115 67 109 Z' },
  { id: 'latissimus', d: 'M67 112 C74 119 84 124 92 126 L92 164 C84 166 78 162 74 154 C70 140 68 126 67 112 Z' },
  { id: 'erector-spinae', d: 'M93 129 L99 131 L99 180 L93 180 Z' },
  { id: 'triceps', d: 'M53 102 C49 116 49 130 53 142 L64 140 C66 128 66 114 61 106 Z' },
  { id: 'forearm-extensors', d: 'M53 147 C47 166 45 186 47 204 L57 204 C61 186 64 166 64 146 Z' },
  { id: 'gluteus-medius', d: 'M72 171 C78 167 90 167 96 171 L92 183 C84 181 76 181 70 185 Z' },
  { id: 'gluteus-maximus', d: 'M70 187 C78 183 88 183 99 187 L99 214 C88 218 76 214 70 204 Z' },
  { id: 'hamstrings', d: 'M70 214 C68 236 70 258 74 274 L90 274 C94 254 96 234 97 218 C88 221 78 219 70 214 Z' },
  { id: 'gastrocnemius', d: 'M74 296 C68 310 68 330 74 350 L84 352 C90 332 92 312 88 296 Z' },
  { id: 'soleus', d: 'M76 353 L86 353 L86 378 L79 378 Z' },
];

const midline = [
  { id: 'occiput', d: 'M88 22 C92 16 108 16 112 22 L110 40 C104 44 96 44 90 40 Z' },
];

export default buildView({ view: 'back', viewerLeftSide: 'L', paired, midline, skin: SKIN });
