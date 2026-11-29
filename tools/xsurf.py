#!/usr/bin/env python3
"""xsurf: cross-check an ink map between two INDEPENDENT segmentations of the same sheet.

Every pixel of surface A is mapped to 3D through its tifxyz, matched to the nearest point of
surface B (brute force, chunked), and the two ink maps are compared at matched points.
A shift control (surface A's map shifted by +-dx pixels, 3D matching kept fixed) shows whether
the agreement is local (real, same voxels) or only global (both maps bright in the same area).

  python xsurf.py --a-flat A/  --a-map A_ink.npy  --b-flat B/  --b-map B_ink.npy \
                  --roi 300,1300,800,3800 --step 14 --max-dist 20 --out pairs_AB

  *_flat: tifxyz folder (x.tif, y.tif, z.tif, meta.json with scale)
  *_map : 2D float map at render resolution (e.g. an ensemble z-score, probability.npy)
Outputs: correlation per shift, <out>.npy (ay, ax, by, bx), <out>.png (A vs B resampled on A's grid).
Needs numpy and opencv-python. No GPU. ~1-2 min on a laptop for 10k points.
"""
import argparse, json, os
import numpy as np, cv2

def xyz(folder, shape):
    ch = [cv2.imread(os.path.join(folder, c + ".tif"), cv2.IMREAD_UNCHANGED) for c in "xyz"]
    return np.stack([cv2.resize(c, (shape[1], shape[0]), interpolation=cv2.INTER_LINEAR) for c in ch], -1)

def load(p, blur):
    a = np.load(p).astype(np.float32)
    return cv2.GaussianBlur(a, (0, 0), blur) if blur > 0 else a

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--a-flat", required=True); ap.add_argument("--a-map", required=True)
    ap.add_argument("--b-flat", required=True); ap.add_argument("--b-map", required=True)
    ap.add_argument("--roi", default=None, help="y0,y1,x0,x1 on surface A (render pixels)")
    ap.add_argument("--step", type=int, default=14); ap.add_argument("--b-step", type=int, default=10)
    ap.add_argument("--max-dist", type=float, default=20.0, help="voxels")
    ap.add_argument("--blur", type=float, default=4.0)
    ap.add_argument("--shifts", default="-300,-150,-60,0,60,150,300")
    ap.add_argument("--out", default="pairs")
    a = ap.parse_args()
    A, B = load(a.a_map, a.blur), load(a.b_map, a.blur)
    PA, PB = xyz(a.a_flat, A.shape), xyz(a.b_flat, B.shape)
    y0, y1, x0, x1 = map(int, a.roi.split(",")) if a.roi else (0, A.shape[0], 0, A.shape[1])
    ys, xs = np.mgrid[y0:y1:a.step, x0:x1:a.step]; ys, xs = ys.ravel(), xs.ravel()
    Q = PA[ys, xs]; ok = Q[:, 0] > 0; ys, xs, Q = ys[ok], xs[ok], Q[ok]
    s = a.b_step; Pb = PB[::s, ::s]; okb = Pb[..., 0] > 0; ib = np.argwhere(okb); Pbf = Pb[okb]
    lo, hi = Q.min(0) - a.max_dist - 5, Q.max(0) + a.max_dist + 5
    m = np.all((Pbf >= lo) & (Pbf <= hi), -1); P, I = Pbf[m], ib[m]
    if len(P) == 0: print("no overlap"); return
    dd, jj = [], []
    for k in range(0, len(Q), 200):
        d = ((Q[k:k + 200, None] - P[None]) ** 2).sum(-1); j = d.argmin(1)
        dd.append(np.sqrt(d[np.arange(len(j)), j])); jj.append(j)
    d, j = np.concatenate(dd), np.concatenate(jj); near = d < a.max_dist
    print(f"query points {len(Q)}, matched < {a.max_dist} vx: {near.sum()}, median distance {np.median(d[near]) if near.any() else float('nan'):.1f} vx")
    if near.sum() < 50: return
    by, bx = I[j[near], 0] * s, I[j[near], 1] * s; ay, ax = ys[near], xs[near]
    np.save(a.out + ".npy", np.stack([ay, ax, by, bx], 1))
    vb = B[by, bx]; res = {}
    for dx in map(int, a.shifts.split(",")):
        va = A[ay, np.clip(ax + dx, 0, A.shape[1] - 1)]; res[dx] = float(np.corrcoef(va, vb)[0, 1])
    print("correlation by shift (px):", "  ".join(f"{k:+d}:{v:.2f}" for k, v in res.items()))
    json.dump({"matched": int(near.sum()), "median_dist_vx": float(np.median(d[near])), "corr_by_shift": res},
              open(a.out + ".json", "w"), indent=1)
    st = a.step; H, W = (y1 - y0) // st + 1, (x1 - x0) // st + 1
    GA = np.full((H, W), np.nan, np.float32); GB = GA.copy()
    GA[(ay - y0) // st, (ax - x0) // st] = A[ay, ax]; GB[(ay - y0) // st, (ax - x0) // st] = vb
    def im(g):
        msk = np.isnan(g); g = cv2.resize(np.nan_to_num(g), (W * 7, H * 7), interpolation=cv2.INTER_CUBIC)
        mm = cv2.resize(msk.astype(np.uint8), (W * 7, H * 7), interpolation=cv2.INTER_NEAREST)
        o = cv2.cvtColor(np.clip(g / 2.5 * 255, 0, 255).astype(np.uint8), cv2.COLOR_GRAY2BGR); o[mm > 0] = (40, 30, 30); return o
    ia, ibm = im(GA), im(GB)
    cv2.putText(ia, "surface A", (15, 40), 0, 1.1, (80, 170, 255), 2); cv2.putText(ibm, "surface B (resampled on A)", (15, 40), 0, 1.1, (80, 170, 255), 2)
    cv2.imwrite(a.out + ".png", np.vstack([ia, np.zeros((12, ia.shape[1], 3), np.uint8), ibm]))

if __name__ == "__main__":
    main()
