# PHerc. 0358 — cross-surface ink checks and a one-GPU run dashboard

Two small tools from a month of work on PHerc. 0358 (volume 20250821151737, 9.362 µm) on a single
RTX 4060 Ti 16 GB, following the winners' spiral lane (villa `fit_spiral.py` + Erwin's snap + Lasagna
flatten + `vc_render_tifxyz`) and ink-sdk batteries.

Companion of the earlier release: [pherc0358-spiral-windings](https://github.com/www-adri1/pherc0358-spiral-windings)
(48 snapped and flattened windings, 460 cm²).

## 1. `tools/xsurf.py` — is this ink in the volume, or in my mesh?

When a model lights up a region, the first question is whether the signal follows the **voxels** or the
**segmentation**. `xsurf.py` answers it with a second, independent segmentation of the same sheet
(another band of the spiral fit, another team's sheet, a hand-fixed patch):

1. every sampled pixel of surface A is mapped to 3D through its tifxyz;
2. it is matched to the nearest point of surface B (brute force, chunked, no GPU, numpy + OpenCV only);
3. the two ink maps are compared at matched points, **and again with A's map shifted by ±60…300 px
   while the 3D matching is kept fixed**.

A real feature gives a correlation peak at shift 0 that collapses with the shift; a global
"both maps are bright here" effect does not. It also reports the median 3D distance, which tells you
whether B is really the same sheet (≈ 5–15 vx) or a neighbouring wrap (≥ 25 vx).

```bash
python tools/xsurf.py --a-flat bandA/flat/w059 --a-map A_ens.npy \
                      --b-flat bandB/flat/w060 --b-map B_ens.npy \
                      --roi 200,1700,4200,7400 --max-dist 25 --out figures/demo
```

Demo on PHerc. 0358 (figures/demo_z5200w059_vs_z5000w060.*): winding w059 of the z5200–6200 band against
w060 of an independently fitted z5000–6000 band — the spiral numbering is offset by one wrap between bands,
which `xsurf` makes obvious (w059↔w059: 24 vx median distance, no shift-0 peak; w059↔w060: 11 vx, peak):

| shift (px) | −300 | −150 | −60 | **0** | +60 | +150 | +300 |
|---|---|---|---|---|---|---|---|
| correlation | −0.02 | 0.11 | 0.22 | **0.35** | 0.25 | 0.20 | 0.10 |

Lessons we learned using it (all on 0358):
- Two segmentations of the same sheet can sit **several layers apart, and tilted**: the best-matching
  ink-sdk centre on B differed by 4–10 layers from A depending on the region. Always compare B over its whole
  depth range (`tools/xsurf_depth.py`), not only at the same centre.
- Winding indices are **not** stable between bands of the spiral fit: check the 3D distance before pairing.
- A strong correlation proves the signal is in the volume, **not that it is ink** (a dense inclusion or a crack
  is in the volume too). Combine with the crack test and an ink-free control region.

`tools/xsurf_depth.py` scores B at each ink-sdk centre (−7…+7) on the matched points.
`tools/ensemble.py` builds the z-score ensemble map (5 models × centres) used as input.

## 2. `dashboard/` — run a 5-hour pipeline on a gaming PC without babysitting it

A stdlib-only Python web page (`tableau.py`, `localhost:8765`) plus the bash runners (`relance*.sh`) for WSL:
one button per job (new band of the spiral fit + ink battery, extra depths, model ensembles), **pause/resume**
(SIGSTOP/SIGCONT, to free the GPU for something else), progress bars per stage with ETA, live process list,
one analysis button per finished battery, and automatic disk clean-up between batteries (`_windows`,
`preview.tif`, `probability_mean.npy` — a full band otherwise needs ~15 GB).

Practical numbers on an RTX 4060 Ti 16 GB: data + spiral fit ≈ 1 h, 12 windings flattened + rendered (31 layers)
≈ 1 h, 3 target windings ≈ 15 min, ink-sdk battery 5 fast models × 5 centres ≈ 40 min per winding.
v8in (> 1 h per cell) and studio (≈ 18 min per cell) are too slow for this card.

## Licence
MIT for code. Derived data follows the Vesuvius Challenge data terms.
