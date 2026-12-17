# People in the art engine

One human figure for Balance (owner, 16 Dec 2026; Balance-RPG `docs/characters.md`): one body and rig for
everyone, a face from parts, so the same parts make every character and let the player design their own.

```
python3.11 engine/people/human.py --views    # engine/out/human/human.{blend,glb}; sheet.png
```

- **Body:** metaballs from proportions (about 7.5 heads, 1.70 m), mirrored, A pose; clothes as regions
  (shirt, trousers, shoes).
- **Face:** the head its own mesh; chin as blend shapes (round base, `chin_square`, `chin_v`); eyes, nose,
  mouth, brows and ears by Loomis proportions; mouth shapes as blend shapes (`lips_full`, `lips_wide`).
- **Hair:** hairlines `hairline_round`, `hairline_bangs`, `hairline_widows_peak` (bald: none), cut exactly
  along the line; styles `style_bob`, `style_bun`, `style_long`, `style_curls` (a cloud of curls),
  `style_ponytail`. The game shows one hairline and one style.
- **Rig:** Godot's humanoid bone names; automatic weights; idle and walk. Face parts and hair ride the Head bone.
- **Colours** (skin, hair, eyes, lips) are set in the game (Balance `scripts/appearance.gd`).

Review: `art/people/human/sheet.png` (nine looks, front and three-quarter, and the body).
Next: smoother edges on the bob and long styles where they leave the face; hands; more styles from the
owner's sheet (side part, undercut, pigtails); the Research Station's people and the barnacled Grime.
