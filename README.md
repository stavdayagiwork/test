# מפת כאב - Pain Map (PWA)

Mark where it hurts on a muscle map. The app shows possible referred-pain
sources elsewhere in the body, the nerve and spinal roots involved, and
release / strengthening actions. Every item carries an evidence grade.

Status: v0.2 prototype. It is not for clinical use.

Data provenance:
- Innervation, spinal roots, exercise names and "when chronically tight" signs
  for all 25 muscles come from Jarmey, *The Concise Book of Muscles*, 4th ed.
  (2018), with page numbers. Only facts and exercise names are stored. No book
  text or illustrations are stored, and the book file is not in this repo.
- Referred-pain patterns (src/data/referrals.js) are still SEED DATA graded
  "low evidence". The Concise Book of Muscles has no referral maps. These need
  Travell & Simons.
- The book gives no dosage, so the app shows none.

## Run

    npm start          # python3 -m http.server 4173, then open http://localhost:4173
    npm test           # data integrity + side-mapping tests (node --test, no deps)
    npm run smoke      # browser flow test (Playwright, screenshots to tests/shots)

There are no dependencies and no build step: plain ES modules. This is temporary,
because the dev environment had no npm registry access. Each module maps to a
future React component (see "Structure"), so a React + Vite port is a mechanical
change.

## Structure

    src/geometry/   body drawing - the ONLY place that knows how the figure is drawn
      build.js      contract: { view, viewBox, skin, regions:[{id, side, d, mirrored}] }
      front.js      hand-drawn schematic, front (viewer's left = patient's RIGHT)
      back.js       hand-drawn schematic, back  (viewer's left = patient's LEFT)
    src/data/
      catalog.js    regions: muscles (with innervation) and pain zones; evidence + sources
      referrals.js  source muscle -> zones where its pain may be felt (side-independent)
      actions.js    release / strengthen actions (placeholder)
    src/logic.js    pure functions: sources for a pain point, view picking, search, side mapping
    src/ui/body.js  -> <BodyFigure>
    src/ui/sheet.js -> <DetailSheet>
    src/app.js      -> <App> (state + events)

## Design decisions

- Side is anatomical (R/L/C) and stored in data. The screen position comes from
  the view. Tests check both views.
- Pain locations are muscles and non-muscle zones (temple, forehead, occiput).
  Referrals point from a source muscle to any region.
- "Show source" switches to the view that draws the source (for example,
  front-shoulder pain -> infraspinatus on the back).
- Small regions: a tap also offers nearby regions ("did you mean"). Search by
  Hebrew or English name covers precision and accessibility.
- Evidence tiers: innervation = established anatomy; trigger-point referral =
  low / contested. Each must be shown that way in the UI.
- The red-flag notice is always visible.

## Next

1. Replace the hand-drawn paths with front/back views generated from Human Atlas
   (BodyParts3D). This needs network access to GitHub, and the data license must
   be confirmed first (CC BY vs CC BY-SA).
2. Enter verified referral patterns from Travell & Simons, with page references.
3. Nerve layer (nerve pathways and dermatomes) as a separate overlay.
