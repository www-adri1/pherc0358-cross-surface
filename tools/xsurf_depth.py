#!/usr/bin/env python3
"""Score surface B at every ink-sdk centre on points matched by xsurf.py.

  python xsurf_depth.py --pairs pairs_AB.npy --a-map A_ens.npy \
      --b-cells battery_B/cells [--b-cells battery_B_extra/cells] --centres=-7,-6,-4,-2,0,2,4,6,7 \
      [--face reverse] [--sub-roi y0,y1,x0,x1]
For each centre: mean z-score over the profiles found in the cells folders, then correlation with A
(on all matched points, and on the optional sub-ROI of A), plus mean B signal inside vs outside the sub-ROI.
"""
import argparse, glob, os
import numpy as np, cv2

ap = argparse.ArgumentParser()
ap.add_argument("--pairs", required=True); ap.add_argument("--a-map", required=True)
ap.add_argument("--b-cells", action="append", required=True)
ap.add_argument("--centres", default="-4,-2,0,2,4"); ap.add_argument("--face", default="reverse")
ap.add_argument("--sub-roi", default=None); ap.add_argument("--blur", type=float, default=4.0)
a = ap.parse_args()
fn = "probability_reverse.npy" if a.face == "reverse" else "probability.npy"
ay, ax, by, bx = np.load(a.pairs).T
A = cv2.GaussianBlur(np.load(a.a_map).astype(np.float32), (0, 0), a.blur)[ay, ax]
sub = np.ones(len(ay), bool)
if a.sub_roi:
    y0, y1, x0, x1 = map(int, a.sub_roi.split(",")); sub = (ay >= y0) & (ay < y1) & (ax >= x0) & (ax < x1)
Y0, Y1, X0, X1 = by.min() - 20, by.max() + 21, bx.min() - 20, bx.max() + 21
for d in map(int, a.centres.split(",")):
    files = [f for c in a.b_cells for f in glob.glob(os.path.join(c, "*", f"c{d:+d}_s1", fn))]
    if not files: print(d, "no cells"); continue
    acc = 0
    for f in files:
        m = np.load(f, mmap_mode="r"); s = np.asarray(m[::32, ::32], np.float32); v = s[s > 0]
        crop = (np.asarray(m[Y0:Y1, X0:X1], np.float32) - v.mean()) / (v.std() + 1e-6)
        acc = acc + cv2.GaussianBlur(crop, (0, 0), a.blur)[by - Y0, bx - X0]
    acc /= len(files)
    line = f"centre {d:+d}  ({len(files)} maps)  corr all {np.corrcoef(A, acc)[0, 1]:.2f}"
    if a.sub_roi and sub.any() and (~sub).any():
        line += f"  corr sub-roi {np.corrcoef(A[sub], acc[sub])[0, 1]:.2f}  B in {acc[sub].mean():.2f} / out {acc[~sub].mean():.2f}"
    print(line)
