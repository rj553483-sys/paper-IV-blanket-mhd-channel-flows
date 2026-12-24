"""Unit tests for Paper IV Pb-17Li blanket MHD rectangular-duct solver."""

import math
import pytest

from src.utils import (
    T_REF_K,
    MU_PB17LI_MARTELLI,
    MU_PB17LI_SCHULZ,
    RHO_PB17LI_REF,
    SIGMA_PB17LI_REF,
    calc_pb17li_density,
    calc_pb17li_electrical_resistivity,
    calc_pb17li_electrical_conductivity,
    calc_pb17li_viscosity,
    calc_hartmann_number,
    calc_hartmann_boundary_layer,
    calc_sidewall_boundary_layer,
    calc_reynolds_number,
    calc_interaction_parameter,
    calc_hunt_pressure_gradient_factor,
    calc_mhd_pressure_drop,
)
from src.solver import MHDSolver


def test_martelli_2019_table1_properties():
    # Density: Stankus Table 1 / Eq. (3) at 723.15 K
    rho_723 = calc_pb17li_density(T_REF_K, model="stankus_table1")
    assert rho_723 == pytest.approx(10520.35 - 1.19051 * 723.15, rel=1e-12)
    assert rho_723 == pytest.approx(9659.43, rel=1e-4)
    assert calc_pb17li_density(T_REF_K, model="stankus_eq1") == pytest.approx(9660.56, rel=1e-4)

    # Electrical resistivity & conductivity: Hubberstey Table 1 / Eq. (16)
    rho_el = calc_pb17li_electrical_resistivity(T_REF_K)
    sigma_723 = calc_pb17li_electrical_conductivity(T_REF_K)
    assert rho_el == pytest.approx(1.20307e-6, rel=1e-4)
    assert sigma_723 == pytest.approx(1.0 / rho_el, rel=1e-12)
    assert sigma_723 == pytest.approx(8.3121e5, rel=1e-4)

    # Viscosity: Mogahed Eq. (9) (recommended) & Schulz Eq. (8) (experimental)
    mu_mog = calc_pb17li_viscosity(T_REF_K, model="mogahed")
    mu_sch = calc_pb17li_viscosity(T_REF_K, model="schulz")
    assert mu_mog == pytest.approx(8.23716e-4, rel=1e-4)
    assert mu_sch == pytest.approx(1.29614e-3, rel=1e-4)
    assert calc_pb17li_viscosity(650.0, model="mogahed") > calc_pb17li_viscosity(773.15, model="mogahed")
    assert calc_pb17li_viscosity(650.0, model="schulz") > calc_pb17li_viscosity(773.15, model="schulz")


def test_hartmann_number_and_boundary_layers():
    ha_mog = calc_hartmann_number(10.0, 0.1, SIGMA_PB17LI_REF, MU_PB17LI_MARTELLI)
    ha_sch = calc_hartmann_number(10.0, 0.1, SIGMA_PB17LI_REF, MU_PB17LI_SCHULZ)
    assert ha_mog == pytest.approx(31766.11, rel=1e-4)
    assert ha_sch == pytest.approx(25323.64, rel=1e-4)
    assert calc_hartmann_boundary_layer(0.1, ha_mog) * 1e6 == pytest.approx(3.1480, rel=1e-3)
    assert calc_sidewall_boundary_layer(0.1, ha_mog) * 1e3 == pytest.approx(0.5611, rel=1e-3)


def test_exact_hunt_shercliff_pressure_drop_ordering_and_asymptote():
    ha = calc_hartmann_number(10.0, 0.1, SIGMA_PB17LI_REF, MU_PB17LI_MARTELLI)
    dp_cond = calc_mhd_pressure_drop(SIGMA_PB17LI_REF, 1.0, 10.0, c_w=0.01, regime="conducting", Ha=ha)
    dp_fci = calc_mhd_pressure_drop(SIGMA_PB17LI_REF, 1.0, 10.0, c_w=0.0045203, regime="conducting", Ha=ha)
    dp_ins = calc_mhd_pressure_drop(SIGMA_PB17LI_REF, 1.0, 10.0, c_w=0.0, regime="insulating", Ha=ha)
    dp_plate = calc_mhd_pressure_drop(SIGMA_PB17LI_REF, 1.0, 10.0, c_w=0.01, regime="parallel_plate", Ha=ha)

    assert dp_ins < dp_fci < dp_cond < dp_plate
    # Wide duct (b/a = 100) converges toward the infinite-parallel-plate limit
    k_wide = calc_hunt_pressure_gradient_factor(ha, c_w=0.01, aspect_ratio=100.0, n_terms=10000)
    assert k_wide == pytest.approx(0.01 / 1.01, rel=2e-3)


def test_interaction_parameter_consistency():
    ha = calc_hartmann_number(10.0, 0.1, SIGMA_PB17LI_REF, MU_PB17LI_MARTELLI)
    re = calc_reynolds_number(RHO_PB17LI_REF, 1.0, 0.1, MU_PB17LI_MARTELLI)
    n_from_ha_re = calc_interaction_parameter(ha, re)
    n_direct = calc_interaction_parameter(B0=10.0, a=0.1, sigma=SIGMA_PB17LI_REF, rho=RHO_PB17LI_REF, u0=1.0)
    assert n_from_ha_re == pytest.approx(n_direct, rel=1e-6)
    assert n_direct == pytest.approx(860.513, rel=1e-3)


def test_solver_profiles_and_hunt_sidewall_jets():
    solver = MHDSolver()
    y, u_y, delta_h, dp_dz = solver.compute_profile()
    assert len(y) == solver.n_points
    assert not any(math.isnan(v) or math.isinf(v) for v in u_y)
    assert delta_h * 1e6 == pytest.approx(3.1480, rel=1e-3)
    assert dp_dz == pytest.approx(0.5411, rel=2e-3)

    # Conducting Hartmann walls (c_w > 0) produce M-shaped Hunt side-wall jets
    # where peak velocity near x/b = +/-1 exceeds the duct core velocity at x = 0.
    _, u_x_hunt = solver.compute_sidewall_profile(Ha=500.0, c_w=0.05)
    _, u_x_shercliff = solver.compute_sidewall_profile(Ha=500.0, c_w=0.0)
    mid = len(u_x_hunt) // 2
    assert max(u_x_hunt) > 1.2 * u_x_hunt[mid]
    assert max(u_x_shercliff) == pytest.approx(u_x_shercliff[mid], rel=1e-2)
