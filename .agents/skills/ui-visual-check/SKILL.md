---
name: ui-visual-check
description: Measure frontend layout results instead of guessing. Use after any change in frontend/ before saying anything about how the board looks.
---
# UI visual check
You cannot see the screen. An earlier report claimed "no horizontal scroll" while the Owner's screenshot showed otherwise. Never state a visual result you did not measure or see.

1. Run the app without live data: backend with OPTIONS_SOURCE=demo (see backend/.env.example), frontend with `npm run dev`.
2. If a headless browser is available (check `npx playwright --version`; do not add dependencies without the Owner's OK), load /option-chain at 1920x1080 and 1440x900, in Base and Greeks modes, and report numbers:
   - document scrollWidth vs window width (page-level horizontal scroll);
   - table container scrollWidth vs clientWidth;
   - every cell whose scrollWidth > clientWidth (clipped text): list the texts;
   - x-order via getBoundingClientRect: Call block right of the strike column, Put block left of it;
   - header row still at the top after scrolling the table down.
3. If no browser is possible: write "not measured", list 3-5 specific things for the Owner to check, and ask for a screenshot at 1920px width.
4. Report numbers, not adjectives ("clipped cells: 0", not "looks fine").
