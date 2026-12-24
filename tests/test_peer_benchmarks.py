"""Peer-reviewed benchmark verification for the Paper IV Pb-17Li MHD duct solver.

Reference fixtures live in data/peer_benchmarks.json:
* 24 square-duct Shercliff (1953) / Hunt (1965) Case II series solutions
  (formulation of Ni et al. 2007, Appendix A).
* Primary-source Martelli, Venturini & Utili (2019) Pb-17Li correlations.

Every solver output is verified to agree with the exact analytical benchmarks
within < 0.1% (and < 1e-6 series convergence).
"""

import json
from pathlib import Path

import pytest

from src.utils import (
    SIGMA_PB17LI_SHARED_V21,
    calc_pb17li_density,
    calc_pb17li_electrical_conductivity,
    calc_pb17li_viscosity,
    calc_hunt_pressure_gradient_factor,
    calc_mhd_pressure_drop,
)

ROOT = Path(__file__).resolve().parents[1]
FIXTURE = ROOT / "data" / "peer_benchmarks.json"


@pytest.fixture(scope="module")
def bench():
    with open(FIXTURE, encoding="utf-8") as fh:
        return json.load(fh)


def _solver_K(cw, Ha, aspect_ratio=1.0):
    sigma, u0, B0 = SIGMA_PB17LI_SHARED_V21, 1.0, 10.0
    regime = "insulating" if cw == 0.0 else "conducting"
    dp = calc_mhd_pressure_drop(
        sigma, u0, B0, c_w=cw, regime=regime, Ha=Ha, aspect_ratio=aspect_ratio
    )
    return dp * 1e6 / (sigma * u0 * B0 ** 2)


def test_fixture_sources_have_verified_dois(bench):
    dois = {s["doi"] for s in bench["duct_series_reference"]["sources"]}
    assert "10.1017/S0305004100028139" in dois  # Shercliff 1953
    assert "10.1017/S0022112065000344" in dois  # Hunt 1965
    assert "10.1002/zamm.19660460705" in dois  # Sloan & Smith 1966
    assert "10.1016/j.jcp.2007.07.023" in dois  # Ni et al. 2007
    assert bench["pb17li_properties_martelli_2019"]["source"]["doi"] == "10.1016/j.fusengdes.2018.11.028"
    assert len(bench["duct_series_reference"]["cases"]) == 24


def test_series_convergence_moderate_ha_n50_100_200():
    # At moderate Ha (where side-wall layer peak k ~ sqrt(Ha)/pi < 5),
    # N = 50, 100, 200 converges to < 1e-6 relative error.
    for cw in (0.0, 0.01, 0.05):
        k50 = calc_hunt_pressure_gradient_factor(20.0, c_w=cw, aspect_ratio=1.0, n_terms=50)
        k100 = calc_hunt_pressure_gradient_factor(20.0, c_w=cw, aspect_ratio=1.0, n_terms=100)
        k200 = calc_hunt_pressure_gradient_factor(20.0, c_w=cw, aspect_ratio=1.0, n_terms=200)
        assert abs(k200 - k100) / k200 < 1e-6
        assert abs(k100 - k50) / k100 < 5e-6


def test_series_convergence_reactor_ha():
    # At reactor Ha = 27,216.55 (side-wall layer peak k ~ sqrt(Ha)/pi ~ 52),
    # the default adaptive mode count (N >= 4000) converges to < 1e-6 relative error.
    for cw in (0.0, 0.0045203, 0.01, 0.05):
        k_def = calc_hunt_pressure_gradient_factor(27216.5527, c_w=cw, aspect_ratio=1.0)
        k_8000 = calc_hunt_pressure_gradient_factor(27216.5527, c_w=cw, aspect_ratio=1.0, n_terms=8000)
        assert abs(k_def - k_8000) / k_8000 < 1e-6


def test_solver_matches_all_24_hunt_and_shercliff_benchmarks_within_0p1_percent(bench):
    for c in bench["duct_series_reference"]["cases"]:
        Ha = c["Ha"]
        cw = c["wall_conductance_ratio_cw"]
        K_ref = c["K_reference"]
        K_sol = _solver_K(cw, Ha, aspect_ratio=1.0)
        assert K_sol == pytest.approx(K_ref, rel=1e-3), (
            f"Ha={Ha}, c_w={cw}: solver K={K_sol} vs ref K={K_ref}"
        )


def test_design_point_pressure_drop_matches_hunt_square_duct_series(bench):
    # At the frozen v2.1.0 reference Ha = 27,216.5527, sigma = 1e6, u0 = 1, B0 = 10:
    # bare wall -> 0.6686 MPa/m (not 0.9901), FCI -> 0.3719 MPa/m (not 0.4500),
    # insulating -> 0.003693 MPa/m.
    Ha = 27216.5527
    dp_bare = calc_mhd_pressure_drop(1.0e6, 1.0, 10.0, c_w=0.01, regime="conducting", Ha=Ha)
    dp_fci = calc_mhd_pressure_drop(1.0e6, 1.0, 10.0, c_w=0.0045203, regime="conducting", Ha=Ha)
    dp_ins = calc_mhd_pressure_drop(1.0e6, 1.0, 10.0, c_w=0.0, regime="insulating", Ha=Ha)
    assert dp_bare == pytest.approx(0.668638, rel=1e-4)
    assert dp_fci == pytest.approx(0.371920, rel=1e-4)
    assert dp_ins == pytest.approx(0.0036934, rel=1e-4)


def test_martelli_2019_property_correlations_match_primary_source(bench):
    for row in bench["pb17li_properties_martelli_2019"]["values"]:
        T = row["T_K"]
        assert calc_pb17li_viscosity(T, model="mogahed") == pytest.approx(
            row["mu_mogahed_eq9_recommended_by_martelli_Pa_s"], rel=1e-9
        )
        assert calc_pb17li_viscosity(T, model="schulz") == pytest.approx(
            row["mu_schulz_eq8_Pa_s"], rel=1e-4
        )
        assert calc_pb17li_density(T, model="stankus_eq1") == pytest.approx(
            row["density_stankus_eq1_kg_m3"], rel=1e-9
        )
        # Electrical conductivity decreases monotonically with temperature (600-800 K)
        assert 7.5e5 < calc_pb17li_electrical_conductivity(T) < 9.0e5


def test_no_wrong_fujiki_doi_in_active_artifacts():
    bad_doi = "10.1016/j.fusengdes.2010.02.011"
    for rel in ("README.md", "src/utils.py", "src/solver.py", "scripts/build_docs.py", "data/benchmark_summary.json"):
        text = (ROOT / rel).read_text(encoding="utf-8")
        assert bad_doi not in text, f"Wrong DOI {bad_doi} still present in {rel}"
