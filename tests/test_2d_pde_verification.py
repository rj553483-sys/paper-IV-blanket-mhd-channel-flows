"""Automated verification tests for Paper IV 2D MHD PDE solver and CSV datasets."""
import csv
import math
from pathlib import Path

import numpy as np
import pytest

from src.mhd_2d_pde_solver import solve_duct
from src.utils import calc_hunt_pressure_gradient_factor

REPO_ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = REPO_ROOT / "data"
FIG_DIR = REPO_ROOT / "figures"


@pytest.mark.parametrize("Ha,cw,tol", [
    (20.0, 0.0, 5e-4),
    (20.0, 0.1, 5e-3),
    (100.0, 0.0, 5e-4),
    (100.0, 0.01, 5e-3),
])
def test_2d_pde_matches_hunt_series(Ha, cw, tol):
    sol = solve_duct(Ha, n=81, c_w_top=cw)
    k_exact = calc_hunt_pressure_gradient_factor(Ha, c_w=cw)
    rel_err = abs(sol.K - k_exact) / k_exact
    assert rel_err < tol, f"Ha={Ha}, cw={cw}: rel_err={rel_err:.3e}"


def test_2d_pde_field_gradient_symmetry():
    sol = solve_duct(50.0, n=61, c_w_top=0.05, alpha=0.0)
    ub = sol.u_bulk_scaled
    assert np.max(np.abs(ub - ub[:, ::-1])) < 1e-10


def test_hunt_benchmark_gci_csv_operating_points_and_gci():
    p = DATA_DIR / "hunt_benchmark_gci.csv"
    assert p.exists()
    with open(p) as f:
        rows = list(csv.DictReader(f))
    assert len(rows) == 162  # 9 Ha x 6 c_w x 3 grids

    fine = {(float(r["Ha"]), r["c_w"]): r for r in rows if int(r["n"]) == 321}
    # Paper IV primary Mogahed (31766.1) and Schulz (25323.6) operating points
    for ha in (24436.3, 25323.6, 31766.1):
        for cw in ("0", "0.00452", "0.01", "0.1", "1", "inf"):
            r = fine[(ha, cw)]
            err = abs(float(r["rel_err_K"]))
            assert err < (5e-5 if cw == "0" else 2.5e-3)
            assert r["gci_status_K"] == "monotonic"

    # Non-asymptotic negative-arg cases must be flagged, never masked as monotonic
    assert "non-asymptotic" in fine[(500.0, "inf")]["gci_status_jet"]
    assert fine[(500.0, "inf")]["p_obs_jet"] == ""
    assert "non-asymptotic" in fine[(1000.0, "0.01")]["gci_status_K"]
    assert "non-asymptotic" in fine[(1000.0, "0.01")]["gci_status_jet"]


def test_fci_defect_csv_and_grid_stability():
    with open(DATA_DIR / "fci_defect_sweep.csv") as f:
        rows = list(csv.DictReader(f))
    assert len(rows) == 84  # 2 c_w_base x 2 Ha x (1 intact + 20 defects)

    # Check Paper IV SiC FCI baseline (c_w_base = 0.00452) monotonicity in w/a
    for ha in ("500.0", "2000.0"):
        for cc in ("0.01", "0.05", "0.1", "0.5"):
            sub = [r for r in rows if r["c_w_base"] == "0.00452" and r["Ha"] == ha and r["c_crack"] == cc]
            sub.sort(key=lambda r: float(r["w_crack_over_a"]))
            k_ratios = [float(r["K_ratio"]) for r in sub]
            assert all(k_ratios[i] < k_ratios[i + 1] for i in range(len(k_ratios) - 1))

    # Grid sensitivity for K_ratio and |b_top(z=0)| on c_w_base = 0.00452
    with open(DATA_DIR / "fci_defect_grid_sensitivity.csv") as f:
        srows = list(csv.DictReader(f))
    assert len(srows) == 36
    groups = {}
    for r in srows:
        if r["c_w_base"] == "0.00452" and float(r["w_crack_over_a"]) > 0:
            key = (r["Ha"], r["w_crack_over_a"], r["c_crack"])
            groups.setdefault(key, []).append(r)
    for key, grp in groups.items():
        kr = [float(r["K_ratio_same_grid"]) for r in grp]
        bc = [float(r["abs_b_top_center"]) for r in grp]
        assert (max(kr) - min(kr)) / min(kr) < 2e-3, f"K_ratio spread too large for {key}"
        assert (max(bc) - min(bc)) / min(bc) < 5e-3, f"|b_top(0)| spread too large for {key}"


def test_field_gradient_csv_channeling_and_figures():
    with open(DATA_DIR / "field_gradient_sweep.csv") as f:
        rows = list(csv.DictReader(f))
    assert len(rows) == 26
    r321 = [r for r in rows if int(r["ny"]) == 321]
    for r in r321:
        if float(r["alpha"]) == 0.0:
            assert abs(float(r["jet_left_over_right"]) - 1.0) < 1e-6
            assert abs(float(r["flow_centroid_z"])) < 1e-7
        elif float(r["alpha"]) == 0.25:
            assert float(r["K_over_K0"]) < 1.0
            assert float(r["K_rms_over_K0"]) < float(r["K_over_K0"])
            assert float(r["flow_centroid_z"]) < 0.0

    for fig_name in (
        "fig1_hunt_benchmark_gci.png",
        "fig2_fci_defect_leakage.png",
        "fig3_field_gradient_asymmetry.png",
    ):
        p = FIG_DIR / fig_name
        assert p.exists() and p.stat().st_size > 50_000
