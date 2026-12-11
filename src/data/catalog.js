// Region catalog. kind: 'muscle' (has innervation) | 'zone' (a place where pain
// is felt, not a muscle).
//
// Muscle innervation is taken from Jarmey, The Concise Book of Muscles, 4th ed.
// (`page` = page in that edition's index). For grouped regions (forearm flexors /
// extensors, quadriceps, adductors, hamstrings, erector spinae) the roots are the
// union over the group members the book lists; `note` names the members used.
// Only facts are stored (nerve, roots); no text is copied from the book.

export const EVIDENCE = {
  anatomy: { he: 'אנטומיה מבוססת', level: 3 },
  moderate: { he: 'ראיות בינוניות', level: 2 },
  low: { he: 'ראיות נמוכות / שנוי במחלוקת', level: 1 },
};

export const SOURCES = {
  jarmey: { he: 'Jarmey, The Concise Book of Muscles, מהד׳ 4 (2018)', status: 'verified' },
  trp: { he: 'Travell & Simons, Trigger Point Manual (מהד׳ 3)', status: 'pending' },
};

const m = (he, en, nerve, roots, page, note) =>
  ({ kind: 'muscle', he, en, nerve, roots, page, note, evidence: 'anatomy', source: 'jarmey' });
const z = (he, en) => ({ kind: 'zone', he, en });

export const CATALOG = {
  // zones
  temple: z('רקה', 'Temple'),
  forehead: z('מצח', 'Forehead'),
  occiput: z('עורף - בסיס הגולגולת', 'Occiput'),

  // neck and shoulder girdle
  scm: m('סטרנוקלידומסטואיד', 'Sternocleidomastoid', 'עצב עזר (XI) + ענפים קדמיים צוואריים', 'C2-C3 (C4)', 81),
  'trap-upper': m('טרפזיוס עליון', 'Upper trapezius', 'מוטורי: עצב עזר (XI); תחושתי: ענפים קדמיים צוואריים', 'C3-C4', 147),
  'trap-midlower': m('טרפזיוס אמצעי ותחתון', 'Middle/lower trapezius', 'מוטורי: עצב עזר (XI); תחושתי: ענפים קדמיים צוואריים', 'C3-C4', 147),
  'levator-scapulae': m('מרים השכמה', 'Levator scapulae', 'ענפים קדמיים C3-C4 + עצב השכמה הגבי', 'C3-C5', 149),
  deltoid: m('דלתואיד', 'Deltoid', 'עצב בית השחי (Axillary)', 'C5-C6', 161),
  infraspinatus: m('אינפרספינטוס', 'Infraspinatus', 'העצב העל-שכמי (Suprascapular)', 'C5-C6', 163),
  'teres-major': m('טרס מייג׳ור', 'Teres major', 'העצב התת-שכמי התחתון', 'C5-C7', 169),
  latissimus: m('רחב הגב', 'Latissimus dorsi', 'Thoracodorsal', 'C6-C8', 159),
  'pec-major': m('חזה גדול', 'Pectoralis major', 'עצבי החזה המדיאלי והלטרלי', 'C5-T1', 157,
    'ראש בריחי C5-C6; ראש חזי-צלעי C6-T1'),
  'serratus-anterior': m('משוננת קדמית', 'Serratus anterior', 'Long thoracic', 'C5-C7', 153),

  // arm
  biceps: m('דו-ראשי', 'Biceps brachii', 'Musculocutaneous', 'C5-C6', 171),
  triceps: m('תלת-ראשי', 'Triceps brachii', 'Radial', 'C6-C8', 175),
  'forearm-flexors': m('כופפי האמה', 'Forearm flexors', 'Median + Ulnar', 'C6-T1', 187,
    'FCR: Median C6-C7; FCU: Ulnar C7-T1; FDS: Median C8-T1'),
  'forearm-extensors': m('פושטי האמה', 'Forearm extensors', 'Radial + Posterior interosseous', 'C6-C8', 197,
    'ECRL: Radial C6-C7; ECRB: Radial C7-C8; ECU: PIN C6-C8'),

  // trunk
  'rectus-abdominis': m('ישר הבטן', 'Rectus abdominis', 'ענפים קדמיים של עצבי החזה', 'T5-T12', 121),
  'ext-oblique': m('אלכסוני חיצוני', 'External oblique', 'ענפים קדמיים של עצבי החזה', 'T5-T12', 117),
  'erector-spinae': m('זוקפי הגב', 'Erector spinae', 'ענפים אחוריים של עצבי השדרה', 'C1-S5 (לפי מקטע)', 91,
    'Iliocostalis: C4-S5; Longissimus: C1-S1'),

  // hip and leg
  'gluteus-medius': m('עכוז בינוני', 'Gluteus medius', 'Superior gluteal', 'L4-S1', 233),
  'gluteus-maximus': m('עכוז גדול', 'Gluteus maximus', 'Inferior gluteal', 'L5-S2', 229),
  tfl: m('מותח חוגר הירך', 'Tensor fasciae latae', 'Superior gluteal', 'L4-S1', 231),
  quadriceps: m('ארבע-ראשי', 'Quadriceps', 'Femoral', 'L2-L4', 241),
  adductors: m('מקרבי הירך', 'Hip adductors', 'Obturator (+ Sciatic לחלק של Magnus)', 'L2-L4', 247,
    'Magnus: Obturator + Sciatic (טיביאלי) L2-L4; Brevis: L2-L3; Longus: L2-L4'),
  hamstrings: m('המסטרינג', 'Hamstrings', 'Sciatic', 'L5-S2', 249),
  'tibialis-anterior': m('שוקי קדמי', 'Tibialis anterior', 'Deep fibular', 'L4-L5', 257),
  gastrocnemius: m('תאומים (גסטרוקנמיוס)', 'Gastrocnemius', 'Tibial', 'S1-S2', 263),
  soleus: m('סוליאוס', 'Soleus', 'Tibial', 'S1-S2', 265),
};
