# Rules for building characters

These are the owner's rules for Balance's people, approved on 26 Dec 2026. They come from the corrections made to the first Characters-tab figures. Add to them, or edit them, as each new person teaches something (owner: "add/edit art rules as we go through these characters").

The code is in `engine/people/cast3d.py` (hair, beards, face), `kit.py` (the game's bodies), `paint_layers.py` (painted clothes) and, in Balance-RPG, `scripts/body_wrap.gd`, `scripts/town_dress.gd` and the town modules.

## Source and review

1. **Source of each look.** Each look comes from the person's row on Balance's Characters tab: body, hair style and colour, skin tone, eyes and clothes colour. Their Starting City sets the town clothes.
2. **Review sheets.** Proposals go to the owner four at a time, one card per person (`tools/portraits.gd`, `tools/portrait_sheets.py`).
   - Each new person in a batch has exactly one thing not yet approved (a hairstyle, a garment, a state), named on their card. Everything else on them is already approved, so approvals get faster as the cast grows. States are chosen per person to make that true (Balance `data/character_focus.json`).
   - The new thing is never hidden under something else, such as hair under a hat.
   - Each card shows every check view: front, true side profile, face, back, three-quarter and feet. The camera lines up with the way the body faces.
   - Each card also lists the look, what the person wears (every garment and accessory, and the state it's in) and the colours shown.
   - Labels are large enough to read.
3. **Approved means locked.** An approved person is fixed in the colours the owner saw them in (Balance `data/character_approved.json`).

## Body and face

4. **Face and eyes.** The face is painted on. Eyes are wide and sweet, with the lids lifted off the iris and no dark ring around the eye.
5. **Lash line.** The upper lash line is painted from the 3D eye itself and runs along the top edge of the whole eye, from the inner corner to the outer corner, matching the eyeball (not the pupil). Women also get a small flick at the outer corner. The lower lid line is only faint.

## Hair

6. **Hair zones.** Hair grows only in these zones, measured from each body's ear:
   - above the top of the ear, all round;
   - behind the ear, down to just under it, with the line falling to the nape at the back;
   - a sideburn in front of the ear that stops at the top of the ear.

   Hair never grows over the ear, in front of the ear below its top, or under the jaw. Long hair may hang below the zones, but its roots are always inside them. Hair long enough to reach the ear lies close to it, within its shadow, never standing away from it or passing through it. The zone's edges are smooth and round the ear in a curve, never cut in boxes that frame it.
7. **Short hair.** It hugs the head at the sides and gets gradually thicker up to the crown, with no hard steps. It's never thin enough to break into dots or streaks.
8. **Pixie.** The hair starts at the crown, with a side part. Its locks lie on the head and run out from the crown in every direction: across the forehead, down the sides to above the ears, and down the back. There's no small cap with a ledge round it.
   - The top is full and fairly flat back to the crown, then turns sharply down the back. A pixie's profile is not round.
   - The back lies close to the skull, rooted all the way down it, and its rippling edge ends just below the hairline at the nape.
   - The hairline is uneven, made of rippling locks at the forehead and sides.
9. **Hairline.** It's rounded and slightly higher at the temples than in the middle.
10. **Low ponytail.**
   - Its thickest point is not at the tie: it flares out and is thickest partway down its fall, then tapers, with flicks along the way.
   - It's tied at the base of the skull, above the hairline and near it.
   - It's full: five times the cross-section of a thin tail.
   - It leaves the skull at about 30 degrees, not square to it, so it falls close to the neck.
   - Gravity pulls it down onto the neck, and it lies on the back.
11. **High ponytail.** It's tied high and looks like a bun from the front. At the back it makes an S: it curls down where it's tied, as gravity drags it, then the tips flip back out.
12. **Long loose hair.** Gravity lays it: it falls straight down from the head until it meets the body, then lies on it. It still has volume and drapes, but its inner surface lies on the back and chest, with no gap. The hair starts where the back of the head leaves off.
   - Any lock that comes in front tucks behind the ear, comes forward beside the neck, and lands on the collarbone in front of the shoulder, never on the shoulder's crest. From there it lies on the clothes down the chest, touching them. It never kinks out toward the face.
   - The back has volume, growing gradually from the crown, and tapers to a set of rounded locks of uneven length, together making a smooth, rough V.
   - Anything worn over hair (a garland's ribbon) lies on top of it.
   - It moves with the body by sharing the skin's own bone weights: each point of the hair takes the weights of the body nearest it. The answer to hair moving is never more space from the body.
   - Garments made as shapes (skirts, collars, hoods, beads) are skinned to the body the same way, so hair, clothes and body all move from the same places.
   - A small, light strand falls in front of the ear (behind any tucked bangs) to the jawline.
   - Curls do the same: no flat shelf underneath. They hang lower toward the middle of the back, with an uneven edge, resting on the neck. They join into one mass, with no gaps between them.
   - **Side braid:** the hair gathers from the back of the head to below one ear, unbroken from the scalp. The braid hangs against the neck to the shoulder, then goes over it and lies on the shirt down the front. It never juts out to the side or arcs away from the body.
    - Long loose hair is swept back, as if a hand had been run through it: from the hairline at the temple and above, back over the top of the ear (close to it), to behind the shoulders.
    - There's a single lock between the ear and the bangs on each side.
    - The ear is never caught under the hair: the hair passes above the ear and tucks behind it.
    - On each side, one lock tucks behind the ear and comes forward in front of the shoulder; the rest falls behind the shoulders.
    - From the front, the hair's start on each side makes a soft M, not a low one.
    - The hair comes around the side of the head far enough that no inner hairline shows.
    - Bangs end above the brow and never cover a temple.
    - Hair lying on the back stays clear of it all the way to the tips, with no part cut off by the body. Long loose hair and braids move with the neck and upper back below the head, so the body's stance never cuts into them.
13. **Straight hair with framing.** Curtain bangs, long enough to tuck behind the ears. From a centre part they cross just above the ear-side tip of each eyebrow, tuck behind the top of the ear, and their ends flip out below and behind the ear lobe.
14. **Hair is a shape.** Hair is always a real shape, never paint, because it changes the silhouette.

## Beards

15. **Where a beard grows.** A beard grows inside one rounded outline, seen from the side:
    - the moustache line in front;
    - an upper line that rises to the ear side of the cheekbones;
    - a sideburn curving up the front of the ear: it narrows partway up, then flares wide again toward the crown where it meets the hair, never coming to a point;
    - rounded under the ear lobe and behind the corner of the jaw, never at a right angle. The ear lobe is always on top of the beard: the beard never covers any part of the ear;
    - a neckline that rises in one continuous line from under the chin.

    It never goes over the ear or around the neck. The beard and the scalp hair are separate layers that meet at the sideburn. A beard is thin at every edge of its outline and full inside.
16. **Thickness.** A beard is thin at its top edge, across the cheeks under the nose, and gets gradually thicker toward the jaw. It sits forward, so it's shorter near the ears than at the chin.
17. **Gravity.** A short beard stays on the jaw and never lies over the sweater. A full beard lies over the chest. Gravity pulls a beard down and forward. It fills in under the jaw, and a long beard reaches onto the chest.
18. **One rounded shape.** Every beard is one smooth, rounded shape across the jaw. It never reads as two parts, and there's no shadow line at the chin.
19. **Jaw corner.** Where the jaw turns under the ear, the beard carries on around the corner. It has the same length and direction as along the straight jawline from the chin, so it joins the rest of the beard seamlessly. It covers the space below the jaw and on the high neck, but stays below the ear lobe. It is never a separate round puff.

## Clothes

20. **Painted clothes.** Anything that hugs the body is painted onto it, in this order:
    - skin;
    - shirt, trousers and boots, each in the person's colour;
    - details on top, such as the knit, the boots' sole and cuff, the sweater's shoulder seams, vines and trim.
21. **Edges.** Painted clothes stay within their own areas and never spread into the hands, neck or face. Edges are clean and smooth.
    - The collar is one straight, level line around the neck, never jagged.
    - A sweater's hem sits a little above the crotch, above the hip joints so the line stays straight (lower, the thighs bend it into a V), with its ribbed band.
22. **Turtlenecks and collars.** A turtleneck is thicker than most clothing: a real fitted roll around the neck, taller at the nape than in the front, with a rolled top edge.
   - A painted collar slopes: at the back it touches the hairline at the nape; in front it sits just above the Adam's apple, or goes under the beard. It's never level, which sits high on the throat.
23. **Sweater shoulder seams.** The seams run from the neck over the top of the shoulder, where the two strands cross. They then make a teardrop that points down off the shoulder onto the upper arm. The seams are only a little darker than the knit, subtle rather than hard lines.
24. **Shapes for the outline.** Anything that changes the outline is a real shape fitted close to the body, never a plain cylinder or box: coat tails, a kimono, skirts, aprons, sashes, the obi, hats, hoods.
25. **Layers.** Every garment hangs on the body's own outline at each height. Each piece worn over another sits one layer deeper out, so it touches the piece beneath. A ruffle or ribbon lies on its skirt, never hovering off it or sinking into it.
26. **Skirts.** Skirts and coats sit close on the waist, within the body's own size there, then hang from the hips. They never get narrower as they go down, and only widen where the design flares.
   - The body's outline at each height is its real outline, measured from its middle along each direction. Never use the furthest reach in each direction as a radius: that bulged 3 cm out in front of the belly.
   - Below the hips a skirt is a straight line out to the hem that just holds the legs, widening only where the design flares. It never follows the legs out at the knee (bell-bottoms).
   - People in long skirts and coats stand with their feet closer together, so a skirt looks from the front as it does from the side.
   - A band at the waist (an obi, a sash) sits close on it, as a skirt's top does.
   - **Long coat (Basket, after the browncoat in *Firefly*):** one garment from the shoulders to below the knee, open down the front over a button-down shirt, its front edges lining up from the chest through the waist to the hem. Long sleeves, darker leather cuffs a layer above them, all one colour of its own, apart from the shirt, trousers, skin and hair.
   - **Folded collars** (coat, button-down shirt): the fold's base is joined to the garment's top edge all the way round, from one front edge to the other. It rises a little away from the neck to the fold (at the back, as high as the nape hairline); the outer half falls back down and outward, the weight of it pulling it away from the neck, its loose edge resting on the garment nearer the shoulders than the neck. All the way round it's a V standing off the neck, and its square tips come down onto the collarbone. A coat's collar never reaches outside the coat; the shirt's collar sits small and close to the neck inside it.
   - A long coat is one garment: its skirts start exactly where its body ends, as far off the body, with one front edge from the lapel to the hem.
   - **Henley (Basket):** a placket, a yoke across the back, two chest pockets over the chest's fullest point, cuff seams, the top buttons open in a V, no collar. Not the knit.
   - **Sweaters:** a clean neckline, a scoop (low U in front, the base of the neck behind) unless the design says otherwise, and clean cuffs in a straight line round the wrist.
   - **Bird's hood up:** round over the head; in front a teardrop opening, round over the forehead and down the sides of the face, joining at the top of the sternum. Hood and sweater are one item, one layer: the opening is the sweater's only V, and the hood comes down over the neck and lies out onto the shoulders.
   - A coat is the topmost layer, its own garment: it stands clear of the shirt under it, and nothing on it follows the shirt.
27. **Boots.** Boots are painted onto the feet.
28. **Straps and vines.** Straps and vines run where real ones would. Acorn's vines make two loops, each from the side of the waist up over the opposite shoulder and back down to the same side.

## Accessories

29. **Following the body.** Everything worn is attached to the bone it sits on: the head for goggles, hats, hoods and garlands; the upper spine for things on the chest; the pelvis for skirts and sashes. It moves with the body as it stands, and is never left behind by the idle.
30. **On, never through.** Accessories sit on the body or hair, never through it.
    - A hat sits on the head, its band at the hairline, sized to that head; never at a fixed height.
    - It tilts up in front to show the face: its band at the hairline in front, lower at the back. It's sized to the head round a band an inch below the hairline, and wide enough for all of the head above its band.
    - The crown is the head's own size round that band, and as wide at the top as at the band. The brim is thin, about 4 mm (never a coin's thickness).
    - The hair under a hat is pressed to the inside of the crown. The hat never grows for the hair.
    - A sash is joined at the hip. Beads rest low on the neck and onto the top in front, in a smile's curve, higher behind; never in the neck, and always under the hair.
    - Goggles up rest on the head: their back edges on it, their lenses facing out along its slope where they sit.
    - Hair has no dimple or notch at the middle of the hairline: a clear part, or bangs all the way across.
    - **Spiked hair:** a ring of spikes, more in the middle, and more lower on the sides standing out from the head, not straight up. Each spike is placed, angled and sized a little differently, so it reads as a collection of spikes, not rings of them.
    - **Bun:** a defined knot that tightens again at the band where it meets the head. A man's bun is three times the size, its base unchanged, with bangs all the way across: their lowest point above the brows, a little higher in the middle than at the temples.
    - **Ponytail:** no small flicks.
    - A garland is attached to the hairstyle: its flowers nestle into the hair around the head, higher at the front than the back, the front just above the hairline (never on bare forehead).
    - A ribbon hangs from the garland's back.
31. **Two states.** Items worn on the head have two states, up and down, and the card says which one is shown.
    - **Goggles up:** on the hair, just above the hairline.
    - **Goggles down:** the goggles sit in front of the eyes, a layer above them.
      - The cups are bigger than the eyeballs and cover from just below the brows to the cheekbones.
      - The lenses sit in the plane through the brows and cheekbones, following the face's tilt, never pitched back to face the ground.
      - The frame extends back to meet the eye socket all round and the bridge of the nose, so no eye shows from the side (otherwise they're glasses).
      - The bridge rests on the bridge of the nose.
    - **The band:** it runs from each cup just above the ear and around the back of the head, on the head itself.
      - It sits over the base layer of hair.
      - It passes under a ponytail or bun, never around the hairstyle.
      - It touches the head all the way round.
32. **Hoods.**
    - **Up:** the hood goes over the head and hair, close to them. Its front edge sits above the forehead, with just enough hair showing to make the hair colour known. It's open around the face and comes down to the neck.
    - **Down:** the hood isn't drawn for now; its fold on the back read as a block. It comes back as a proper fabric fold.
    - A hood never passes through hair. Over a ponytail, a bun or long hair it stays down.

## Colour

33. **Contrast with skin and hair.** The Characters tab always names the colour actually shown. Clothes and accessories always look clearly different from that person's skin and hair. This includes hair pieces, garlands, ribbons and boots.
    - A sheet colour that already stands apart from the person's skin and hair is kept.
    - One that's too close moves to the nearest shade that does stand apart: lighter or darker first, then more saturated, then a different hue.
    - A replacement colour is never one that reads as anyone's skin, and never near-black.
    - **Touching edges:** where two parts touch and are meant to be different colours, they're substantially different: the top and trousers, the trousers and boots, a coat's skirts and the top. The same test as against skin applies.
    - Beads, buttons and other repeated items are evenly spaced along the body, so they look the same from every side.

## Checks before the owner sees anything

34. **Look first.** Before sending a sheet, I render every view and look at it myself. Balance's `tests/character_fit_test.gd` must pass too: it measures, with the idle playing, that goggle cups sit in front of the eyes and centred on them, that garland flowers are on the hair, that layered pieces touch the piece beneath, that long hair is clear of the body and lies on the back, that skirts sit on the waist, that hats hold the head and hair, that collar beads are evenly spaced, that boots stand apart from trousers, and that everything worn is attached to a bone.
    - Each card says what's new on that person this round (Balance `data/character_focus.json`).
35. **Problems to catch.**
    - hair, clothes or accessories passing through the body;
    - hair outside its zones;
    - colours that clash or melt into the skin;
    - jagged edges;
    - z-fighting;
    - items in the wrong state.

## Working through the cast

- **One design focus per character.** Each new character brings one element to get right (a hairstyle, a garment, an accessory), and we name the character with the element: Hinta's bun, Ash's beard, Laura's goggles, Hope's long hair, Sue's pixie and flamenco skirt. Once an element is settled, the characters after it move faster. The focus for each character is listed below as we go.
  - Amber Aubergine: curls; Cora Memory: grey curls (elder); Hinta DeWilde: bun; Ash Phoenix: full beard, low ponytail, kimono; Hope Springs: long straight hair; Laura DeWilde: goggles, hood; Molly Tauve: turtleneck, garland; Sue Shi: pixie, flamenco skirt layers; Terry Awhile: white curls; Tuck Enroll: straight hair on a man; Walter Log: short beard.
  - Buck Tradition: ponytail with a full beard; Dustin Mai-i: Basket's coat and hat; Flora Fauna: Ruby's festive collar and sash; Mark King: side braid; Martha Merrier: Basket's wide-brimmed hat over spiked hair; Rusty Razor: a man's bun, sloped collar.
  - Approved so far: Amber, Ash, Buck, Cliff, Cora, Flora, Hinta, Hope, Laura, Mark, Molly, Rusty, Sue, Terry, Tuck, Walter.
  - Next six, one new thing each: Wren Fair: Capital's Edwardian dress; Paris Stalsis: Ruby's work clothes; Dusty Days: Crystal's kuspuk; Boyd Howdy: Cotyledon's clothes; Buster Mauve: Coldspot's clothes; Malcolm Tent: Good Road's knit sweater.
  - Next: Cliff Hanger: straight hair with framing (curtain bangs); Sharp Tern: spiked hair, no hat; Angus Prime: a man's bun; Dawn Knight: Bird's hood up. Rusty Razor: Basket's button-down shirt.
- **The character suite.** While building characters, run Balance's `tools/run_character_tests.sh` (people and fit: body, clothes, rigging, placement), not the whole game's suite. The whole suite runs before a merge.

## Process

36. **Same-day records.** The owner's decisions go into these rules and Balance's docs the same day.
37. **Test suites.** While first drafts are being approved, run only the character suite. The whole game suite waits until every character's second draft is done.

## Garments as layers (owner, 27 Dec 2026)
38. Clothes are built as layers, not painted on the skin or shaped one by one. The slots, from the skin out: base (shirt, trousers), mid (sweater, waistcoat), outer (coat), then accessories (hats, beads, sashes). Each layer is fitted over the finished layer beneath it, not the bare body, with a set gap (base 3 mm, mid 6 mm, outer 13 mm).
39. A garment that fits the body is a shell made from the body's own surface, pushed out by its gap, with the body's own bone weights, so it moves exactly with the body. Its edges (neckline, cuffs, hem) come from its own map, baked in paint_layers.py (garment_<name>_<body>.png: R the garment, G its detail, B where it fully covers).
40. Where a garment fully covers the skin or a lower layer, that part isn't drawn, so nothing beneath can show through.
41. Necklines are cut by a ring round the neck's axis, wide enough for any neck, with the height doing the shaping. Cutting by height alone left the shoulder crests bare, and a measured neck outline caught the trapezius and notched the nape.
42. Build from the inside out: one base-layer garment at a time, approved alone, before the layer over it. The Henley first, then trousers, then the coat.
43. Loose parts (skirts, coat tails, collar folds) will have touchpoints pinned to the layer beneath, and free parts that may swing a set distance with a backstop. Stage one is shapes that move with the body; real cloth movement can be added later on the same data.
44. Every layer is tested across several idle frames: it stays outside the layer beneath, and the body is hidden where it's covered.
45. Approved (27 Dec 2026): the Henley and the trousers as base-layer garments. Within one slot, a garment that lies over another (an untucked Henley over the trousers' waistband) sits 2 mm further out, and the trousers reach 5 cm up under its hem so it never lies over skin.
46. The coat is the outer layer over the Henley and trousers: its body and sleeves are a shell 13 mm out, its cuffs a layer above that, and the Henley isn't drawn under it (inside the sleeves, right to the coat's cuff).
47. A backstop holds loose parts outside the layer beneath: every point at least that layer's gap plus its own from the body, measured against a smoothed surface (the coarse body's own faces tore the collar). It applies only below the neck; round the neck the collar stands off by itself.
48. Measure "in front" from the body's own middle, never from z = 0: the figure's middle at the waist is about 6 cm behind it, so one front edge of the coat was never found and the waist stepped. Edges are taken as most of the points have them, not by the single nearest point.
49. Buttons are painted on the garment they belong to, on its placket. Placed across the figure, they sat off the placket, because the idle pose twists the torso.
50. Hair joins the layer system later: the scalp is its touchpoint, and the hair hangs with a backstop against whatever layer is beneath it (sweater, collar, coat).
51. Approved (27 Dec 2026): Rusty with the larger man-bun and the trousers garment; Mark King.
52. A coat's body is cut at the neck by the same ring as the Henley's crew neck, so the shoulder crests by the collar are covered.
53. A folded collar has its own shading: the side facing the neck darker for depth, a crease along the fold and a line along the loose edge for definition, and a matte finish so it never reads white against the coat.
54. Garment maps that are tested by value (cuffs at 0.5) are sampled nearest, never blended. Blended, an edge passes through the tested value and draws dots along it.

## How garments are built (owner, 27 Dec 2026)
55. Every garment is a single piece: one mesh, with its parts (body, sleeves, skirts, collar, hood, cuffs) sewn together along shared edges, never separate pieces placed side by side. A seam is where two parts share a row of points, so they can't part, step or show a gap.
56. Garments are built in Blender (engine/people/garments.py) as games build them: the parts are pattern pieces sewn to each other along real edges (a collar to the garment's actual neckline, skirts to its actual waist), shaped once over the layers beneath, then saved into the kit with the body's bone weights. The game only puts them on and animates them; it doesn't build or place garment parts.
57. A garment's own surface is fitted over the layer beneath with its gap, and every one of its points is held outside that layer (measured against the true surface, not an outline) by a backstop.
58. Garments are symmetric: one half is built and mirrored, so paired details (collar tips, lapels, pockets, cuffs) land at the same height on both sides.
59. Shading belongs to the garment: its inside darker than its outside, for depth, and creases at folds.
60. Tests check what the owner sees: every point of every layer outside the layer beneath through the idle; paired details level with each other; edges continuous in all three directions; and the six card views checked, zoomed, on each body that wears it, before anything is called fixed.
61. Garments hang; they don't follow every curve of the body. From the fullest point of the chest or bust down, a coat's panels drop straight, spanning the hollows under the bust and over the belly. In front they span fully; at the sides and back mostly, so the waist eases in only slightly and runs smoothly into the skirts.
62. A garment's neck opening is shaped by its style. Two so far: a round neck, and a teardrop. For the long coat, the teardrop: round at the back and sides, the same distance from the neck all the way round until the garment drops off the collarbones; from there its front edges run straight down to the point of the V, at the waist; below the waist they fall away from the body as the skirts hang open.
63. The last few centimetres of a front edge are a turned-back facing that rolls a little out from the body, like a collar's loose edge.
64. Boundary rows are sewn in the order their own edges join them, never sorted by angle (a row that turns back on itself was sewn out of order and left holes).
65. Garments are built on the body as it stands in the game's idle, arms down at the sides (Balance tools/idle_pose_dump.gd writes the pose; the arms as they hang from the chest, the same on both sides), then carried back to the rest pose the body is skinned from. Built with the arms out, the armpits bunched and crushed when the arms came down.
66. Where the arm lies against the side, closer than two layers of the garment can fit between them, the cloth is pressed between the two. That is the only place the clearance test doesn't count, and it's under the arm.
67. A collar's weight draws a coat's top in onto the chest: its front edges come in close by the collarbones, covering them, and leave the whole of the shirt's V open.
68. Below the waist a skirt drapes as one smooth curve per column: over the hips it rises to clear them by about a third of the way down and then hangs straight past them, joined softly to the garment's own flare to the hem. A coat's body eases out over the hips for the last 12 cm above its waist seam, so the skirts don't have to jump out just below it. (Taking the most of the hips and the flare row by row bulged "as if the pockets were full of rocks".)
69. A collar's fold and loose edge are smoothed along its length; built column by column from the neckline's uneven points, it rippled like a ribbon.
70. Where parts are sewn together, each keeps its own copy of the seam's points, in the same place and with the same weights, so its lighting is its own. Shared, the lighting was averaged across the seam, and a dark wedge ran across the collar's fold as if the coat lay over it. The seam is a shadowed line under the fold.
71. A collar's front end lies down onto the chest over its last few centimetres, its stand lowering as it goes, to the square tip on the collarbone. Pulling only its last point down stretched one long, steep triangle across the collar.
72. A collar's outside (its leaf, from the fold out) is the garment's own colour, lit as the garment's top surface, with only a fine crease at the fold. The shadow is underneath: on its stand and on the coat's body below the leaf, wherever the leaf really lies over it (a line straight out from the coat meets the leaf within 5 cm, darker the closer), so the gap under each lapel reads as having depth. Shadow is found from the garment's own shape, never placed by a formula: by formula it fell beside the leaf on one body and under it on another.
73. Checks are measured, not judged by eye (owner, 28 Dec 2026: a thorn and a seam gap were called gone from zoomed pictures when they weren't). Balance tools/run_garment_check.sh renders each person twice, shaded and as an identification image with each garment in one flat colour, and counts on each garment's front the pixels much darker than the garment (a thorn or a wrong shadow) and any sliver of what's beneath enclosed by the garment (a gap). A garment isn't called fixed until that check passes, as well as the character tests and a look at all six views zoomed.
74. A seam's points stay exactly where they're sewn: the step that holds a garment outside the body never moves them. Moved, the collar's seam opened and the shirt showed through.
75. A garment's inside is darker only where it's lining: where the outer cloth turns back (a facing along the front edges, a collar's stand, the coat just below the collar's seam) its inside is the same cloth, barely darker. The end of each lapel is closed cloth from its seam round to its tip, its stand rising straight there, so no corner of the shirt shows through it.
76. Shadow is baked into each garment, as games do: every point darkened by how much of the space around it is closed off by the garment or the body within 6 cm (always dark under a lapel or collar, in the folds, the armpits), and by the garment's own cast shadow from the key light, above and in front, within 8 cm (a lapel's shadow on the coat below its edge, so the lapel reads from the front). The measured check reads this baked shade, so shadows meant to be there aren't counted as mistakes.
77. A collar's shadow (owner, 28 Dec 2026, mapped from the darkness in a photo of a shirt collar) is two triangles, one under each side of the collar, on the garment's own body. Each has one side along the collar's front edge, from where it leaves the neck to its tip; one side runs across the body from the tip in to the garment's front edge; the third runs back up. It's darkest against the collar's edge and is drawn as a map in the body's texture, so it stays crisp however few points the garment has there. Nothing else is baked dark under or outside the tip; that read as a thorn.
78. A collar's front edge parts from the garment's front edge: from the neck it runs out to its tip on the collarbone, about 4.5 cm from the front edge. The body between the two edges is where the shadow falls.
79. Approved (28 Dec 2026): the long coat as a single sewn garment, on Dustin Mai-i and Martha Merrier; both people approved.
80. One person may show more than one new item, if none of them lies beneath or touches another new item (owner, 28 Dec 2026). Hair and trousers can be tested together, and so can boots and a shirt. Items that touch or layer over each other (a shirt and the trousers its hem lies over, a collar and the hair that lies on it) are never new together on one person. Each review card still names every new item on it.
81. A new item that has passed on one person in a round no longer counts as new for pairing on the next (owner, 28 Dec 2026): once Rusty's rebuilt Henley passes, Mark's braid, which lies on his Henley, can be tested on Mark with his rebuilt trousers.
82. Until a town's clothes are approved, new hair on its people is short: a bob ending just above the shoulders, so it sits clear of a collar lying on the torso. Long hair is tested only on approved town clothes. Bald is a hairstyle to test too.
83. People from earlier rounds whose clothes or hair are still unapproved come back on the cards when the round reaches those items.
84. The Henley and the trousers are single sewn pieces now too (28 Dec 2026), keeping their approved looks: their edges (crew neck, open V, hem, cuffs; waist, ankle hems) are measured from their approved maps and cut cleanly in 3D, and their drawn detail (placket, pockets, yoke, seams, buttons, fly) is still read from the maps by the body's own texture coordinates. The Henley stands 5 mm off the body, the trousers 3 mm.
85. A sewn garment covers all of the body it hides, at every angle: its sleeve ends and hems run a centimetre past the last covered point measured, and the body stays drawn a few texels in from the edge of what a garment hides, so no background shows in the gap between a garment's edge and the skin (a pale tick at Mark's cuff and the back of the neck). The measured check counts these: background in a sliver by the garment, with the figure on both sides, in every view.
86. Past the edge of a garment's map, its detail is plain cloth: an empty map read as dark flecks and stray buttons along the piece's edges.
87. Hair is a layer too (28 Dec 2026): the approved shape, unchanged, moving with the body by the skin's own weights (each point takes those of the body surface nearest it), held 2 mm off the scalp in the idle, and outside the Henley's 5 mm wherever it lies on the shirt (a braid down the front). A hairstyle is a solid whose edge meets the scalp at its roots, so it isn't tested for clearance everywhere: it's tested to keep its place on the head through the idle within a millimetre, to lie outside the shirt where it lies on it, and (measured) for any skin showing through it.
88. Approved (28 Dec 2026): the Henley and the trousers as single sewn pieces; the bun and the braid as hair layers; Rusty Razor and Mark King. Later: bald, the bob, the boots; then Good Road's sweater and turtleneck, Dale Ease and Malcolm Tent.
89. Good Road's sweater is one sewn piece (28 Dec 2026): body and sleeves where the town's mask has the shirt, 6 mm off the body, its knit drawn from the mask on the chest and back only: no shoulder seams or other lines across the yoke (owner, 28 Dec 2026). Its turtleneck is the same cloth carried on up the neck, 10 mm off it, under the jaw in front and higher at the nape. Its top edge is turned down over itself, and the loose edge of that fold comes all the way down past the seam where the collar meets the body, lying on the shoulders, chest and back. The band moves with the neck at its top and the body it lies on at its foot. Its hem is level, 1.5 cm over the trousers' waist, and ends in its darker ribbed band all the way round (the band carried down with it, never the lighter knit below it); its cuffs run 1.5 cm on and ease out over their last 4 cm. Each point keeps the weights of the body point it was made from, and where the sweater runs past the painted one (up the neck) its texture is taken from the nearest point on it, so no face spans two islands of the texture.
90. A town's boots are one sewn piece: the foot and shaft up to the boot top, 6 mm off the body so the trousers' hems tuck inside, the sole, welt and cuff drawn from the mask.
91. Bald is the head with no hair: the painted brows and the beard, if any, as they are.
92. The bob (28 Dec 2026, from the owner's photos): straight from the crown, cut level at the jaw, clear of a collar and above the shoulders, its ends turning a little in; straight bangs just above the brows; its sides close outside the ears, within their shadow; the face open in front of the cheekbones. It's the short hair people wear until their town's clothes are approved, given for the round in Balance data/character_focus.json (states: hair_style), the sheet unchanged.
93. A hairstyle keeps its place on the head through the idle: where it lies on the head (within a centimetre), each point within a millimetre of the same body point throughout; hair hanging free may swing. Wherever it lies on a shirt or sweater, it stays outside it.
94. The bob is a woman's cut (owner, 28 Dec 2026): from now on it goes on women only. Malcolm Tent keeps his for now.
95. When people from earlier rounds come back, each item they wear is shown in every state it has: a hood up and down, goggles up and down.
96. Turned-down collars and cuffs have rounded edges (owner, 28 Dec 2026): a loose edge curls under, a few millimetres across, back in towards the cloth beneath it, never a cut edge turning at right angles. The sweater's fold and cuffs do this.
97. A turned-down collar casts its shadow (owner, 28 Dec 2026): on the garment beneath, along the fold's loose edge where it meets the body of the garment, at most 30% darker (halved by the owner), darkest at the edge and fading over about 2 cm, drawn into a map by the body's texture places (as the coat's collar shadow). The fold and the curls themselves don't take it, nor do faces that cross a seam of the texture.
98. A sweater's collar, its fold, its cuffs and its hem band are ribbed (owner, 28 Dec 2026): soft ribs 7 mm apart, running straight along the arm and up the neck; the cuffs and hem 3.5 cm deep in the darker band colour, their top edge clean. Ribs fade where they're finer than the screen can show, so they never shimmer.
99. Every hairstyle is a layer (28 Dec 2026): ponytail, spiked, pixie, straight, curly and short curls as well as the bun, braid and bob, each the approved shape moving with the body. Where it lies on a garment that stands well off the body (Good Road's sweater, its turtleneck and fold), it's laid over that garment, 3 mm outside it (a version of the style for that garment). The fit test measures hair on a shirt from the shirt's own faces: at least 1 mm outside them.
100. To test all the variations (owner, 28 Dec 2026): each new hairstyle first goes on approved clothes (Basket's Henley and trousers, Good Road's sweater), one per person; an outfit can be chosen for the round (Basket's shirt rather than the hat and coat) so the hair shows.
101. Approved (29 Dec 2026): the ponytail over the sweater (Lee Starbeard), the pixie (Ollie Oxen).
102. Hair grows down to the hairline (owner, 29 Dec 2026): a style's texture (curls, locks, spikes) runs all the way to where hair stops on the skin, in front of the ears, at the sides, the back and the front, never stopping at a hat's line. Round curls break up the hairline's straight edge, touching or overlapping as they go. Short curls are separate round curls standing half out of the hair beneath, never merged into a smooth surface; they grow behind the ears to the hairline, and never on the ear or its lobe (owner, 29 Dec 2026).
103. Spiked hair: every spike's tip touches one sphere round the head (about 5 cm out past the head's widest point), each spike pointing straight out from its middle. Spikes grow wherever the hair does, all round the back to the nape and in front of the ear down to the jaw, their roots joined so no scalp shows between them. Spikes are fairly broad at the root with rounded tips, spaced to fit the broad roots, and reach down to the hairline on the forehead (owner, 29 Dec 2026: no flat patch there).
104. Long straight hair is one smooth shell (owner, 29 Dec 2026): from the crown flowing evenly into the sides, close outside the ears, then the sheet down the back, in fine shallow strands, never ropes or lumps. Thin tendrils in front of the ears stay, joined into the sides.
105. Half up (owner, 29 Dec 2026, a new style): long hair with its upper half drawn back along the sides to a small knot behind the crown, the rest falling loose down the back as in rule 104.
106. Curly bangs sit high enough for the eyebrows to show (owner, 29 Dec 2026).
107. Nothing shows through hair (owner, 29 Dec 2026): no garment, and no skin other than the ear and face, may be seen as a patch closed in by the hair in any view. The garment check measures this (tools/garment_check.py: "through hair").
108. A hood is part of its top, sewn on at the neckline (owner, 26 and 29 Dec 2026): up, a shell about 2.5 cm off the head round the back and top, open round the face; down, turned back and lying on the upper back. Every hooded top is made in both states. Up only over short hair (pixie, spiked, short curls, bald).
109. A skirt, apron, wrap, sash or robe hangs from the body itself: its shape and its weights come from the body's own points, never the hands hanging beside the hips. A sleeveless top (waistcoat, bathing suit, bib) loses only its arms at the armhole.
110. Every sewn piece is fitted over the pieces beneath it, inside out (owner, 30 Dec 2026): each names what it lies over ("under"), is built outside those pieces as they stand in the idle, a sleeve over a sleeve and a body over a body, and where it lies close over one it moves with it, taking its weights. The fit test measures it: through the idle, wherever a piece lies over one beneath it, every point is at least 1 mm outside it.
111. No top reaches below the crotch (owner, 30 Dec 2026: "why are you making shirts as having crotches"): a top's hem stays above the lowest point of the body's centre line. Anything longer is a skirt sewn onto the top's hem, starting exactly where the hem ends and moving with it there (a kuspuk, a tunic, a coat's tails).
112. Overalls are one garment (owner, 30 Dec 2026): the legs, the bib and two straps over the shoulders onto the back, cut from the body as one piece and lying on the shirt. Pockets and other flat details are drawn into a garment's map (a shade darker with a stitched edge and rounded corners), never boxes standing off the cloth.
113. A hood (owner, 30 Dec 2026): sewn on at the neckline at the angle it runs, low in front and high at the back; it rises smoothly out of the top, falls out towards the shoulders below the ears, and closes round the head over the hair; its two front edges meet in a V on the centre line where the collarbones meet. Cloth is 0.5 to 4 mm thick; a hood's rolled rim is about 9 mm. Down, it lies down the back to about the bra line, and its drape may go past a seam.
114. Hats hold the whole head and hair through the idle, a hairstyle worn as a layer pressed under the crown too, and things carried (a sword) stay at least 3 mm off the body and clothes; the fit test measures both. A tricorn has a crown with its top and a brim 1 mm thin turned up into three corners. A cutlass hangs off one side at the hip, clear of the leg.
115. A skirt is the same colour as the top it goes with when it's given the same colour: every piece without a map is shaded as a top's plain cloth.
116. A scoop neckline stops above the bust; a sleeveless top's armhole is one clean cut round the shoulder.
117. One bun for everyone (owner, 30 Dec 2026): the man's, with its knot three times the size and its bangs.
118. Long straight hair falls round the back and sides of the head as one sheet (owner, 30 Dec 2026: it read as a bob with ropes beneath): each line round it hangs straight down, resting on the shoulders and lying on the back, its sides going round behind the shoulders, so long hair's outline shows from the front and side; smooth, its ends a soft curve higher at the sides.
119. Every layer is fitted over the whole of the piece beneath it, its body over that piece's body and its sleeves over its sleeves (30 Dec 2026: the body's half of each lookup had held only the faces touching a sleeve, so a waistcoat sat inside its shirt at the hips).
120. Overall straps sit over the middle of each shoulder, between the neck and the shoulder's tip, worked out from each body, never beside the neck.
121. Hair lying on a garment below the head moves with that garment, taking its weights; on the head it stays with the head.
122. No hair grows in front of the ear below the ear's middle, for any style; a side braid has a lock down the back of the ear on its side, so no ear shows through from behind.
123. The side of long straight or half-up hair joins the sheet down the back in one broad blend at the jaw, with no crease for skin to show through. The thicker, earlier-receding sheet is for straight and half-up hair only.
124. A sewn piece's open edge within 1.5 mm of the centre line is on the centre line, so the two mirrored halves always meet.
125. Skin under a sewn piece is drawn 10 texels in from the edge of what the piece hides, so no gap is cut beyond a slanting edge.
126. A frock coat's front is continuous and its skirt goes all round; it buttons to the chest, and above that a broad collar and lapels turn back in a double triangle, never touching the neck.
127. An apron is its own garment, wearable over anyone's clothes and fitted over whatever they wear: a square bib like the overalls', a halter strap round the neck, and pockets drawn flat on it. The forge's apron is leather, the same shape 4 mm thicker, its soot drawn flat on it.
128. Overalls have a back as high as the front: a back bib rising to a point between the shoulder blades, where the straps cross and run up over each shoulder.
129. Long straight hair brings some loose locks forward over the shoulders as flat bands, so the back's V isn't broken by hair crossing the shoulder.
130. A wrap's top rises in a curve to its knot at the hip. The knot is a squared ball with tied grooves, and two ends of cloth hang from it, lying on the wrap.
131. A garment's inside, wherever it shows, is a little darker than the cloth (about 0.72 of it), not a white version of it. This applies to every garment except hair. (Owner's rule, 30 Dec 2026 at 19:43. It replaces the earlier white-inside rule.)
132. A band round the waist (an obi) moves with the waist alone, so its edges stay clean, and its bow sits on it.
133. A skirt sewn to a top's hem follows that hem round and lies over it, never tucked under, so no slit opens at the seam.
134. Embroidery has colours of its own and is drawn on the piece's own map. Its placement is the owner's: Joyce's flowers run down the skirt's sides.
135. A sword hangs against the hip and down the outside of the leg, inside the hand. An eye patch follows the brow, the bridge of the nose and the cheekbone, and its string runs over the temples and above the ears. A tricorn's three flaps are pinned to a rounded crown.
136. An apron's halter goes round the neck itself, above the slope of the shoulders, with no wave and with both edges lying on what's under them. Its pockets sit low on the skirt; the bib has none.
137. Where the back of a pair of overalls meets the straps, it is as wide as one strap at its narrowest. The back pockets sit high on the seat.
138. A sleeve can end in a band of a second colour (a cuff band), as on Ember's navy warm top with a yellow band.
139. Embroidery can run along a garment's edges, such as the neckline and cuffs, as well as down a skirt's sides.
140. A wrap opens in a slit up one leg below its knot. The knot's two ends hang from it as rectangles of cloth, a shade darker than the wrap.
141. Straight hair has flat front locks from below the ear instead of tendrils.
142. A headlamp is a strap round the head over the hair, with a brass lamp and a lit lens at the front. It replaces Woody's glowing thread.
143. A bow is sewn on as one piece. It has a small wound knot, two loops and two ends that hang down. Each loop is ribbon folded back on itself: narrow at the knot, broad and round at its end, and about half as deep as it is broad. The loops droop, and they are darker toward the knot and on their back layer. The ends are cut on a slant. Every part of the bow stays clear of the cloth beneath it. Ash's obi, the aprons' waist ties and Joy's wrap all use this bow.
144. An apron has a tie at the waist: a ribbon from the edge of each side round to the back, tied there in a bow.
145. An apron's bib is a trapezoid. It is wider at the waist, where its sides run out toward the apron's own edges, and it hangs taut as a sheet, bridging hollows such as the dip under the bust. It lies on what is worn on the body, not on a skirt beneath it.
146. A halter strap climbs and turns round the neck in one smooth curve. Round the neck it lies on the collar, never further out than at the neck's side and back, and never pulled in under what it crosses.
147. Forge soot is broad, soft smudges, dark across most of their width. They sit at the apron's corners and up the middle above the waist, overlapping and of different strengths.
148. An eye patch lies against the side of the nose from the bridge down, then crosses to just above the lowest point of the cheekbone. Its rim rests on the skin all round, and its middle stands off over the eye. The test checks every part of the eye, the inner corner included, from the front, both sides, above and below.
149. A hood that is up covers the ears. Its face opening stays in front of them, and it has room over them.
150. A frock coat:
    - has gold scroll and buttons down its front edge;
    - parts toward the knees, with a strip down the front where the top side lies over the other and casts a shadow on it;
    - has a thick turned collar that stands at the back and rolls smoothly round, with the lapels short of the armpit;
    - has sleeves to the wrist, with the shirt's white cuff showing at their edge.
151. Embroidery on a top can run down the front in a V from the neckline and round each wrist. On a skirt it runs up the full length of each side.
152. Long loose locks in front pool a little where they rest on the collarbone, wider there, then narrow to a long oval.
153. Garment checks treat a broad patch seen through a piece made with an opening (a slit, or a bow's gaps) as that opening. A sliver seen there is still a fault.
154. A ribbon stays the same width when it's tied in a knot on the same piece. An obi's bow is as wide as its band: the knot is as tall as the band, and the loops and ends are as wide. (Owner, 31 Dec 2026)
155. Mock up each garment first from a free sewing pattern, and follow its pieces and seams. For example, a hood's pattern piece returns to the neck seam a little tighter than its puff, because the excess cloth is never part of the piece first added to the garment. Patterns are reference only: only shapes measured from them go into the code, never the pattern files. (Owner, 31 Dec 2026; crop-hoodie pattern)
156. Collars are folded down flat against the coat, about 0.1 mm off it, with the gold border running up one front edge, round the neck and down the other along the collar's cut line. (Owner, 31 Dec 2026, Wren)
157. Sandals are one sewn piece: a sole under each foot, two bands across the foot, a band along the top of its outside from the front band back to the heel, and a strap round the heel. They are fitted from the body's own foot, and they leave the legs and feet bare: no painted trousers or boots. (Owner, 31 Dec 2026, Joy)
158. An eye patch hangs on two strings, one over each ear, resting on it. They meet at the back of the head on its centre line, tied in a small bow with its ends hanging. Anything fitted over hair or clothes (the strings, a headlamp) is placed once they are on. (Owner, 31 Dec 2026)
159. A hood's V sits between the collarbones. At the back, the hood comes in toward the top of the back as it returns to the neck seam, never out in a shelf. (Owner, 31 Dec 2026, Hugh)
160. A coat's notched collar runs from the base of the breastbone up to the lapel's tip where the breast begins, then the notch, then the collar's point at the collarbone, then round the neck. It lies flat on the coat, with its faces outward. Where the coat's neckline lies wider than these points, they sit a few centimetres out from its edge. Below the collar: a gold front edge and three pairs of gold knot buttons, the last pair at the hips. (Owner, 31 Dec 2026, Wren)
161. An apron's bib lies against the body below the bust, never out from it. Its sides curve from the narrow top at the straps out to the waist. A forge apron has a big centre pocket covering about 70% of the bib, and deep skirt pockets, with soot at their openings and just above them. (Owner, 31 Dec 2026)
162. A dress's side embroidery carries the skirt's side flowers up over the hips and ribs, a little forward of the side line, where the body's texture has a seam. (Owner, 31 Dec 2026, Joyce)
163. Long front locks of hair face forward, so from the front they spill wide at the collarbone and taper to a rounded point at the breast. (Owner, 31 Dec 2026, Tina)
164. Bare skin shades warm: its shadow turns red-brown, never grey or blue. (Owner, 31 Dec 2026, Joy)
165. A straw sun hat is woven all over. Its crown is rounded, with a downward crease along the parting line, and stands clear of the head and hair so none shows. A ribbon in the outfit's colour goes round the seam between crown and brim, on the top side. (Owner, 31 Dec 2026, Joy)
166. Long hair falling beside a collar stays within 3 mm of it in front view. It lands on the shoulder and spreads there, never tucking into the air above it. The V it makes in profile is rounded onto the shoulder. (Owner, 31 Dec 2026, Tina)
167. A raised hood's upper edge runs across the brow at the forehead hairline. Its front holds little cloth: it runs taut from the hairline down to the neck seam, pulled by the fabric's own weight and the hoodie's, never standing out in a shelf. (Owner, 31 Dec 2026, Hugh)
168. Embroidery carried up from a skirt onto the top keeps the skirt's own layout: the same vine line, spacing and distance off the vine, and the same flower design and size. No flower crosses a seam. (Owner, 1 Jan 2027, Joyce)
169. A piece cut from the body is split wherever the body's texture map has a seam, so nothing drawn on it smears along that seam. (1 Jan 2027)
170. Sandal straps join: the band along the foot runs into the heel strap in one smooth line. No strap ends in the air. (Owner, 1 Jan 2027, Joy)
171. A hat's crown follows the head's own oval at the hatline, so its foot sits close all round and never hovers. (Owner, 1 Jan 2027, Joy)
172. A raised hood is streamlined: from the ears it draws in toward the neck in one smooth line, with no bulge round the upper neck or jaw. (Owner, 1 Jan 2027, Hugh)
173. Embroidery carried from a skirt onto a narrower top keeps the skirt's density: the same number of flowers per patch of cloth, as well as the same share of the way round. (Owner, 2 Jan 2027, Joyce)
174. A ribbon's ends lie on whatever is beneath them, such as a hat's brim, and never go through it. (Owner, 2 Jan 2027, Joy)
175. A cut edge has no slots: a cut never leaves a lone gap inside the piece. (Owner, 2 Jan 2027, Joy)
176. A raised hood meets its top in a smooth gradient in front: it eases down onto the top and curves into the seam, like cloth slouching into it, never standing out in a step. (Owner, 2 Jan 2027, Hugh)
177. A hood over the ears rises broadly over them by its own shape. How far it stands off the head changes smoothly, with no step at any height, and pushes off the head and hair are smoothed across neighbouring points, so nothing wrinkles beside the ears. (Owner, 2 Jan 2027, Hugh)
