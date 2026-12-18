# People in the art engine

One human figure for Balance (owner, 16 Dec 2026; Balance-RPG `docs/characters.md`): one body and rig for
everyone, a face from parts, so the same parts make every character and let the player design their own.

```
python3.11 engine/people/human.py --views    # engine/out/human/human.{blend,glb}; sheet.png
```

- **Body:** metaballs from proportions (about 7.5 heads, 1.70 m), mirrored, A pose; clothes as regions
  (shirt, trousers, shoes).
- **Face (stylized heroes, owner 16 Dec 2026):** the head sculpted as a distance field (`head_sdf.py`): soft bones, big eyes with lids, the nose bridge between the eyes, shaped lips, ears joined at the front; 1.2 times life size. Earlier: the head its own mesh; chin as blend shapes (round base, `chin_square`, `chin_v`); eyes, nose,
  mouth, brows and ears by Loomis proportions; mouth shapes as blend shapes (`lips_full`, `lips_wide`).
- **Hair:** styles as sculpted locks (`hair_locks.py`); hairlines `hairline_round`, `hairline_bangs`, `hairline_widows_peak` (bald: none), cut exactly
  along the line; styles `style_bob`, `style_bun`, `style_long`, `style_curls` (a cloud of curls),
  `style_ponytail`. The game shows one hairline and one style.
- **Rig:** Godot's humanoid bone names; automatic weights; idle and walk. Face parts and hair ride the Head bone.
- **Colours** (skin, hair, eyes, lips) are set in the game (Balance `scripts/appearance.gd`).

Review: `art/people/human/sheet.png` (nine looks, front and three-quarter, and the body).
Next: smoother edges on the bob and long styles where they leave the face; hands; more styles from the
owner's sheet (side part, undercut, pigtails); the Research Station's people and the barnacled Grime.

## 2D designs first (owner, 16 Dec 2026)

`engine/people/concept.py` draws the 2D designs the 3D follows (Coral Island's way): front-on figures in one
stylized look. `art/people/concepts/`: `bodies.png` (female and male, thin, medium, large), `heads.png`
(braided, curly, straight, pixie, bun, ponytail, spiked, with face and jaw shapes), `main_cast.png` and
`main_cast_faces.png` (Lee, Bud, Carrie, Ken, Bess, and Ida Knot, in their towns' clothes), `knit_charts.png` (the sweater
patterns as UV drawings: Bud's tree of life, Lee's moose). The 3D starts from Quaternius's Universal Base
Characters (CC0), adapted to these designs.

## The cast in 3D (first pass, 16 Dec 2026)

`engine/people/cast3d.py` builds the main cast from Quaternius's CC0 base bodies and maps the approved 2D
designs onto them: the build's widths and a 1.22 times larger head (the rig's rest pose re-set), softened
muscle, eyes and lids enlarged, the design's painted face (lids, lashes, brows, nose, lips, blush, freckles)
projected from the front onto the model's own texture, a large-iris eye texture, clothes as shells grown
from the body (they keep its weights and UVs) with the 2D design's clothes projected onto them (knit
charts, trims, buttons), skirts and aprons as tubes, kuspuk hems in the shader, hair, beards and hats as big
simple shapes. Lit with the flattering light. Review: `art/people/cast3d/sheet.png`.

Polish (owner's notes, 17 Dec 2026): the body's texture-seam vertices joined before smoothing (no T seam at
the crotch); aprons on top; the eyes opened (`open_lids`: the upper lid lifted off the iris, the lower eased
down; the dark socket shading lifted; the painted lower lid a faint line); ten warm skin tones
(`concept.SKIN_RANGE`); sweater hems set level (`shell(flat_hem=)`); Carrie's headscarf as drawn (an SDF
kerchief with vertex-colour dots, set back from the fringe, the bun up through the top); a kuspuk's trim
split off as `..._trim` so the creator never tints it. Vertex colours are written linear (as Blender renders
them); the game converts them to sRGB on load (`CastMember.srgb_colours`).

## Hair as silhouette, and sprites (17 Dec 2026)

Hair meets or comes past the hairline and is built from big locks that change the outline (`cast3d.hair`):
long bangs across the forehead to one ear, long hair over the shoulders and in a V down the back, a braid
over the shoulder, pixie locks, spikes, a bun with face-framing locks, a high ponytail, big and short curls.
The bandana is flat-topped, so with the jaw the head reads as a pentagon. Review: `art/people/hair_styles.png`.
`engine/people/sprites.py` renders the main cast for Balance's isometric world (orthographic, 30 degrees
down, three-quarter, transparent): `art/people/sprites/`.
