# Idea: Loaf Achieved — a flour-dusted robot's first sourdough

## What the judge rewards (from RULES.txt)

In order: (1) on-subject — a tiny earnest kitchen robot dusted in flour,
proudly holding a hilariously lopsided sourdough loaf; (2) character charm
— a hopeful face and body language you root for; (3) comedic timing — the
sagging loaf, the flour cloud and the proud stance landing as one visual
punchline; (4) visual clarity — one focal point, clean silhouettes, read at
a glance; (5) warm, film-quality craft — appealing colour and light, a cosy
kitchen. Gate: a whole PNG or JPEG, at most 1 MiB, exactly 1024×1024.

## Composition choices, mapped to the criteria

- **One stacked focal column (clarity, comedy).** Loaf on top, robot
  underneath, both centred on a warm halo of light. The eye reads the joke
  top-to-bottom in one glance: huge loaf, tiny robot. The loaf is
  deliberately oversized (about 60% of the frame width) so the size
  contrast *is* the punchline.
- **The loaf leans, sags and threatens to slide (comedy, on-subject).** It
  is built from four overlapping ellipses: a main dome rotated −17°, a
  heavy lobe drooping low on the right, a smaller left shoulder and a
  belly. The wooden board tilts the same way, so the whole load reads as
  mid-slide. Pale scoring slashes follow the lean, and the crust carries a
  flour dusting — sourdough, not a generic bun.
- **One glowing eye, squinting with pride (charm, on-subject).** The face
  is a dark screen with a single large amber eye squeezed shut in a happy
  arc (layered strokes for glow), a raised brow, pink blush and a small
  pleased mouth. One eye keeps the silhouette unmistakable at thumbnail
  size and matches the brief literally.
- **Earnest body language (charm).** Both arms strain straight up to grip
  the board's edge (fingers drawn over it), feet planted wide on the
  counter, knees bent, amber ear knobs glowing. The robot
  stands *on* the counter — tiny is funnier, and it puts the whole
  character in frame instead of cropping at the waist.
- **Lost a fight with the flour (on-subject, comedy).** White speckles and
  soft patches cover the head (heaviest on top), apron, arms, feet and
  counter; a floury handprint sits on the apron; a tipped flour sack
  spills a mound at left; four soft flour puffs hang in the air and motes
  drift through the light. The apron (bib, straps, pocket with a little
  loaf emblem) says "baker" without a word of text.
- **Warm, uncluttered kitchen (craft, clarity).** Cream-and-honey wall with
  faint tiles, an arched window with a low sun at left, a round kitchen
  clock at top right, string lights kept out of the loaf's silhouette, wooden
  counter and cabinets, a checkered towel, a bowl of eggs. Props sit at
  the frame edges and low, so nothing competes with the robot-and-loaf
  column. A gentle corner vignette keeps attention centred.
- **Flat shapes, soft edges (craft within the medium).** The picture is
  drawn by a small standard-library rasteriser (signed-distance ellipses,
  rounded rectangles, capsules, arcs) with anti-aliased edges, layered
  translucent shading and highlights instead of hard outlines — closer to
  an animated-film concept frame than to clip art, and it compresses well
  under the 1 MiB gate.

## Iteration notes

First render viewed and revised: the loaf was shrunk and raised so it no
longer swallowed the robot's head and antenna; the eye arc was flipped to
a ∩ so it reads as a squinting eye rather than a second smile; the hands
were moved to grip the board from below at its ends (one had landed as a
teal paw-print on the loaf); scoring slashes were made shallower and more
diagonal so they read as cuts, not macaroni; flour puffs were moved off
the loaf to the sides; the jar shelf hidden behind the loaf became a wall
clock; and the rasteriser got a fast circle span-fill and tight rotated
bounding boxes so a run stays well inside the grader's time budget. A
second render was viewed to confirm the eye, hands and loaf silhouette,
then small polish (softer lobe highlight and head flour, rolling pin
brought to the counter's front edge) was applied and re-rendered.
