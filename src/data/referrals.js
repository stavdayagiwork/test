// Referred-pain patterns: a source muscle -> regions where its pain may be felt.
// Written once, side-independent; the same side is applied at runtime.
//
// IMPORTANT: these are commonly described myofascial (trigger-point) patterns,
// entered as SEED DATA ONLY. Trigger-point diagnosis has low inter-rater
// reliability and its mechanism is debated, so evidence is 'low' until every
// row is checked against Travell & Simons and graded.

export const REFERRALS = [
  { source: 'trap-upper', zones: ['temple', 'occiput'], evidence: 'low', source_ref: 'trp' },
  { source: 'scm', zones: ['forehead', 'temple', 'occiput'], evidence: 'low', source_ref: 'trp' },
  { source: 'levator-scapulae', zones: ['trap-upper'], evidence: 'low', source_ref: 'trp' },
  { source: 'infraspinatus', zones: ['deltoid', 'biceps'], evidence: 'low', source_ref: 'trp' },
  { source: 'gluteus-medius', zones: ['gluteus-maximus', 'erector-spinae'], evidence: 'low', source_ref: 'trp' },
];
