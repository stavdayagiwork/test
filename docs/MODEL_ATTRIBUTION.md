# Body model attribution

The body outlines in `src/geometry/front.js` and `src/geometry/back.js` are
generated from a 3D anatomy model. Those two files are licensed separately from
the application code.

- Original work: BodyParts3D, (c) The Database Center for Life Science (DBCLS),
  licensed under [CC Attribution-Share Alike 2.1 Japan](https://creativecommons.org/licenses/by-sa/2.1/jp/deed.en).
  Mitsuhashi et al., "BodyParts3D: 3D structure database for anatomical
  concepts", Nucleic Acids Research 37 (2009), D782-D785.
- Intermediate adaptation: `public/models/muscles.glb` from
  [OrganUI muscles-3d](https://github.com/organui/muscles-3d) (BodyParts3D 3.0,
  same license). OrganUI's own changes are listed in its ATTRIBUTION.md.
- Our changes (scripts/build_geometry.py): orthographic projection to a front
  and a back view, z-buffered visibility, outline tracing and simplification,
  splitting of paired muscles at the body midline into the patient's right and
  left, splitting of trapezius at the top of infraspinatus into upper vs
  middle/lower fibres, and grouping of muscles into app regions (for example
  quadriceps, hamstrings, forearm flexors). No anatomy was drawn by hand.

License of the generated geometry: CC BY-SA 2.1 Japan. Anyone who redistributes
these files, or images made from them, must keep this attribution and the
license, and must share their adaptations under the same license.

DBCLS and OrganUI do not endorse this application. The source model is a single
adult male reference and can contain missing or incorrect anatomy.

The application code (everything else in this repository) is not covered by
this license.
