#!/usr/bin/env python3
"""Paper IV 2D MHD PDE verification & parametric extension suite:
  1. Hunt (1965) Case II analytical benchmark + Celik/Roache GCI up to Ha = 31,766.1
     (including Paper IV's Mogahed Eq. 9 point Ha = 31,766.1, Schulz Eq. 8 point Ha = 25,323.6,
     companion Suite Phase 3 ARC point Ha = 24,436.3, and SiC FCI c_w = 0.00452).
  2. Cracked SiC FCI wall-conductance defect sweep for both Paper IV's SiC FCI baseline
     (c_w,base = 0.00452) and an idealized near-insulating reference (c_w,base = 1e-4),
     plus grid-sensitivity verification on n = 241 / 321 / 401.
  3. Local Cartesian toroidal field-gradient sweep B0(z) = B0 (1 + alpha z) with
     weak-field channeling analysis (center-field, RMS-field, and 1D local-column theory).

Scope: 2D steady, laminar, fully developed, inductionless MHD duct flow.
"""
from __future__ import annotations

import csv
import math
import os
import sys
import time
from multiprocessing import Pool
from pathlib import Path

import numpy as np

REPO_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO_ROOT))

from src.grid_utils import defect_z_grid  # noqa: E402
from src.mhd_2d_pde_solver import (  # noqa: E402
    beta_for_wall_spacing,
    clustered_coordinates,
    current_densities,
    solve_duct,
)
from src.utils import calc_hunt_pressure_gradient_factor  # noqa: E402

DATA_DIR = REPO_ROOT / "data"
FIG_DIR = REPO_ROOT / "figures"
NPROC = 4
PTS_H, PTS_S, NREF = 8.0, 24.0, 321


def hunt_K(Ha: float, cw: float) -> float:
    """Hunt (1965) Case II exact Fourier series; cw = inf handled analytically."""
    if np.isinf(cw):
        n = max(4000, int(math.ceil(40.0 * math.sqrt(Ha))))
        k = np.arange(n, dtype=float)
        al = (2.0 * k + 1.0) * (math.pi / 2.0)
        Nk = np.hypot(Ha, 2.0 * al)
        r1 = 0.5 * (Nk + Ha)
        r2 = (al * al) / r1
        t1, t2 = np.tanh(r1), np.tanh(r2)
        bracket = 1.0 - (r2 * (t1 / r1) + r1 * (t2 / r2)) / (r1 + r2)
        q = float(np.sum((2.0 / al ** 4) * bracket))
        return 1.0 / (Ha ** 2 * q)
    return calc_hunt_pressure_gradient_factor(Ha, c_w=cw)


def hunt_jet_exact(Ha: float, cw: float) -> float:
    """Exact Hunt (1965) Case II mid-plane (y=0) peak u/u_bulk on a side-layer-clustered grid.

    Uses the exact c_w -> inf analytic limit and clusters 1,500 points inside the
    Shercliff side layer (thickness Ha^-1/2) to eliminate uniform-grid sampling error.
    """
    n_terms = max(4000, int(math.ceil(40.0 * math.sqrt(Ha))))
    k = np.arange(n_terms, dtype=float)
    ak = (2.0 * k + 1.0) * (math.pi / 2.0)
    ck = 2.0 * ((-1.0) ** k) / ak
    Nk = np.hypot(Ha, 2.0 * ak)
    r1 = 0.5 * (Nk + Ha)
    r2 = (ak * ak) / r1
    t1, t2 = np.tanh(r1), np.tanh(r2)
    if math.isinf(cw):
        w1 = r1 / (r1 + r2)
        w2 = r2 / (r1 + r2)
    else:
        D1 = t1 + cw * r1
        D2 = t2 + cw * r2
        w1 = D1 / (D1 + D2)
        w2 = D2 / (D1 + D2)
    Q_tilde = float(np.sum((2.0 / (ak ** 4)) * (1.0 - (w1 * (t2 / r2) + w2 * (t1 / r1)))))
    inv_c1 = 2.0 * np.exp(-r1) / (1.0 + np.exp(-2.0 * r1))
    inv_c2 = 2.0 * np.exp(-r2) / (1.0 + np.exp(-2.0 * r2))
    uk0 = (ck / (ak * ak)) * (1.0 - w1 * inv_c2 - w2 * inv_c1)

    dS = 1.0 / math.sqrt(Ha)
    z_side = 1.0 - np.geomspace(1e-6 * dS, min(0.5, 15.0 * dS), 1500)
    z_core = np.linspace(0.0, 1.0, 1001)
    z_grid = np.unique(np.concatenate([z_core, z_side]))
    u_vals = np.zeros_like(z_grid)
    chunk = 400
    for i0 in range(0, len(z_grid), chunk):
        zc = z_grid[i0 : i0 + chunk]
        u_vals[i0 : i0 + chunk] = np.cos(np.outer(zc, ak)) @ uk0
    return float(np.max(u_vals) / Q_tilde)


def fixed_betas(Ha: float) -> tuple[float, float]:
    """Fixed stretching family anchored at n = 321 for valid three-grid GCI."""
    by = beta_for_wall_spacing(NREF, (1.0 / Ha) / PTS_H)
    bz = beta_for_wall_spacing(NREF, (1.0 / math.sqrt(Ha)) / PTS_S)
    return by, bz


def peak_interp(x: np.ndarray, f: np.ndarray, i: int) -> tuple[float, float]:
    """Parabolic sub-grid peak around index i."""
    if i <= 0 or i >= len(x) - 1:
        return float(f[i]), float(x[i])
    xs, fs = x[i - 1 : i + 2], f[i - 1 : i + 2]
    c = np.polyfit(xs, fs, 2)
    if c[0] >= 0:
        return float(f[i]), float(x[i])
    xp = -c[1] / (2.0 * c[0])
    if not (xs[0] <= xp <= xs[2]):
        return float(f[i]), float(x[i])
    return float(np.polyval(c, xp)), float(xp)


def jet_peaks(sol):
    """Side-layer jet peaks of u/u_bulk on mid-plane y = 0, left (z<0) and right (z>0)."""
    ub = sol.u_bulk_scaled
    iy = int(np.argmin(np.abs(sol.y)))
    line = ub[iy]
    z = sol.z
    left = np.where(z < 0)[0]
    right = np.where(z > 0)[0]
    il = left[int(np.argmax(line[left]))]
    ir = right[int(np.argmax(line[right]))]
    pl, zl = peak_interp(z, line, il)
    pr, zr = peak_interp(z, line, ir)
    return pl, pr, zl, zr, float(sol.y[iy])


def n_layer_nodes(x: np.ndarray, thickness: float) -> int:
    return int(np.sum(1.0 - np.abs(x) <= thickness + 1e-15))


def solve_case(args):
    Ha, cw, n = args
    by, bz = fixed_betas(Ha)
    t = time.time()
    s = solve_duct(Ha, n=n, c_w_top=cw, beta_y=by, beta_z=bz)
    dt = time.time() - t
    pl, pr, zl, zr, yline = jet_peaks(s)
    return dict(
        Ha=Ha, cw=cw, n=n, K=s.K, umax=max(pl, pr), jet_left=pl, jet_right=pr,
        beta_y=by, beta_z=bz, N_Ha=n_layer_nodes(s.y, 1.0 / Ha),
        N_side=n_layer_nodes(s.z, 1.0 / math.sqrt(Ha)), runtime=dt,
        h_wall_y=float(s.y[1] - s.y[0]),
    )


def gci_unequal(f_fine: float, f_med: float, f_coarse: float, r21: float, r32: float):
    """Roache/Celik (2008) GCI without masking negative arguments via abs().

    If ln|e32/e21| + q(p) <= 0 (so no positive asymptotic order exists),
    returns (nan, nan, 'non-asymptotic (<mode>)') rather than taking abs()
    to fabricate a spurious positive order.
    """
    e21 = f_med - f_fine
    e32 = f_coarse - f_med
    if e21 == 0.0 or e32 == 0.0:
        return float("nan"), float("nan"), "zero_difference"
    ratio = e32 / e21
    mode = "monotonic" if ratio > 0.0 else "oscillatory"
    s = 1.0 if ratio > 0.0 else -1.0

    ln_ratio = math.log(abs(ratio))
    # Signed fixed-point iteration for p > 0 without abs() masking
    p = max(0.5, ln_ratio / math.log(r21))
    converged = False
    for _ in range(300):
        num = r21 ** p - s
        den = r32 ** p - s
        if num <= 0.0 or den <= 0.0:
            return float("nan"), float("nan"), f"non-asymptotic ({mode})"
        q = math.log(num / den)
        arg = ln_ratio + q
        if arg <= 0.0:
            return float("nan"), float("nan"), f"non-asymptotic ({mode})"
        p_new = arg / math.log(r21)
        if abs(p_new - p) < 1e-12:
            p = p_new
            converged = True
            break
        p = p_new

    if not converged or not np.isfinite(p) or p <= 0.0:
        return float("nan"), float("nan"), f"non-asymptotic ({mode})"

    ea = abs((f_fine - f_med) / f_fine)
    gci = 1.25 * ea / (r21 ** p - 1.0)
    if mode == "oscillatory":
        status = "non-asymptotic (oscillatory)"
    elif p < 0.5:
        status = "non-asymptotic (low_order)"
    else:
        status = "monotonic"
    return p, gci, status


def defect_case(args):
    Ha, c_base, w, cc, n, keep_sol = args
    by = beta_for_wall_spacing(n, (1.0 / Ha) / PTS_H)
    y = clustered_coordinates(n, by)
    edges = [] if w == 0.0 else [-w, w]
    z = defect_z_grid(n, Ha, edges)
    if w == 0.0:
        cw = c_base
    else:
        cw = lambda zz, w=w, cc=cc, cb=c_base: np.where(np.abs(zz) <= w, cc, cb)
    t = time.time()
    s = solve_duct(Ha, n=n, c_w_top=cw, c_w_bottom=cw, y_coords=y, z_coords=z)
    dt = time.time() - t
    jy, jz = current_densities(s)
    bt = s.b[-1]
    b_center = float(np.interp(0.0, z, bt))
    if w > 0.0:
        leak = float(np.interp(w, z, bt) - np.interp(-w, z, bt))
        pts_crack = int(np.sum(np.abs(z) <= w))
    else:
        leak = 0.0
        pts_crack = 0
    half = float(b_center - bt[0])
    ub = s.u_bulk_scaled
    pl, pr, *_ = jet_peaks(s)
    return dict(
        Ha=Ha, c_base=c_base, w=w, cc=cc, n=n, K=s.K,
        leak_crack_top=leak, b_top_center=b_center, abs_b_top_center=abs(b_center),
        wall_half_current_top=half, max_abs_b_top=float(np.max(np.abs(bt))),
        max_abs_jy=float(np.max(np.abs(jy))), max_abs_jz=float(np.max(np.abs(jz))),
        jet=max(pl, pr), umax_global=float(ub.max()), pts_in_crack=pts_crack,
        N_Ha=n_layer_nodes(y, 1.0 / Ha), runtime=dt,
        sol=s if keep_sol else None,
    )


def grad_case(args):
    Ha, cw, alpha, n, keep_sol = args
    by, bz = fixed_betas(Ha)
    t = time.time()
    s = solve_duct(Ha, n=n, c_w_top=cw, alpha=alpha, beta_y=by, beta_z=bz)
    dt = time.time() - t
    pl, pr, zl, zr, _ = jet_peaks(s)
    ub = s.u_bulk_scaled
    wy = np.zeros_like(s.y)
    wy[1:-1] = 0.5 * (s.y[2:] - s.y[:-2])
    wy[0] = 0.5 * (s.y[1] - s.y[0])
    wy[-1] = 0.5 * (s.y[-1] - s.y[-2])
    wz = np.zeros_like(s.z)
    wz[1:-1] = 0.5 * (s.z[2:] - s.z[:-2])
    wz[0] = 0.5 * (s.z[1] - s.z[0])
    wz[-1] = 0.5 * (s.z[-1] - s.z[-2])
    W = np.outer(wy, wz)
    zc = float(np.sum(W * ub * s.z[None, :])) / float(np.sum(W * ub))
    return dict(
        Ha=Ha, cw=cw, alpha=alpha, n=n, K=s.K, jet_left=pl, jet_right=pr,
        z_jet_left=zl, z_jet_right=zr, centroid_z=zc, umax=float(ub.max()),
        runtime=dt, sol=s if keep_sol else None,
    )


def cw_label(cw: float) -> str:
    return "inf" if np.isinf(cw) else f"{cw:g}"


def fmt_opt(val: float, fmt: str) -> str:
    return "" if not np.isfinite(val) else format(val, fmt)


def main():
    T0 = time.time()
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    FIG_DIR.mkdir(parents=True, exist_ok=True)
    pool = Pool(NPROC)

    # ---------------- Experiment 1: Hunt (1965) benchmark + GCI ----------------
    Has = [20.0, 50.0, 100.0, 500.0, 1000.0, 5000.0, 24436.3, 25323.6, 31766.1]
    cws = [0.0, 0.00452, 0.01, 0.1, 1.0, np.inf]
    grids = [161, 241, 321]
    jobs1 = [(Ha, cw, n) for Ha in Has for cw in cws for n in grids]
    out1 = pool.map(solve_case, jobs1)
    table = {(o["Ha"], o["cw"], o["n"]): o for o in out1}

    rows1 = []
    for Ha in Has:
        for cw in cws:
            Kex = hunt_K(Ha, cw)
            jet_ex = hunt_jet_exact(Ha, cw)
            g = [table[(Ha, cw, n)] for n in grids]
            fc, fm, ff = [x["K"] for x in g]
            uc, um, uf = [x["umax"] for x in g]
            h = [2.0 / (n - 1) for n in grids]
            r21 = h[1] / h[2]
            r32 = h[0] / h[1]
            pK, gK, sK = gci_unequal(ff, fm, fc, r21, r32)
            pU, gU, sU = gci_unequal(uf, um, uc, r21, r32)
            for x in g:
                is_fine = x["n"] == 321
                rows1.append(dict(
                    Ha=Ha, c_w=cw_label(cw), n=x["n"], ny=x["n"], nz=x["n"],
                    beta_y=f"{x['beta_y']:.6f}", beta_z=f"{x['beta_z']:.6f}",
                    N_Ha=x["N_Ha"], N_side=x["N_side"], h_wall_y=f"{x['h_wall_y']:.6e}",
                    K_num=f"{x['K']:.10e}", K_hunt=f"{Kex:.10e}",
                    rel_err_K=f"{(x['K'] - Kex) / Kex:+.6e}",
                    umax_over_ubulk=f"{x['umax']:.8f}",
                    jet_left=f"{x['jet_left']:.8f}", jet_right=f"{x['jet_right']:.8f}",
                    jet_hunt=f"{jet_ex:.8f}",
                    rel_err_jet=f"{(x['umax'] - jet_ex) / jet_ex:+.6e}",
                    runtime_s=f"{x['runtime']:.2f}",
                    gci_grids="161/241/321",
                    p_obs_K=fmt_opt(pK, ".4f") if is_fine else "",
                    gci_fine_K=fmt_opt(gK, ".6e") if is_fine else "",
                    gci_status_K=sK if is_fine else "",
                    p_obs_jet=fmt_opt(pU, ".4f") if is_fine else "",
                    gci_fine_jet=fmt_opt(gU, ".6e") if is_fine else "",
                    gci_status_jet=sU if is_fine else "",
                ))
    with open(DATA_DIR / "hunt_benchmark_gci.csv", "w", newline="") as f:
        wtr = csv.DictWriter(f, fieldnames=list(rows1[0].keys()))
        wtr.writeheader()
        wtr.writerows(rows1)
    t1 = time.time()
    print(f"[exp1] done {t1 - T0:.1f}s ({len(rows1)} rows)", flush=True)

    # ---------------- Experiment 2: Cracked SiC FCI defect sweep ----------------
    c_bases = [0.00452, 1e-4]
    Hd = [500.0, 2000.0]
    ws = [0.02, 0.05, 0.10, 0.20, 0.40]
    ccs = [0.01, 0.05, 0.10, 0.50]
    nd = 321
    keep_keys = {
        (2000.0, 0.00452, 0.0, 0.0, nd),
        (2000.0, 0.00452, 0.10, 0.50, nd),
    }
    jobs2 = []
    for cb in c_bases:
        for Ha in Hd:
            jobs2.append((Ha, cb, 0.0, 0.0, nd, (Ha, cb, 0.0, 0.0, nd) in keep_keys))
            for w in ws:
                for cc in ccs:
                    jobs2.append((Ha, cb, w, cc, nd, (Ha, cb, w, cc, nd) in keep_keys))
        for Ha in Hd:
            for (w, cc) in [(0.0, 0.0), (0.02, 0.50), (0.10, 0.10)]:
                for n in [241, 401]:
                    jobs2.append((Ha, cb, w, cc, n, False))
    out2 = pool.map(defect_case, jobs2)
    d = {(o["Ha"], o["c_base"], o["w"], o["cc"], o["n"]): o for o in out2}

    rows2 = []
    for cb in c_bases:
        for Ha in Hd:
            Kint = d[(Ha, cb, 0.0, 0.0, nd)]["K"]
            for w in [0.0] + ws:
                for cc in ([0.0] if w == 0.0 else ccs):
                    o = d[(Ha, cb, w, cc, nd)]
                    Kfull = hunt_K(Ha, cc) if w > 0.0 else float("nan")
                    rows2.append(dict(
                        Ha=Ha, c_w_base=cb, w_crack_over_a=w, c_crack=cc, ny=nd, nz=nd,
                        grid="defect-clustered z (walls + crack edges)",
                        pts_in_crack=o["pts_in_crack"], N_Ha=o["N_Ha"],
                        K_intact=f"{Kint:.8e}", K_defect=f"{o['K']:.8e}",
                        K_ratio=f"{o['K'] / Kint:.6f}",
                        K_uniform_c_crack_hunt=f"{Kfull:.8e}" if w > 0.0 else "",
                        crack_net_current_top_symmetry_zero=f"{o['leak_crack_top']:+.6e}",
                        b_top_center=f"{o['b_top_center']:+.6e}",
                        abs_b_top_center=f"{o['abs_b_top_center']:.6e}",
                        wall_half_current_top=f"{o['wall_half_current_top']:+.6e}",
                        max_abs_b_top_wall=f"{o['max_abs_b_top']:.6e}",
                        max_abs_jy_singular=f"{o['max_abs_jy']:.6e}",
                        max_abs_jz=f"{o['max_abs_jz']:.6e}",
                        jet_umax_over_ubulk=f"{o['jet']:.6f}",
                        runtime_s=f"{o['runtime']:.2f}",
                    ))
    with open(DATA_DIR / "fci_defect_sweep.csv", "w", newline="") as f:
        wtr = csv.DictWriter(f, fieldnames=list(rows2[0].keys()))
        wtr.writeheader()
        wtr.writerows(rows2)

    rows2s = []
    for cb in c_bases:
        for Ha in Hd:
            for (w, cc) in [(0.0, 0.0), (0.02, 0.50), (0.10, 0.10)]:
                for n in [241, 321, 401]:
                    o = d[(Ha, cb, w, cc, n)]
                    Ki = d[(Ha, cb, 0.0, 0.0, n)]["K"]
                    rows2s.append(dict(
                        Ha=Ha, c_w_base=cb, w_crack_over_a=w, c_crack=cc, n=n,
                        K=f"{o['K']:.8e}", K_ratio_same_grid=f"{o['K'] / Ki:.6f}",
                        abs_b_top_center=f"{o['abs_b_top_center']:.6e}",
                        max_abs_b_top_wall=f"{o['max_abs_b_top']:.6e}",
                        crack_net_current_top_symmetry_zero=f"{o['leak_crack_top']:+.6e}",
                        max_abs_jy_singular=f"{o['max_abs_jy']:.6e}",
                    ))
    with open(DATA_DIR / "fci_defect_grid_sensitivity.csv", "w", newline="") as f:
        wtr = csv.DictWriter(f, fieldnames=list(rows2s[0].keys()))
        wtr.writeheader()
        wtr.writerows(rows2s)
    t2 = time.time()
    print(f"[exp2] done {t2 - t1:.1f}s ({len(rows2)} sweep rows, {len(rows2s)} sens rows)", flush=True)

    # ---------------- Experiment 3: Toroidal field gradient ----------------
    alphas = [0.0, 0.05, 0.10, 0.15, 0.20, 0.25]
    Hg = [500.0, 2000.0]
    cwg = [0.0, 0.05]
    ng = 321
    jobs3 = [(Ha, cw, a, ng, Ha == 2000.0) for Ha in Hg for cw in cwg for a in alphas]
    jobs3 += [(500.0, cw, 0.25, 241, False) for cw in cwg]
    out3 = pool.map(grad_case, jobs3)
    g3 = {(o["Ha"], o["cw"], o["alpha"], o["n"]): o for o in out3}

    def theory_1d(alpha: float, cw: float) -> float:
        if alpha == 0.0:
            return 1.0
        if cw == 0.0:
            return (2.0 * alpha) / math.log((1.0 + alpha) / (1.0 - alpha))
        return 1.0 - alpha ** 2

    rows3 = []
    for Ha in Hg:
        for cw in cwg:
            K0 = g3[(Ha, cw, 0.0, ng)]["K"]
            for a in alphas:
                o = g3[(Ha, cw, a, ng)]
                k_over_k0 = o["K"] / K0
                k_rms_over_k0 = k_over_k0 / (1.0 + (a ** 2) / 3.0)
                rows3.append(dict(
                    Ha_ref=Ha, c_w=cw_label(cw), alpha=a, ny=ng, nz=ng,
                    K=f"{o['K']:.8e}", K_over_K0=f"{k_over_k0:.6f}",
                    K_rms_over_K0=f"{k_rms_over_k0:.6f}",
                    K_1d_channeling_theory=f"{theory_1d(a, cw):.6f}",
                    jet_left_zm=f"{o['jet_left']:.6f}", jet_right_zp=f"{o['jet_right']:.6f}",
                    jet_left_over_right=f"{o['jet_left'] / o['jet_right']:.6f}",
                    z_jet_left=f"{o['z_jet_left']:.5f}", z_jet_right=f"{o['z_jet_right']:.5f}",
                    flow_centroid_z=f"{o['centroid_z']:+.6e}",
                    umax_over_ubulk=f"{o['umax']:.6f}", runtime_s=f"{o['runtime']:.2f}",
                ))
    for cw in cwg:
        o = g3[(500.0, cw, 0.25, 241)]
        K0 = g3[(500.0, cw, 0.0, ng)]["K"]
        k_over_k0 = o["K"] / K0
        k_rms_over_k0 = k_over_k0 / (1.0 + (0.25 ** 2) / 3.0)
        rows3.append(dict(
            Ha_ref=500.0, c_w=cw_label(cw), alpha=0.25, ny=241, nz=241,
            K=f"{o['K']:.8e}", K_over_K0=f"{k_over_k0:.6f} (vs n=321 alpha=0)",
            K_rms_over_K0=f"{k_rms_over_k0:.6f}",
            K_1d_channeling_theory=f"{theory_1d(0.25, cw):.6f}",
            jet_left_zm=f"{o['jet_left']:.6f}", jet_right_zp=f"{o['jet_right']:.6f}",
            jet_left_over_right=f"{o['jet_left'] / o['jet_right']:.6f}",
            z_jet_left=f"{o['z_jet_left']:.5f}", z_jet_right=f"{o['z_jet_right']:.5f}",
            flow_centroid_z=f"{o['centroid_z']:+.6e}",
            umax_over_ubulk=f"{o['umax']:.6f}", runtime_s=f"{o['runtime']:.2f}",
        ))
    with open(DATA_DIR / "field_gradient_sweep.csv", "w", newline="") as f:
        wtr = csv.DictWriter(f, fieldnames=list(rows3[0].keys()))
        wtr.writeheader()
        wtr.writerows(rows3)
    t3 = time.time()
    print(f"[exp3] done {t3 - t2:.1f}s ({len(rows3)} rows)", flush=True)

    # ---------------- Publication Figures (300 DPI) ----------------
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    # Figure 1: Hunt benchmark + GCI convergence up to Ha = 31,766.1
    fig, axs = plt.subplots(1, 2, figsize=(12.6, 5.0))
    ax = axs[0]
    Hline = np.geomspace(20.0, 31766.1, 70)
    colors = plt.cm.viridis(np.linspace(0.0, 0.92, len(cws)))
    for cw, c in zip(cws, colors):
        ax.loglog(Hline, [hunt_K(h, cw) for h in Hline], "-", color=c, lw=1.4,
                  label=f"Hunt, $c_w$={cw_label(cw)}")
        Kn = [table[(Ha, cw, 321)]["K"] for Ha in Has]
        ax.loglog(Has, Kn, "o", mfc="none", color=c, ms=6.0, mew=1.2)
    ax.plot([], [], "o", mfc="none", color="k", ms=6.0, mew=1.2, label="2D PDE (321x321)")
    ax.axvline(31766.1, color="#b91c1c", ls=":", lw=1.1, alpha=0.85, label="Mogahed Ha=31,766.1")
    ax.set_xlabel("Hartmann number, Ha")
    ax.set_ylabel(r"$K = (-dp/dx)\,/\,(\sigma\,u_{\mathrm{bulk}}\,B_0^2)$")
    ax.set_title("Hunt (1965) Case II Analytical Series vs 2D PDE Solver")
    ax.legend(fontsize=7.2, loc="lower left", framealpha=0.94)
    ax.grid(True, which="both", alpha=0.3)

    ax = axs[1]
    conv_cws = [0.0, 0.00452, 0.01, 0.1, np.inf]
    conv_colors = plt.cm.viridis(np.linspace(0.0, 0.92, len(conv_cws)))
    for cw, c in zip(conv_cws, conv_colors):
        for Ha, ls in [(100.0, "-"), (5000.0, "--"), (31766.1, ":")]:
            Kex = hunt_K(Ha, cw)
            err = [abs(table[(Ha, cw, n)]["K"] - Kex) / Kex for n in grids]
            ax.loglog(grids, err, ls, marker="s", color=c, ms=4.0, lw=1.2,
                      label=f"$c_w$={cw_label(cw)}, Ha={Ha:g}")
    nn = np.array(grids, float)
    ax.loglog(nn, 4e-3 * (nn / nn[0]) ** -2.0, "k-", lw=1.2, label="slope $-2$")
    ax.set_xticks(grids)
    ax.get_xaxis().set_major_formatter(plt.ScalarFormatter())
    ax.set_xlabel(r"Grid nodes per direction $n$ (fixed stretching family)")
    ax.set_ylabel(r"$|K_{\mathrm{num}} - K_{\mathrm{Hunt}}|\,/\,K_{\mathrm{Hunt}}$")
    ax.set_title("Grid Convergence (161 / 241 / 321)")
    ax.legend(fontsize=6.2, ncol=2, loc="lower left", framealpha=0.94)
    ax.grid(True, which="both", alpha=0.3)
    fig.tight_layout(w_pad=2.4)
    fig.savefig(FIG_DIR / "fig1_hunt_benchmark_gci.png", dpi=300, bbox_inches="tight")
    plt.close(fig)

    # Figure 2: Cracked SiC FCI defect leakage (c_w,base = 0.00452 primary; |b_top(z=0)| in panel 6)
    fig = plt.figure(figsize=(15.8, 9.2))
    gs = fig.add_gridspec(2, 3, wspace=0.56, hspace=0.34)
    Ha_p, cb_p, w_p, cc_p = 2000.0, 0.00452, 0.10, 0.50
    for col, key, title in [
        (0, (Ha_p, cb_p, 0.0, 0.0, nd), f"Intact SiC FCI, $c_{{w,\\mathrm{{base}}}}={cb_p:g}$"),
        (1, (Ha_p, cb_p, w_p, cc_p, nd), f"Cracked SiC FCI, $w/a={w_p}$, $c_{{\\mathrm{{crack}}}}={cc_p}$"),
    ]:
        s = d[key]["sol"]
        ax = fig.add_subplot(gs[0, col])
        ub = s.u_bulk_scaled
        cf = ax.contourf(s.z, s.y, ub, levels=30, cmap="magma")
        ax.contour(s.z, s.y, s.b, levels=18, colors="cyan", linewidths=0.55)
        cbar = fig.colorbar(cf, ax=ax, pad=0.03, fraction=0.046)
        cbar.set_label(r"$u / u_{\mathrm{bulk}}$", fontsize=8.5)
        if key[2] > 0.0:
            for yy in (-1.0, 1.0):
                ax.plot([-w_p, w_p], [yy, yy], color="lime", lw=3.8, solid_capstyle="butt")
        ax.set_xlabel(r"$z / a$ (perp. to $\mathbf{B}_0$)")
        ax.set_ylabel(r"$y / a$ (parallel to $\mathbf{B}_0$)")
        ax.set_title(f"{title}\nHa={Ha_p:g}, $K$={s.K:.4e}", fontsize=9.4)

    ax = fig.add_subplot(gs[0, 2])
    for key, lab, c in [
        ((Ha_p, cb_p, 0.0, 0.0, nd), r"intact ($c_w=0.00452$)", "k"),
        ((Ha_p, cb_p, w_p, cc_p, nd), r"cracked ($w/a=0.10,\ c_{\mathrm{crack}}=0.50$)", "#dc2626"),
    ]:
        s = d[key]["sol"]
        ax.plot(s.z, s.b[-1], color=c, lw=1.4, label=lab)
    ax.axvspan(-w_p, w_p, color="lime", alpha=0.22, label="crack zone")
    ax.set_xlabel(r"$z / a$")
    ax.set_ylabel(r"$b_{\mathrm{top}}$ (top Hartmann wall)")
    ax.set_title(r"Wall Induced Field ($db/dz = j_y$ into wall)", fontsize=9.4)
    # Upper center keeps the legend off the b_top(z) curves (z ~ 0.2-0.45).
    ax.legend(fontsize=7.0, loc="upper center", bbox_to_anchor=(0.5, 0.99), framealpha=0.94)
    ax.grid(alpha=0.3)

    plasma_cols = plt.cm.plasma(np.linspace(0.05, 0.85, len(ccs)))
    for col, Ha in enumerate(Hd):
        ax = fig.add_subplot(gs[1, col])
        Kint_fci = d[(Ha, 0.00452, 0.0, 0.0, nd)]["K"]
        Kint_ref = d[(Ha, 1e-4, 0.0, 0.0, nd)]["K"]
        for cc, c in zip(ccs, plasma_cols):
            ax.plot(ws, [d[(Ha, 0.00452, w, cc, nd)]["K"] / Kint_fci for w in ws],
                    "o-", color=c, lw=1.4, ms=4.5,
                    label=f"$c_w$=0.00452, $c_{{\\mathrm{{crack}}}}$={cc}")
        ax.plot(ws, [d[(Ha, 1e-4, w, 0.50, nd)]["K"] / Kint_ref for w in ws],
                "s--", color="#334155", lw=1.2, ms=4.0,
                label=r"$c_w=10^{-4}$ ref., $c_{\mathrm{crack}}=0.5$")
        ax.set_xlabel(r"Crack half-width $w / a$")
        ax.set_ylabel(r"$K_{\mathrm{defect}}\,/\,K_{\mathrm{intact}}$")
        ax.set_title(f"Pressure-Drop Penalty, Ha={Ha:g}", fontsize=9.8)
        ax.legend(fontsize=6.9, loc="upper left", framealpha=0.94)
        ax.grid(alpha=0.3)

    # Bottom-right panel: grid-stable wall-field leakage metric |b_top(z=0)|
    ax = fig.add_subplot(gs[1, 2])
    for Ha, ls in zip(Hd, ["-", "--"]):
        for cc, c in zip(ccs, plasma_cols):
            ax.plot(ws, [d[(Ha, 0.00452, w, cc, nd)]["abs_b_top_center"] for w in ws],
                    ls, marker="o", color=c, lw=1.3, ms=4.0,
                    label=f"Ha={Ha:g}, $c_{{\\mathrm{{crack}}}}$={cc}")
    ax.set_xlabel(r"Crack half-width $w / a$")
    ax.set_ylabel(r"$|b_{\mathrm{top}}(z=0)|$ (dimensionless)")
    ax.set_title(r"Centerline Wall Induced Field ($c_{w,\mathrm{base}}=0.00452$)", fontsize=9.4)
    ax.set_ylim(0.00035, 0.00295)
    ax.legend(fontsize=6.3, ncol=2, loc="upper right", framealpha=0.94)
    ax.grid(alpha=0.3)
    fig.savefig(FIG_DIR / "fig2_fci_defect_leakage.png", dpi=300, bbox_inches="tight")
    plt.close(fig)

    # Figure 3: Toroidal field gradient weak-field channeling
    fig, axs = plt.subplots(1, 3, figsize=(15.2, 4.9))
    Ha_p = 2000.0
    for col, cw in enumerate(cwg):
        ax = axs[col]
        for a, c in zip(alphas, plt.cm.coolwarm(np.linspace(0.0, 1.0, len(alphas)))):
            s = g3[(Ha_p, cw, a, ng)]["sol"]
            iy = int(np.argmin(np.abs(s.y)))
            ax.plot(s.z, s.u_bulk_scaled[iy], color=c, lw=1.3, label=f"$\\alpha$={a:.2f}")
        ax.set_xlabel(r"$z / a$")
        ax.set_ylabel(r"$u / u_{\mathrm{bulk}}$ at $y = 0$")
        ax.set_title(f"Mid-Plane Profile: Ha$_0$={Ha_p:g}, $c_w$={cw_label(cw)}", fontsize=10.0)
        ax.legend(fontsize=7.2, loc="upper right", framealpha=0.94)
        ax.grid(alpha=0.3)

    ax = axs[2]
    for Ha, ls in zip(Hg, ["-", "--"]):
        for cw, c in zip(cwg, ["tab:blue", "tab:red"]):
            K0 = g3[(Ha, cw, 0.0, ng)]["K"]
            ax.plot(alphas, [g3[(Ha, cw, a, ng)]["jet_left"] / g3[(Ha, cw, a, ng)]["jet_right"] for a in alphas],
                    ls, marker="o", color=c, lw=1.4, ms=4.5,
                    label=f"jet L/R, Ha={Ha:g}, $c_w$={cw_label(cw)}")
            ax.plot(alphas, [g3[(Ha, cw, a, ng)]["K"] / K0 for a in alphas],
                    ls, marker="x", color=c, alpha=0.65, lw=1.2, ms=5.0,
                    label=f"$K/K_0$, Ha={Ha:g}, $c_w$={cw_label(cw)}")
    ax.set_xlabel(r"$\alpha$ in $B_0(z) = B_0(1 + \alpha z)$")
    ax.set_ylabel("Ratio")
    ax.set_title("Weak-Field Channeling & Jet Asymmetry", fontsize=10.0)
    ax.legend(fontsize=6.5, loc="upper left", framealpha=0.94)
    ax.grid(alpha=0.3)
    fig.tight_layout(w_pad=2.2)
    fig.savefig(FIG_DIR / "fig3_field_gradient_asymmetry.png", dpi=300, bbox_inches="tight")
    plt.close(fig)

    pool.close()
    pool.join()
    print(f"[all] total {time.time() - T0:.1f}s", flush=True)


if __name__ == "__main__":
    main()
