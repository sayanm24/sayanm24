# GitHub profile README (sayanm24/sayanm24)
**What:** animated profile README, Prussian blue + orange. Panels are SVGs in `assets/`; COMMITS.EXE is built by Actions onto the `output` branch.
**Run:** `python3 tools/commits/gen_commits.py --synthetic --out commits.svg` (real data needs GITHUB_TOKEN).
**Cinematic panels:** ray-traced offline in C (`tools/cinematic/`), embedded as looping 10-bit AVIF inside the SVG; text, ticker and commit cubes stay live SVG.
- `skills.c` -> assets/tech-stack.svg (36 s loop) | `name.c` -> assets/sayan.svg (16 s) | `bh.c` -> tools/commits/assets/bh.avif (8 s)
- `bh_plate.c` = still star plate. Build with `gcc -O3 -march=native -ffast-math -fopenmp X.c -lm`; order in `go.sh`; `assemble.py` wraps them.
- `hero/` -> assets/hero.svg (Blender/Cycles scene + `motion.py`, 8 s; portrait, name, badges are the untouched original pixels in `fg.webp`) and assets/nebula.svg (`neb.c`, 12 s). Needs `bpy`, CarConcept.glb, original panels as source.
**Rules:** commit as Sayan only, no co-author lines. Bump `?v=` in README when an asset changes.
**Status:** [x] hero exhaust (smoke, backfire, heat shimmer in `motion.py: exhaust()`) pushed | [ ] optional: "track weapon" version of the original car
[x] hero + nebula rebuilt, animated [x] pushed | [x] 3 panels rebuilt [x] pushed to main
