# Downloaded hair on the hero

The hero's head hair can come from a downloaded hair-card model instead of the
sculpted hair in `figure.py`. The scripts here fit the model to our head and
turn its cards into strands. The look stage then renders those strands with
the same Principled Hair material as the sculpted hair:

```
build_hero.py --stage look --hair 1 --hairasset build/3d/hero/hair_asset/hair_07_10.npz ...
```

## Current hair

"Realtime male Fashion Hair collection 07" by Vincent Freelance, haircut 10
(slick-back pompadour, slot 8 in its split). It is on Sketchfab
(https://sketchfab.com/3d-models/bf63cecf02aa4af7a5768529299c9cca) under
**CC BY 4.0**, so wherever the hero is shown the author must be credited,
for example "Hair: Vincent Freelance (Sketchfab), CC BY 4.0".

The download (`realtime_male_fashion_hair_collection_07.glb`, 24.8 MB) and
everything made from it live under `build/`, which git ignores.

## Wolf cut

There is also a wolf cut, haircut 1 from the same collection (long layers
with curtain bangs). It is `build/3d/hero/hair_asset/hair_07_1_wolf.npz`,
made with:

```
python -I fit_cards.py split07.npz 1 fit_07_1.npz 120000
python -I refine_strands.py fit_07_1.npz hair_07_1_wolf.npz 1.2 0.45 0 0.40 1
```

The settings differ from the slick-back's because a wolf cut is meant to
fall over the face. The side trim is off (`0`). The bangs are shortened, not
dropped: they end near height 0.40, at a level that varies per strand and is
higher in the middle than toward the temples. `fit_cards.py` also spreads
strands through each card's thickness (`CARD_THICK`, default 0.012) so that
layers don't read as flat ribbons. The last `1` turns on ear collision (see
step 4 below).

## GreedyEngine's wolf cut

"Wolf Hair" by Greedy Engine
(https://sketchfab.com/3d-models/d9010cfd1f304ec7a0300a49f30d039a), also
**CC BY 4.0**, so credit "Hair: Greedy Engine (Sketchfab), CC BY 4.0". It
came as `wolf-hair.zip`: `source/Hair.blend` (three card meshes, no head) and
one strand texture. Two things differ from collection 07:

- It has no head to fit. `fit_cards.py` fits it to one of collection 07's
  realistic heads instead (one scale and an offset), then carries it onto
  ours with that head's own fit.
- Every card maps the whole square strand texture, so the strand direction
  can't be read from the UV layout. `UV_AXIS=v` says the strands run along V.

```
blender --background --factory-startup --disable-autoexec --python export_glb_arrays.py -- Hair.blend raw_ge.npz
python -I split_cards.py raw_ge.npz split_ge.npz
REF_HEAD=split07.npz REF_SLOT=1 REF_FIT=fit_07_1.npz UV_AXIS=v ROOT_V=low python -I fit_cards.py split_ge.npz 0 fit_ge.npz 110000
python -I refine_strands.py fit_ge.npz hair_ge_wolf.npz 1.2 0.45 0 0.40 1 0.25
```

- `ROOT_V=low`: the roots are at low V on every card (checked: on all 396
  cards the low-V end sits higher). The usual rule, root at the end nearer
  the skin, flipped the bangs, whose tips rest on the forehead.
- The last `0.25` (`flare`) pulls hair that stands more than 0.18 off the
  head, below the crown, in to a quarter of that excess. Its nape layers
  flare well behind the head, and our deeper head stretches them further.

## Pipeline

The downloaded file is data only. Each step reads arrays and writes arrays;
nothing in the download is executed.

1. `export_glb_arrays.py` (Blender): imports the `.glb` and writes the
   world-space vertices, triangles, each corner's UVs and object names to an
   `.npz`. A `.blend` is read by appending its objects, never by opening it,
   with `--disable-autoexec`, so none of its scripts or drivers run. Solidify
   modifiers are switched off because they would turn each card into a closed
   shell.
2. `split_cards.py`: welds the vertices by position, splits the model into
   connected islands, and groups them by head into one record per haircut:
   that haircut's cards and the head it was modelled on.
3. `fit_cards.py <split> <slot> <out>`:
   - Finds the nasion on both heads from a dense surface profile.
   - Fits an axis-aligned scale and offset so the asset's cranium lies on
     our skin SDF.
   - Pushes any hair inside the skin back out.
   - Makes strands from each card. A card with usable UVs gets strands
     placed in UV space and mapped through its triangles. A card without
     them gets a geodesic centreline with cross-sections.
4. `refine_strands.py <fit> <out> [lift] [temple_z] [side] [hang_z] [ears]`:
   - Lifts the hair off the skin on top and at the front.
   - Drops strands that hang over the face.
   - Drops strands that run forward over the temples, where our cartoon
     face is wider than the asset's head.
   - Optional arguments: `temple_z`, `side` (0 keeps hair over the sides of
     the face), `hang_z` (how low bangs may reach), `ears` (1 by default),
     `flare` (below 1 pulls in hair standing far off the head).
   - Piecey ends (`CLUMP`, default 0.55): each strand gathers toward a
     nearby leader strand, by nothing at the root and up to CLUMP at the tip,
     so layers end in pointed clumps rather than an even fringe. All strands
     get a little frizz toward the tip, and about 1% become curved flyaways.
   - Collisions (`ears`, on by default): each strand is walked from root to
     tip and kept outside the skin (0.008) and the ears (`figure._ear`,
     0.016). A point that lands inside is pushed out and its segment is
     measured again from the point before it, so the strand slides over the
     surface instead of piling up. The skin is sampled once onto a 220^3
     grid, cached next to the output and keyed by the contents of figure.py
     and sdf.py.

`inspect_glb.py` lists a model's objects, materials and images and renders
overviews, for picking a haircut.

Run the Python steps with `python -I`, and the Blender steps with
`blender --background --factory-startup --python <script> -- <args>`.
