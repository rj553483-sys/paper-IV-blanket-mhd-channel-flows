"""Peer-reviewed benchmark comparison for the Paper IV Pb-17Li MHD screening correlations.

Reference fixtures live in ``data/peer_benchmarks.json``:

* Square-duct Shercliff (1953) / Hunt (1965) series solutions (formulation of
  Ni et al. 2007, Appendix A; evaluated with the open-source LM-MHD-Toolbox).
* Pb-17Li property correlations reviewed by Martelli et al. (2019).

These tests pin the *documented* agreement and disagreement between the
repository correlations and the series solutions; they do not assert that the
screening correlations are exact.
"""

import json
import math
from pathlib import Path

import pytest

from src.utils import (
    MU_PB17LI_MARTELLI,
    RHO_PB17LI_REF,
    SIGMA_PB17LI_REF,
    calc_hartmann_number,
    calc_mhd_pressure_drop,
    calc_pb17li_viscosity,
)

ROOT = Path(__file__).resolve().parents[1]
FIXTURE = ROOT / "data" / "peer_benchmarks.json"


@pytest.fixture(scope="module")
def bench():
    with open(FIXTURE, encoding="utf-8") as fh:
        return json.load(fh)


def _case(bench, Ha, cw):
    for c in bench["duct_series_reference"]["cases"]:
        if math.isclose(c["Ha"], Ha, rel_tol=1e-9) and math.isclose(c["wall_conductance_ratio_cw"], cw, abs_tol=1e-12):
            return c
    raise AssertionError(f"missing fixture Ha={Ha} c_w={cw}")


def _solver_K(cw, Ha):
    sigma, u0, B0 = SIGMA_PB17LI_REF, 1.0, 10.0
    regime = "insulating" if cw == 0.0 else "conducting"
    dp = calc_mhd_pressure_drop(sigma, u0, B0, c_w=cw, regime=regime, Ha=Ha)  # MPa/m
    return dp * 1e6 / (sigma * u0 * B0 ** 2)


def test_fixture_sources_have_verified_dois(bench):
    dois = {s["doi"] for s in bench["duct_series_reference"]["sources"]}
    assert "10.1017/S0305004100028139" in dois  # Shercliff 1953
    assert "10.1017/S0022112065000344" in dois  # Hunt 1965
    assert bench["pb17li_properties_martelli_2019"]["source"]["doi"] == "10.1016/j.fusengdes.2018.11.028"
    assert len(bench["duct_series_reference"]["cases"]) == 24


def test_series_reference_is_converged(bench):
    conv = list(bench["duct_series_reference"]["convergence_check_K_cw0p01_Ha27216"].values())
    assert max(conv) / min(conv) - 1.0 < 1e-4


def test_insulating_shercliff_limit_matches_square_duct_series_at_design_ha(bench):
    # High-Ha insulating square duct: K -> 1/Ha. Solver uses exactly 1/Ha.
    Ha = calc_hartmann_number(10.0, 0.1, SIGMA_PB17LI_REF, MU_PB17LI_MARTELLI)
    ref = _case(bench, 27216.5527, 0.0)
    assert _solver_K(0.0, Ha) == pytest.approx(ref["K_reference"], rel=0.01)
    # The series value approaches 1/Ha from above as Ha grows.
    ratios = [_case(bench, h, 0.0)["K_reference"] * h for h in (100, 1000, 5000, 27216.5527)]
    assert all(r > 1.0 for r in ratios)
    assert ratios == sorted(ratios, reverse=True)


def test_conducting_wall_correlation_is_infinite_plate_limit_not_square_duct(bench):
    # At the 10 T design point the infinite-parallel-plate correlation
    # K = c_w/(1 + c_w) overestimates the square-duct Hunt series solution.
    Ha = 27216.5527
    ref_bare = _case(bench, Ha, 0.01)
    ref_fci = _case(bench, Ha, 0.0045203)
    assert _solver_K(0.01, Ha) / ref_bare["K_reference"] == pytest.approx(1.4808, rel=2e-3)
    assert _solver_K(0.0045203, Ha) / ref_fci["K_reference"] == pytest.approx(1.2099, rel=2e-3)
    # The square-duct series itself satisfies the ordering insulating < FCI < bare wall.
    assert _case(bench, Ha, 0.0)["K_reference"] < ref_fci["K_reference"] < ref_bare["K_reference"]


def test_conducting_correlation_invalid_at_low_hartmann(bench):
    # c_w/(1 + c_w) is Ha-independent; the series solution is not.
    assert _solver_K(0.01, 100.0) / _case(bench, 100.0, 0.01)["K_reference"] < 0.5


def test_repository_viscosity_fit_differs_from_martelli_equations(bench):
    vals = {v["T_K"]: v for v in bench["pb17li_properties_martelli_2019"]["values"]}
    v = vals[723.15]
    mu_repo = float(calc_pb17li_viscosity(723.15))
    assert mu_repo == pytest.approx(v["mu_repo_arrhenius_Pa_s"], rel=1e-6)
    assert mu_repo == pytest.approx(1.35e-3, rel=0.02)
    # Schulz Eq. (8) as quoted by Martelli et al.: within ~5 % of the repo fit.
    assert mu_repo / v["mu_schulz_eq8_Pa_s"] == pytest.approx(1.042, rel=5e-3)
    # Mogahed Eq. (9), the correlation Martelli et al. recommend: ~39 % lower.
    assert v["mu_mogahed_eq9_recommended_by_martelli_Pa_s"] / mu_repo == pytest.approx(0.610, rel=5e-3)
    # Density: repo 9300 kg/m3 vs Stankus Eq. (1) selected by Martelli et al. (~9661 kg/m3).
    assert RHO_PB17LI_REF == 9300.0
    assert v["density_stankus_eq1_kg_m3"] == pytest.approx(9660.56, rel=1e-5)

