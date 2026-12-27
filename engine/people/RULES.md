# Rules for building characters

These are the owner's rules for Balance's people, approved on 26 Dec 2026. They come from the corrections made to the first Characters-tab figures. Add to them, or edit them, as each new person teaches something (owner: "add/edit art rules as we go through these characters").

The code is in `engine/people/cast3d.py` (hair, beards, face), `kit.py` (the game's bodies), `paint_layers.py` (painted clothes) and, in Balance-RPG, `scripts/body_wrap.gd`, `scripts/town_dress.gd` and the town modules.

## Source and review

1. **Source of each look.** Each look comes from the person's row on Balance's Characters tab: body, hair style and colour, skin tone, eyes and clothes colour. Their Starting City sets the town clothes.
2. **Review sheets.** Proposals go to the owner four at a time, one card per person (`tools/portraits.gd`, `tools/portrait_sheets.py`).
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
8. **Pixie.** It's as long at the back as the bangs are in front, with the same rippling edge.
9. **Hairline.** It's rounded and slightly higher at the temples than in the middle.
10. **Low ponytail.**
   - It's tied at the base of the skull, above the hairline and near it.
   - It's full: five times the cross-section of a thin tail.
   - It leaves the skull at about 30 degrees, not square to it, so it falls close to the neck.
   - Gravity pulls it down onto the neck, and it lies on the back.
11. **High ponytail.** It's tied high and looks like a bun from the front. At the back it makes an S: it curls down where it's tied, as gravity drags it, then the tips flip back out.
12. **Long loose hair.** It falls from the head, mounds a little where it reaches the shoulders, then hugs the body below. It still has volume and drapes, but its inner surface lies on the back and chest, with no gap.
    - Long loose hair is swept back, as if a hand had been run through it: from the hairline at the temple and above, back over the top of the ear (close to it), to behind the shoulders.
    - There's a single lock between the ear and the bangs on each side.
    - The hair comes around the side of the head far enough that no inner hairline shows.
    - Bangs end above the brow and never cover a temple.
    - Hair lying on the back stays clear of it all the way to the tips, with no part cut off by the body. Long loose hair and braids move with the neck and upper back below the head, so the body's stance never cuts into them.
13. **Hair is a shape.** Hair is always a real shape, never paint, because it changes the silhouette.

## Beards

14. **Where a beard grows.** A beard grows inside one rounded outline, seen from the side:
    - the moustache line in front;
    - an upper line that rises to the ear side of the cheekbones;
    - a sideburn curving up the front of the ear, thinnest at the ear's top front edge, where it meets the hair;
    - rounded under the ear lobe (the lobe sits above the beard) and behind the corner of the jaw, never at a right angle;
    - a neckline that rises in one continuous line from under the chin.

    It never goes over the ear or around the neck. The beard and the scalp hair are separate layers that meet at the sideburn. A beard is thin at every edge of its outline and full inside.
15. **Thickness.** A beard is thin at its top edge, across the cheeks under the nose, and gets gradually thicker toward the jaw. It sits forward, so it's shorter near the ears than at the chin.
16. **Gravity.** A short beard stays on the jaw and never lies over the sweater. A full beard lies over the chest. Gravity pulls a beard down and forward. It fills in under the jaw, and a long beard reaches onto the chest.
17. **One rounded shape.** Every beard is one smooth, rounded shape across the jaw. It never reads as two parts, and there's no shadow line at the chin.
18. **Jaw corner.** Where the jaw turns under the ear, the beard carries on around the corner. It has the same length and direction as along the straight jawline from the chin, so it joins the rest of the beard seamlessly. It covers the space below the jaw and on the high neck, but stays below the ear lobe. It is never a separate round puff.

## Clothes

19. **Painted clothes.** Anything that hugs the body is painted onto it, in this order:
    - skin;
    - shirt, trousers and boots, each in the person's colour;
    - details on top, such as the knit, the boots' sole and cuff, the sweater's shoulder seams, vines and trim.
20. **Edges.** Painted clothes stay within their own areas and never spread into the hands, neck or face. Edges are clean and smooth.
    - The collar is one straight, level line around the neck, never jagged.
    - A sweater's hem sits a little above the crotch, above the hip joints so the line stays straight (lower, the thighs bend it into a V), with its ribbed band.
21. **Sweater shoulder seams.** The seams run from the neck over the top of the shoulder, where the two strands cross. They then make a teardrop that points down off the shoulder onto the upper arm. The seams are only a little darker than the knit, subtle rather than hard lines.
22. **Shapes for the outline.** Anything that changes the outline is a real shape fitted close to the body, never a plain cylinder or box: coat tails, a kimono, skirts, aprons, sashes, the obi, hats, hoods.
23. **Layers.** Every garment hangs on the body's own outline at each height. Each piece worn over another sits one layer deeper out, so it touches the piece beneath. A ruffle or ribbon lies on its skirt, never hovering off it or sinking into it.
24. **Skirts.** Skirts and coats hang from the hips. They never get narrower as they go down, and only widen where the design flares.
25. **Boots.** Boots are painted onto the feet.
26. **Straps and vines.** Straps and vines run where real ones would. Acorn's vines make two loops, each from the side of the waist up over the opposite shoulder and back down to the same side.

## Accessories

27. **Following the body.** Everything worn is attached to the bone it sits on: the head for goggles, hats, hoods and garlands; the upper spine for things on the chest; the pelvis for skirts and sashes. It moves with the body as it stands, and is never left behind by the idle.
28. **On, never through.** Accessories sit on the body or hair, never through it.
    - A garland is attached to the hairstyle: its flowers nestle into the hair around the head, higher at the front than the back, the front just above the hairline (never on bare forehead).
    - A ribbon hangs from the garland's back.
29. **Two states.** Items worn on the head have two states, up and down, and the card says which one is shown.
    - **Goggles up:** on the hair, just above the hairline.
    - **Goggles down:** the goggles sit in front of the eyes, a layer above them.
      - The cups are bigger than the eyeballs and cover from just below the brows to the cheekbones.
      - The lenses sit in the plane through the brows and cheekbones, following the face's tilt, never pitched back to face the ground.
      - The bridge sits in front of the nose, which never cuts through it.
    - **The band:** it runs from each cup just above the ear and around the back of the head, on the head itself.
      - It sits over the base layer of hair.
      - It passes under a ponytail or bun, never around the hairstyle.
      - It touches the head all the way round.
30. **Hoods.**
    - **Up:** the hood goes over the head and hair, close to them. Its front edge sits above the forehead, with just enough hair showing to make the hair colour known. It's open around the face and comes down to the neck.
    - **Down:** the hood isn't drawn for now; its fold on the back read as a block. It comes back as a proper fabric fold.
    - A hood never passes through hair. Over a ponytail, a bun or long hair it stays down.

## Colour

31. **Contrast with skin and hair.** The Characters tab always names the colour actually shown. Clothes and accessories always look clearly different from that person's skin and hair. This includes hair pieces, garlands, ribbons and boots.
    - A sheet colour that already stands apart from the person's skin and hair is kept.
    - One that's too close moves to the nearest shade that does stand apart: lighter or darker first, then more saturated, then a different hue.
    - A replacement colour is never one that reads as anyone's skin, and never near-black.

## Checks before the owner sees anything

32. **Look first.** Before sending a sheet, I render every view and look at it myself. Balance's `tests/character_fit_test.gd` must pass too: it measures, with the idle playing, that goggle cups sit in front of the eyes and centred on them, that garland flowers are on the hair, that layered pieces touch the piece beneath, that long hair is clear of the body, and that everything worn is attached to a bone.
33. **Problems to catch.**
    - hair, clothes or accessories passing through the body;
    - hair outside its zones;
    - colours that clash or melt into the skin;
    - jagged edges;
    - z-fighting;
    - items in the wrong state.

## Process

34. **Same-day records.** The owner's decisions go into these rules and Balance's docs the same day.
