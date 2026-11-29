#!/usr/bin/env python3
"""z-score ensemble of ink-sdk battery cells.
  python ensemble.py --cells battery/w059/cells --flat flat/w059 --centres=-4,-2,0 --face reverse --out w059_rev_ens.npy
Each map is z-scored on the valid surface (tifxyz x > 0 and p > 0), then all profiles x centres are averaged.
"""
import argparse, glob, os
import numpy as np, cv2
ap = argparse.ArgumentParser()
ap.add_argument("--cells", required=True); ap.add_argument("--flat", required=True)
ap.add_argument("--centres", default="-4,-2,0"); ap.add_argument("--face", default="reverse")
ap.add_argument("--profiles", default=None, help="comma list of cell folder names (default: all)")
ap.add_argument("--out", required=True)
a = ap.parse_args()
fn = "probability_reverse.npy" if a.face == "reverse" else "probability.npy"
profs = a.profiles.split(",") if a.profiles else sorted(os.listdir(a.cells))
acc = None; n = 0; valid = None
for p in profs:
    for d in map(int, a.centres.split(",")):
        f = os.path.join(a.cells, p, f"c{d:+d}_s1", fn)
        if not os.path.exists(f): continue
        m = np.array(np.load(f, mmap_mode="r"), np.float32)
        if acc is None:
            x = cv2.imread(os.path.join(a.flat, "x.tif"), cv2.IMREAD_UNCHANGED)
            valid = (cv2.resize((x > 0).astype(np.uint8), (m.shape[1], m.shape[0]), interpolation=cv2.INTER_NEAREST) > 0) & (m > 0)
            acc = np.zeros_like(m)
        v = m[valid]; acc += (m - v.mean()) / (v.std() + 1e-6); n += 1
acc /= max(n, 1); acc[~valid] = 0
np.save(a.out, acc.astype(np.float16)); print(a.out, acc.shape, n, "maps")
