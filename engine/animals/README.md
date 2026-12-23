# Animals in the art engine

Animals are real-time 3D models for Godot (glTF with a skeleton and animations), built in Blender from
measured proportions. The first subject is the Alaskan husky for Balance's dogsledding game (owner,
15 Dec 2026).

```
python3.11 engine/animals/blockout.py alaskan_husky   # block-out: .blend and .glb in engine/out/alaskan_husky/
python3.11 engine/animals/views.py alaskan_husky      # side, front, back, sled camera, team of 8 -> sheet.png, team.png
python3.11 engine/animals/coats.py alaskan_husky      # every coat, a team in mixed coats, the heart, the pads
```

## Process (the owner's Blender method, done in code)

1. **Measurements** in `engine/subjects/animals/<id>.json`, with sources; estimates marked `[est]`.
2. **Block-out.** A stick skeleton for one side plus the centre line (`skeleton()` in `blockout.py`),
   given a body of blended metaballs, cut at the centre line and mirrored. Radii include the coat, so
   the outline already reads furred.
3. **Shape check.** Side, front and back at one true scale with the measured withers-height range drawn
   on, plus the game's sled camera, alone and as a team of 8. The owner approves the shape here.
4. Then, in order: the game mesh and UVs; the coat-region mask (base, saddle, mask, socks, belly, tail
   tip, paw pads, nose) and the recolouring shader for the 10 coats; fur cards on the ruff, tail and
   back legs, with fine fur baked from a high-detail hair render; the rig; animations (run first, then
   the limp layer, then the rest); booties and harness as parts; export to Godot.

## Block-out v1 (15 Dec 2026)

3,944 triangles (proposed budget 2,000 to 4,000). Withers at 0.62 m, inside the 0.58 to 0.66 m range.
Review images: `art/animals/alaskan_husky/blockout/`.

## Block-out v2 (15 Dec 2026, owner's notes)

- Head larger and carried lower on a thicker neck, so the ruff no longer makes an hourglass from the front.
- Hind leg: a broad furred thigh; the foot flat, with the hock straight above it and the stifle only a little forward.
- Feet have toes forward, standing flat on the ground.
- Built face parts: nose leather and eyes, seated on the head's surface by a ray cast (`F` in `skeleton()`).
  Still to build with the rig: the open mouth and tongue on a jaw bone (panting, howling, eating), and
  blinking. Painted, not built: lip line, eyebrow marks, inner ear colour. Eye colour per dog: blue, brown, or one of each.

## Block-out v3 (15 Dec 2026, owner's notes)

- Eyes closer together and set where the muzzle meets the skull (at the stop), aimed mostly forward.
- Ears larger and set a little wider.
- Mouth built as two pieces on a hinge (owner): the lower jaw is its own mesh (`<id>_jaw`), its origin
  at the jaw joint below and behind the eye, parented to the body (bound to the jaw bone with the rig).
  The tongue rides on the jaw; the gums and the roof of the mouth are mouth-coloured, hidden when closed.
  The lips are painted dark along the muzzle's lower edge; the philtrum is built from the nose down.
- The muzzle keeps more detail than the body (a two-step reduction in `meta_mesh(keep=...)`), so the
  lip edge isn't a few flat faces.
- Close-up of the head, closed and open 28°: `art/animals/alaskan_husky/blockout/head.png`.
  3,792 triangles (body and jaw).

## Block-out v4 (15 Dec 2026, owner's notes on the mouth)

- Happy by default: the lip line dips a little behind the nose and sweeps up to the corners.
- Loose upper lips (flews) hang slightly over the lower jaw's sides at rest.
- Black lips on both jaws, as the boundary of the pink: the upper lip is a thin black ribbon laid on the
  surface (a decal); the lower lip is the jaw's black rim. Pink (gums, tongue, roof) only inside it.
- Still to come with the rig: the skin at the mouth corners, weighted half to the jaw bone, so the pink
  inside runs smoothly from upper to lower jaw when the mouth opens (panting, eating and drinking, howling).
- 3,818 triangles (body and jaw).

## Block-out v5 (15 Dec 2026, owner: the black line is the mouth)

- The mouth opens along the black line. One smile curve (`smile_z` in `skeleton()`) dips a little behind
  the nose and sweeps up to the corner; the muzzle is split exactly along it (`split_along`): above is the
  upper lip, below is the lower jaw. The jaw is built from the same head shapes plus the chin, so the two
  halves meet along the line.
- The hinge is the corner of the smile, the line's high end: the mouth opens from there.
- Black lips on both halves: a thin ribbon on the upper lip, hanging a little over the jaw (the loose upper
  lip at rest), and an exact black band along the jaw's top edge. Pink only inside: the mouth cavity (an
  inner shape, as games do it, so nothing pokes out at the corners), the gums and the tongue.
- 3,890 triangles (body and jaw). Closed, the black line no longer runs down behind the corner: the cut stops at the jaw's underside and the jaw reaches a little behind the hinge.

## Coats and pads (15 Dec 2026)

One model, any coat. `coat.py` writes a colour attribute on the mesh (`coat`, glTF COLOR_0): R the
light "points" pattern (muzzle and cheeks, a bib down the chest, belly, inner and lower legs, under the
tail), G height above the ground (socks at any height), B tail tip. The heart on the rear is drawn per
pixel from the model's coordinates (`coat_params.json`), so it stays crisp. Pads, nose and eyes are their
own materials: pads pink or black, nose black or liver, eyes blue, brown or one of each (left/right).

The 10 coats are in the schema (`coat.variants`): solid black, white, copper; black with a white heart on
the rear (owner: the white belly comes up between the hind legs to a heart under the tail; replaces solid
grey); black, grey and copper with white points; black with white socks and tail tip; copper with white
socks; piebald (seeded patches, different on every dog).

- Review: `art/animals/alaskan_husky/coats/` (coats.png, coats-team.png, heart.png, pads.png).
- Game: `godot/dog_coat.gdshader` and `godot/dog_eyes.gdshader` follow the same rules with per-dog
  uniforms; written, not yet run in Godot (check COLOR arrives unchanged on import).
- Pads: one big pad and four toe pads under each foot, the set measured from each sole to span 90% of it.
- Eyes (owner, 15 Dec 2026): drawn the cartoon way and laid flat on the face (no bulge): an almond to
  rounded-pentagon shape, nearly level (a steep outer tilt and a narrow almond read villainous), larger
  for a younger, cuter look; layers a hair apart: a thin black lid border (shows on every coat), the iris
  filling the shape (brown or blue per eye), a big black pupil, a large glint upper outer and a small one
  lower inner, so the whole eye reads wet. Close-ups: `coats/eyes-pads.png`.
- Eyes halfway between the almond and the round shape (owner, 15 Dec 2026); the two glints stay.

## Fur and the X-back harness (15 Dec 2026, a start)

`fur.py`. Fur cards: alpha-cut cards carrying a soft tuft texture (`fur_tuft.png`: wide overlapping locks
with rounded tips; the first, thin-strand version read spiky), rooted in the coat and lifted along the way
the fur lies: about 150 per side on the ruff (neck, behind the cheeks, chest), 80 on the tail brush, 60 on
the "pants" behind the thighs. Each card keeps its root's position and normal, so the coat rules colour it
like the fur it grows from (white under the tail, the bib, the heart).

The X-back harness is its own part (`<id>_harness`): a collar at the base of the neck, a strap down the
chest and between the front legs, side straps back along the ribs that rise over the loin and cross on the
back (one side drawn; the Mirror makes the X), and the tug loop above the tail. Cards rooted under a strap
are their own part too (`<id>_fur_under_harness`), hidden while the harness is on, so the straps lie flat.
In Godot: show the harness and hide that part, or the reverse. Harness colour per dog or per team.

- Review: `art/animals/alaskan_husky/coats/fur.png` (three coats, without and with the harness, side and
  rear); `coats-team.png` now shows the team harnessed.
- 5,555 triangles with fur and harness: over the proposed 4,000. To bring down: fewer, wider cards, and in
  Godot a lower level of detail for the far pairs (fewer cards; they are 40 px tall).
- Still to do: side straps that run along the lower ribs before rising (now a straight diagonal); padding
  and a little thickness on the straps; the cards' glTF alpha mode (alpha scissor in Godot).

## Two sets, the real X-back, fur direction (15 Dec 2026)

- The smooth models (no fur cards) are the first set of ten: `coats/coats.png`. The furred set (fur over
  the whole body, `<id>_fur`) is the second: `coats/coats-fur.png`. The fur is its own part, so one model
  gives both.
- X-back harness as the owner set it from reference photos: a neck loop low at the base of the neck (the
  pull comes from the rear corner, so nothing lifts it up the neck); a chest piece down the sternum that
  splits and rises behind each armpit; a diamond on the back (front corner at the neck loop, side
  corners behind the armpits, rear corner over the hips, where it ends and the tug loop sits); an X
  inside the diamond. The tail is not involved (straps are laid on the body with the tail removed).
  Views: `harness/x-back.png`.
- Fur direction: back and down over the body toward the tail and feet; down the legs, longer and lying
  along the back edges of the front legs and thighs; a whorl in the middle of the chest; flaring out and
  back from the cheeks and behind the jaw; along the tail.
- Owner (15 Dec 2026): the cards read chunky and "oily". Next: fur drawn the 2D way (in the coat's
  texture and shading, with a few silhouette tufts), options under discussion.
- Triangles: smooth 3,703; fur 3,422; harness 1,122.

## Three ways to draw the fur the 2D way (15 Dec 2026, prototypes)

`fur_styles.py`, on a grey and white dog with the heart (`art/animals/alaskan_husky/fur-options/`):

1. Painted strokes (UV): the body is unwrapped and a stroke map painted along the fur's direction (dark
   strokes for the shadows between clumps, light for the tops); the shader shows them most where light
   turns to shadow and toward the outline. One grey texture for every coat. No extra geometry.
2. Strokes plus a drawn fur edge: the same, plus about 260 thin fins per dog only where fur makes the
   outline (ruff, cheeks, tail, pants, back of the legs, belly line), lying back along the fur, cut by a
   hard-edged fringe (`fur_fringe.png`) and lit like the coat. 1,044 triangles.
3. Fur shaped into the outline, cel shading: pointed tufts blended into the shape at the same places,
   coloured by the coat beneath them, three flat tones and the strokes lightly. 2,690 triangles.

Owner to choose. The direction rules (`fur.direction`) carry over to whichever is chosen.

## Fur option 1 chosen; the rig and the run (15 Dec 2026)

- Owner chose fur option 1 (painted strokes in the UV texture). The fur cards stay in the files for now.
- `rig.py`: bones from the measured skeleton (spine, neck, head, jaw, tail, ears, four legs; every
  bone's local X is the dog's left-right axis, so side-view bending is a rotation about X); the body
  weighted by distance relative to each bone's thickness, legs and ears only on their own side; the
  lower jaw rides the jaw bone.
- The run: a dog's rotary gallop, one stride in 16 frames (24 fps), with two flights a stride (owner:
  dogs have all four feet off the ground twice a stride, a horse once): stretched out after the hind
  legs push off, gathered after the front legs push off. Each leg is planted for about a quarter of the
  stride, the left before the right, paws level while planted; the back stretches and arches with the
  flights; two bobs a stride; head steadier than the body; tail streaming back; ears back; panting.
- Review: `art/animals/alaskan_husky/run/` (run-side.gif, run-sled.gif, run-sheet.png) and
  `alaskan_husky-rigged.glb` (body, jaw, rig and the "run" animation, for Godot).
- To do: feet exactly on the ground (foot IK), the harness on the rig, the other actions in the
  roadmap (trot, slow, stop, sleep, tangle, crab, scoop snow, limp, the yard).

## Gaits: walk, trot and run (15 Dec 2026, owner's notes)

`rig.py` GAITS, one action each in `alaskan_husky-rigged.glb`; `run/footfalls.png` charts the timing.
- Walk: four beats, each foot lands separately, lateral sequence (hind left, fore left, hind right, fore
  right); each foot down about 65% of the stride, so two and three feet on the ground in turn; the hind
  reaches to near or just ahead of the fore foot's last print.
- Trot: two beats, diagonal pairs (hind left with fore right, then hind right with fore left).
- Run: a rotary gallop with opposite leads (hind left, hind right, fore right, fore left: the footfalls go
  round the dog), two flights a stride (stretched out and gathered), more reach and a more flexible back
  to lengthen the stride. (The first version was a transverse gallop: fore left before fore right.)
- In every gait the head moves in a circle: the neck's two joints a quarter-turn apart.
- Loops: `run/<gait>-side.gif`, `run/<gait>-sled.gif`; every frame: `run/<gait>-sheet.png`.

## Held poses (15 Dec 2026, owner's notes; first pass)

`poses.py` (after `rig.py`); one action each (`pose_<name>`) in `alaskan_husky-rigged.glb`; each pose
settles so its lowest point rests on the snow. Sheet: `art/animals/alaskan_husky/poses/poses.png`.
- Play bow and jumping up (alike: arched back, front legs reaching, back legs spread and stable; head up,
  toward the camera or tilted): both read well.
- Lying down, elbows under the shoulders, front legs ahead, jaw on the paws: straight paws with the back
  legs tucked (thighs arcing, paws by the ribs); crossed paws with the hips twisted so both back paws are
  to one side. Read as lying; the tucked back legs need a closer look.
- Sitting, square or with the hip cocked: close; the folded back legs (thigh, shin and hock stacked
  under the hip) need another pass.
- Curled, nose just behind the tail, front legs tucked, jaw on the thigh: the curve is there but the
  nose doesn't reach the tail yet and the dog sits a little high on its folded legs.
- Notes for later poses: a cat curls deeper; a moose or rabbit tucks its legs under the body.

Second pass (owner's notes, 15 Dec 2026): play bow and jump up approved. Lying: front paws flat on the
snow with a little bend at the wrist; the tail tucked along one side round the thigh. Sitting: more
upright so the hips come down; back paws planted, thighs rounded up, a slight V seen from the front (knees
out, paws in); the tail on the snow curling forward round one back leg. Curl: a ring flat on the snow
(rolling the hips rolled the whole back, so the bottom thigh is laid flat on its own), the bottom
elbow planted, the tail over the thigh toward the nose. Still to refine: the curl's tucked face and
tail across the nose, and the sitting tail. A straight-on view is added to the pose sheet.

Third pass (owner, 15 Dec 2026): play bow, jump up and sitting square are approved and kept in
`poses/finished/`; the bundled sheet shows only the poses still in work. Lying: the cheek rests on the
tops of the forearms with the nose turned to one side. Cocked hip, lying and sitting: the hips roll
about the spine while the chest rolls back so the shoulders stay square; the bottom thigh lies flat.

Why the curl is hard, and the fix: the hips are the root of the spine chain with both back legs on it,
so rolling the hips rolls everything; four back and two neck joints share about 300 degrees of bend, so
the distance-based skin pinches; nose, tail and thigh do not touch anything (no contact or targets); and
settling only lowers the lowest point. Fix: a pelvis bone of its own, more back joints, IK targets for
the nose and tail tip, and corrective shapes for the deep bend and the sitting thighs (loaf-shaped: a
flatter inner edge, a fuller rounded outer side, the leg coming out from under that disc of muscle).

## Limping (owner, 15 Dec 2026)

`walk_limp` and `trot_limp` in `rig.py`: one fore paw tucked and never touching; the other leg of that
pair steps toward the middle; the sound pair stays down longer and takes more weight; the head lifts as
the sore paw would land. Loops in `run/`.

## The rig, second version (15 Dec 2026, owner's notes)

`run/rig.png` draws every bone over the dog (side, above, front), with the end points named.
- A pelvis of its own (croup to the point of the buttock), off the root, carrying the back legs and the
  tail: the hips roll and tilt without turning the chest. Cocked hips (lying and sitting) roll the pelvis.
- A shoulder blade on each side (owner: the front leg's top point was too low): from just below the
  withers down and forward to the shoulder joint, which now sits higher; the upper arm hangs from it.
- End points: under the chin (off the jaw), each cheek (they deform: puff, squash, rest on a forearm),
  the tail's base (`tail0`) and tip (`tail_tip`). Chin and tail tip are markers and controls, no skin.
- Wagging: `wag` and `wag_happy` (wider, faster, the hips swinging too), driven from the tail's base,
  each joint following a little later and wider so the tip whips.
- Limping fixed (owner: both far legs froze): only the sore paw is held; the other three keep going.
  A sore hind leg (`walk_limp_hind`, `trot_limp_hind`) is lifted up under the body, not held forward,
  its paw curled a little; the other hind leg steps toward the middle.
- Sitting: the paws are placed with Blender's IK and kept as plain rotations: the rump pinned to the
  snow, the body at the angle that puts the shoulder joints one front leg above the snow, the wrists
  just above the snow under the shoulders with the front paws flat, and the balls of the back feet on the
  snow ahead of the hips (owner: the front paw points belong on the ground when sitting).

**Ears and limp, v2 (15 Dec 2026).** The ears stay part of the main body mesh (they share its coat,
strokes and outline, so there is no seam) and each ear now has two bones: `ear` (base to middle) and
`ear_tip` (middle to tip, so the tip can fold). Expressions are short actions on those bones that can
play over any gait or pose (in Godot, through an AnimationTree blend or a second AnimationPlayer
limited to the ear and head bones):
- `ears_focused`: both ears upright and turned front and centre (concerned or focused);
- `ears_back`: both ears tucked back flat (upset or uncomfortable);
- `ear_twitch`: one ear flicks twice and the head tilts (thinking or confused), 12 frames;
- `ear_bent`: the left ear's tip folded forward. The fold is faint so far because the ear tip has
  only a few vertices left after decimation; it needs the ears kept out of the decimation (as the muzzle is).

See `run/ears.png` (front and side) and `run/ear_twitch.gif`. Limp v2 for a front limp: the sound
front leg reaches 30% further and the two hind legs land almost together with one bigger bob, so the
back end hops to help. For a hind limp, the sound hind leg reaches 30% further. The glb now has 20
actions (gaits, limps, wags, ears, poses).

**Poses, planted feet, harness and new run actions (15 Dec 2026, from the owner's photos).**
- Curl: the dog lies on its side and the back and neck round belly-in, which makes a ring on the snow.
  The legs fold into the middle, with the back legs reaching forward so the nose comes to about the top
  knee (the owner: about the knee, not on the thigh). The tail wraps round to the nose. From above it is a
  round bundle of back and flank with the face tucked in (`_curl_contacts` in `poses.py`).
- Sitting: the hock lies flat on the snow from the heel (a little ahead of the hip) forward to the paw,
  which lands behind and outside the front paw. The knee points forward and out, so the thigh is a disc
  beside the body and the back legs make a V from the front. The legs are placed exactly with a two-bone
  solve (`_two_bone`); Blender's IK pole had no effect for this leg. In the tucked-leg sit (`sit_cocked`)
  the right back leg flops out wide, heel and paw on the snow, while the spine stays upright.
- Bent ear: the ears now keep detail through decimation (as the muzzle does), so a folded tip reads.
  `ear_bent` in a coat variant (copper with white socks, piebald) folds that dog's left ear tip; in Godot
  the fold is a SkeletonModifier3D (`ear_fold.gd` in Balance) on top of any animation.
- Planted feet (`plant_feet`): in every gait, from landing to lift-off each pad sits at snow height and
  slides straight back at an even speed; the two upper leg bones are re-solved to reach it and the paw
  keeps its angle.
- Harness on the rig: the X-back harness is skinned to the same bones and exported in the glb (material
  `harness`, recoloured per team in the game). See `run/harness-run.png`.
- New actions: `crab` (a trot angled 20 degrees off the line, the spine bowed back and the steps going
  across), `tangle` (a walk with the left front leg caught out to the side over a line, the dog looking
  back), `scoop_snow` (neck, head and jaw only, 20 frames, to play over a trot or run: the head dips to
  the inside with the mouth open, then back to the centre with no correction; the spray is a particle
  effect in the game), and `breathe` (48 frames, a slow breath over any lying pose for sleeping).
  Sleep is one of the lying poses (curled, straight, or with the hip tilted) plus `breathe`.
- The glb now has 24 actions.

**Lying, curl v4, collar and transitions (15 Dec 2026, owner's notes).**
- Box method: describe a pose by the box round the dog and which face of it rests on the snow. Curl:
  the long side along the flank is on the snow (one back leg, belly, same-side front leg, neck, cheek,
  nose), so the dog lies fully on its side (root rolled 90 degrees) and rounds belly-in. The back legs
  are straightened forward under the body, each in its own level plane, with the paws bundled in front
  of the belly beside the curled front paws (pads showing). The bushy tail is fitted so its tip touches
  the tip of the nose (about 3 cm).
- Back legs folded the dog way (owner: they curled like a person's): `_tuck_hind`, shared by sitting
  and lying. The knee goes forward against the belly, the hock lies flat from the heel, and the paw
  points forward.
- Lying hip tilt (`lie_crossed`): the pelvis rolls and the bottom (left) thigh lies flat on the snow,
  leg forward along the belly, while the chest stays square; the right front paw crosses over the left.
  The head rolls so the cheek rests on the forearms with the nose off to one side. The cheek bones
  (cheek.L/R) are on the rig.
- Toes: in the sits the front paws angle down from the wrist so the toes rest on the snow, and the back
  toes are no longer turned up.
- Collar: a flat band round the middle of the neck with a D-ring under the throat for the chain,
  riding on `neck1`, exported in the glb (hidden on the trail in the game).
- `lie_down` (32 frames): stand, sit (butt down first), drop one shoulder as that front leg folds, down
  onto the belly. `get_up` (30 frames): one front paw pushes up, then the other into a sit, then the back
  end rises last. See `poses/transitions.png`. 26 actions in the glb.

**Sledding props (15 Dec 2026):** `engine/props/sledding.py` builds the basket sled (runners with
plastic shoes and foot boards, brushbow, stanchions, slatted bed, side rails, sled bag, handlebar bow,
the hinged brake bar with its ice-teeth claws as its own object, the snow hook on the handlebar),
three arctic black spruce and three winter birch. Output in `art/props/sledding/`; in the Crystal
tutorial they replace the box sled and the cone "mountains".

**Emotion cues (15 Dec 2026, owner's notes and photo).**
- Teeth: upper and lower canines and small incisors, hidden behind the lips until the mouth opens
  (material slot 11, `teeth`).
- `hackles`: a blend shape (shape key) that raises the fur along the top line from behind the ears to
  the tail, strongest over the shoulders and rump, in uneven tufts; the game turns it up with the snarl.
- `snarl`: a broad stance with all four paws planted, shoulders lower than the hips, head down and
  forward, ears flat back, tail straight out behind, mouth open on the teeth, a slight shudder.
- `flinch_paw`: a friendly dog caught in a fight: turned away, ears half back, tail low; the left
  elbow goes round in counterclockwise circles while the wrist is limp and the paw dangles; the other
  three paws stay on the snow (pinned with the gait foot solver).
- `pose_tangled_down`: the dog that needs saving now: down, butt up, legs sticking out at odd angles.
See `poses/emotions.png`. 29 actions in the glb.

**The musher and the mittens (15 Dec 2026):** `engine/props/musher.py` builds a stylized musher to
match the huskies (mukluks with fur cuffs, snow pants, a long teal kuspuk with a fur-ruffed hood, thin
inner gloves) on a small rig, each part riding one bone, with `ride`, `duck`, `run` and `work` (the
cook stop); the hips are solved each frame so the feet stay on the board. The giant outer mittens
(red, fur-cuffed) stay on the sled's handlebar (`sledding.py`). Output in `art/props/sledding/`.

## The alpaca and the moose: one skeleton (16 Dec 2026, owner: "similar rigs/builds, so a pair")

`ungulate.py` builds hoofed animals on one shared skeleton (the same named points and edges, so one rig
fits both): spine, neck (three points), head, ears, tail, and per leg shoulder or hip, elbow or stifle,
knee or hock, fetlock and hoof. Each animal's measurements (`engine/subjects/animals/alpaca.json`,
`moose.json`, with sources) set the sizes; its parts switch on: the alpaca's topknot and fleece-thick legs,
the moose's shoulder hump, bell and palmate antlers (built per side, upturned palms with tines).

```
python3.11 engine/animals/ungulate.py alpaca --views   # block-out and the shape check
python3.11 engine/animals/ungulate.py moose --views
```

Block-out v1: alpaca 0.90 m at the withers, about 5,500 triangles; moose (Alaska bull) 2.0 m, about 5,200.
Review sheets (side, front, back at one scale, a 1.75 m person, the withers range in red):
`art/animals/alpaca/blockout/sheet.png`, `art/animals/moose/blockout/sheet.png`. Next, after the owner's
shape check: the rig (shared), then a walk, the alpaca's scamper and grazing, the moose's walk and stand.

## Birds (23 Dec 2026): the S Arctic's gentoo penguin, wandering albatross and brown skua

`engine/animals/bird.py` builds birds on one skeleton the same way (metaballs for one side and the centre line,
cut and mirrored, coloured by region): an upright posture for penguins and a level one for flying birds,
which come in two poses, standing with the wings folded and gliding with them spread. Measurements and
sources are in `engine/subjects/animals/<id>.json`.

```
python3.11 engine/animals/bird.py gentoo_penguin --views      # stand.glb and the shape check
python3.11 engine/animals/bird.py wandering_albatross --views # stand.glb, glide.glb (3.1 m span)
python3.11 engine/animals/bird.py brown_skua --views          # stand.glb, glide.glb (white flashes show in flight)
```

Block-outs for the owner's shape check: `art/animals/birds/<id>/`. About 4,200 to 6,500 triangles. In
Balance they stand in already (the penguin and skua on the S Arctic's shores, the albatross circling over
the coast); the rig and animations (waddle, hop, flap, glide) follow the owner's approval of the shape.
