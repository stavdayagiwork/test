// Region catalog. kind: 'muscle' (has innervation) | 'zone' (a place where pain
// is felt, not a muscle).
//
// Innervation below is standard anatomy (evidence: 'anatomy'). It still needs a
// line-by-line check against the chosen reference (Netter / MRC "Aids to the
// Examination of the Peripheral Nervous System") before release - see SOURCES.

export const EVIDENCE = {
  anatomy: { he: 'אנטומיה מבוססת', level: 3 },
  moderate: { he: 'ראיות בינוניות', level: 2 },
  low: { he: 'ראיות נמוכות / שנוי במחלוקת', level: 1 },
};

export const SOURCES = {
  anatomyRef: { he: 'Netter / MRC Aids to the Examination of the PNS', status: 'pending' },
  trp: { he: 'Travell & Simons, Trigger Point Manual (מהד׳ 3)', status: 'pending' },
};

const m = (he, en, nerve, roots) => ({ kind: 'muscle', he, en, nerve, roots, evidence: 'anatomy', source: 'anatomyRef' });
const z = (he, en) => ({ kind: 'zone', he, en });

export const CATALOG = {
  // zones
  temple: z('רקה', 'Temple'),
  forehead: z('מצח', 'Forehead'),
  occiput: z('עורף - בסיס הגולגולת', 'Occiput'),

  // neck and shoulder girdle
  scm: m('סטרנוקלידומסטואיד', 'Sternocleidomastoid', 'עצב עזר (XI)', 'C2-C3'),
  'trap-upper': m('טרפזיוס עליון', 'Upper trapezius', 'עצב עזר (XI)', 'C3-C4'),
  'trap-midlower': m('טרפזיוס אמצעי ותחתון', 'Middle/lower trapezius', 'עצב עזר (XI)', 'C3-C4'),
  'levator-scapulae': m('מרים השכמה', 'Levator scapulae', 'עצב השכמה הגבי + ענפי C3-C4', 'C3-C5'),
  deltoid: m('דלתואיד', 'Deltoid', 'עצב בית השחי (Axillary)', 'C5-C6'),
  infraspinatus: m('אינפרספינטוס', 'Infraspinatus', 'העצב העל-שכמי (Suprascapular)', 'C5-C6'),
  'teres-major': m('טרס מייג׳ור', 'Teres major', 'העצב התת-שכמי התחתון', 'C5-C6'),
  latissimus: m('רחב הגב', 'Latissimus dorsi', 'Thoracodorsal', 'C6-C8'),
  'pec-major': m('חזה גדול', 'Pectoralis major', 'עצבי החזה המדיאלי והלטרלי', 'C5-T1'),
  'serratus-anterior': m('משוננת קדמית', 'Serratus anterior', 'Long thoracic', 'C5-C7'),

  // arm
  biceps: m('דו-ראשי', 'Biceps brachii', 'Musculocutaneous', 'C5-C6'),
  triceps: m('תלת-ראשי', 'Triceps brachii', 'Radial', 'C6-C8'),
  'forearm-flexors': m('כופפי האמה', 'Forearm flexors', 'Median + Ulnar', 'C6-T1'),
  'forearm-extensors': m('פושטי האמה', 'Forearm extensors', 'Radial (Posterior interosseous)', 'C6-C8'),

  // trunk
  'rectus-abdominis': m('ישר הבטן', 'Rectus abdominis', 'עצבים בין-צלעיים', 'T7-T12'),
  'ext-oblique': m('אלכסוני חיצוני', 'External oblique', 'עצבים בין-צלעיים', 'T7-T12'),
  'erector-spinae': m('זוקפי הגב', 'Erector spinae', 'ענפים אחוריים של עצבי השדרה', 'סגמנטלי'),

  // hip and leg
  'gluteus-medius': m('עכוז בינוני', 'Gluteus medius', 'Superior gluteal', 'L4-S1'),
  'gluteus-maximus': m('עכוז גדול', 'Gluteus maximus', 'Inferior gluteal', 'L5-S2'),
  tfl: m('מותח חוגר הירך', 'Tensor fasciae latae', 'Superior gluteal', 'L4-S1'),
  quadriceps: m('ארבע-ראשי', 'Quadriceps', 'Femoral', 'L2-L4'),
  adductors: m('מקרבי הירך', 'Hip adductors', 'Obturator', 'L2-L4'),
  hamstrings: m('המסטרינג', 'Hamstrings', 'Sciatic (חלק טיביאלי)', 'L5-S2'),
  'tibialis-anterior': m('שוקי קדמי', 'Tibialis anterior', 'Deep fibular', 'L4-L5'),
  gastrocnemius: m('תאומים (גסטרוקנמיוס)', 'Gastrocnemius', 'Tibial', 'S1-S2'),
  soleus: m('סוליאוס', 'Soleus', 'Tibial', 'S1-S2'),
};
