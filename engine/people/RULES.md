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

   Hair never grows over the ear, in front of the ear below its top, or under the jaw. Long hair may hang below the zones, but its roots are always inside them. Hair long enough to reach the ear lies close to it, within its shadow, never standing away from it or passing through it.
7. **Short hair.** It hugs the head at the sides and gets gradually thicker up to the crown, with no hard steps. It's never thin enough to break into dots or streaks.
8. **Hairline.** It's rounded and slightly higher at the temples than in the middle.
9. **Low ponytail.**
   - It's tied at the base of the skull, above the hairline and near it.
   - It's full: five times the cross-section of a thin tail.
   - It leaves the skull at about 30 degrees, not square to it, so it falls close to the neck.
10. **High ponytail.** It's tied high and looks like a bun from the front. At the back it makes an S: it curls down where it's tied, as gravity drags it, then the tips flip back out.
11. **Long loose hair.** It falls from the head, mounds a little where it reaches the shoulders, then hugs the body below. It still has volume and drapes, but its inner surface lies on the back and chest, with no gap.
12. **Hair is a shape.** Hair is always a real shape, never paint, because it changes the silhouette.

## Beards

13. **Where a beard grows.** A beard grows only on the cheeks and jaw in front of the ear, and under the jaw toward the front. It grows from the jawline, so as it gets longer it can spread behind the ear to reconnect with the hair. It never wraps around the back of the neck.
14. **Thickness.** A beard is thin at its top edge, across the cheeks under the nose, and gets gradually thicker toward the jaw. It sits forward, so it's shorter near the ears than at the chin. It joins the hair through the sideburns.
15. **Gravity.** Gravity pulls a beard down and forward. It fills in under the jaw, and a long beard reaches onto the chest.
16. **One rounded shape.** Every beard is one smooth, rounded shape across the jaw. It never reads as two parts, and there's no shadow line at the chin.

## Clothes

17. **Painted clothes.** Anything that hugs the body is painted onto it, in this order:
    - skin;
    - shirt, trousers and boots, each in the person's colour;
    - details on top, such as the knit, the boots' sole and cuff, the sweater's shoulder seams, vines and trim.
18. **Edges.** Painted clothes stay within their own areas and never spread into the hands, neck or face. Edges are clean and smooth. The collar is level around the neck, never jagged.
19. **Sweater shoulder seams.** The seams run from the neck over the top of the shoulder, where the two strands cross. They then make a teardrop that points down off the shoulder onto the upper arm.
20. **Shapes for the outline.** Anything that changes the outline is a real shape fitted close to the body, never a plain cylinder or box: coat tails, a kimono, skirts, aprons, sashes, the obi, hats, hoods.
21. **Skirts.** Skirts and coats hang from the hips. They never get narrower as they go down, and only widen where the design flares.
22. **Boots.** Boots are painted onto the feet.
23. **Straps and vines.** Straps and vines run where real ones would. Acorn's vines make two loops, each from the side of the waist up over the opposite shoulder and back down to the same side.

## Accessories

24. **On, never through.** Accessories sit on the body or hair, never through it.
    - A garland rests on the hair around the head, higher at the front than the back.
    - A ribbon hangs from the garland's back.
25. **Two states.** Items worn on the head have two states, up and down, and the card says which one is shown.
    - **Goggles up:** on the hair, just above the hairline.
    - **Goggles down:** over the eyes, with the lenses lined up on the eyes.
    - The goggle strap goes around the head, close to it, never around a ponytail or locks.
26. **Hoods.**
    - **Up:** the hood goes over the head and hair, close to them. Its front edge sits above the forehead, with just enough hair showing to make the hair colour known. It's open around the face and comes down to the neck.
    - **Down:** the hood drapes down the back.
    - A hood never passes through hair. Over a ponytail, a bun or long hair it stays down.

## Colour

27. **Contrast with skin and hair.** Clothes and accessories always look clearly different from that person's skin and hair. This includes hair pieces, garlands, ribbons and boots.
    - A sheet colour that already stands apart from the person's skin and hair is kept.
    - One that's too close moves to the nearest shade that does stand apart: lighter or darker first, then more saturated, then a different hue.
    - A replacement colour is never one that reads as anyone's skin, and never near-black.

## Checks before the owner sees anything

28. **Look first.** Before sending a sheet, I render every view and look at it myself.
29. **Problems to catch.**
    - hair, clothes or accessories passing through the body;
    - hair outside its zones;
    - colours that clash or melt into the skin;
    - jagged edges;
    - z-fighting;
    - items in the wrong state.

## Process

30. **Same-day records.** The owner's decisions go into these rules and Balance's docs the same day.
