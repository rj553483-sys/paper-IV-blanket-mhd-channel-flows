"""Unit tests for Paper IV Pb-17Li blanket MHD channel solver."""

import math
import pytest
from src.utils import (
    MU_PB17LI_MARTELLI,
    RHO_PB17LI_REF,
    SIGMA_PB17LI_REF,
    calc_pb17li_viscosity,
    calc_hartmann_number,
    calc_hartmann_boundary_layer,
    calc_reynolds_number,
    calc_interaction_parameter,
    calc_mhd_pressure_drop,
)
from src.solver import MHDSolver


def test_hartmann_number_physical_range():
    # At mu = 1.60e-3 Pa.s (650 K): Ha = 25,000, delta_H = 4.00 um
    ha_low = calc_hartmann_number(10.0, 0.1, 1.0e6, 1.6e-3)
    assert ha_low == pytest.approx(25000.0, rel=1e-6)
    assert calc_hartmann_boundary_layer(0.1, ha_low) * 1e6 == pytest.approx(4.0, rel=1e-6)

    # At Martelli et al. (2019) mu = 1.35e-3 Pa.s (723 K): Ha = 27,216.55, delta_H = 3.674 um
    ha_martelli = calc_hartmann_number(10.0, 0.1, SIGMA_PB17LI_REF, MU_PB17LI_MARTELLI)
    assert 25000.0 <= ha_martelli <= 31623.0
    assert ha_martelli == pytest.approx(27216.5527, rel=1e-4)
    delta_um = calc_hartmann_boundary_layer(0.1, ha_martelli) * 1e6
    assert 3.16 <= delta_um <= 4.00

    # At legacy mu = 1.0e-3 Pa.s: Ha = 31,622.78, delta_H = 3.162 um
    ha_high = calc_hartmann_number(10.0, 0.1, 1.0e6, 1.0e-3)
    assert ha_high == pytest.approx(31622.7766, rel=1e-4)


def test_martelli_viscosity_correction():
    mu_723 = calc_pb17li_viscosity(723.15)
    # ~35% higher than legacy 1.0e-3 Pa.s
    assert mu_723 == pytest.approx(1.35e-3, rel=0.02)
    assert calc_pb17li_viscosity(650.0) > calc_pb17li_viscosity(773.15)


def test_pressure_drop_regimes_reconciled():
    # Bare conducting wall c_w = 0.01 -> 0.9901 MPa/m
    dp_cond = calc_mhd_pressure_drop(1.0e6, 1.0, 10.0, c_w=0.01, regime="conducting")
    assert dp_cond == pytest.approx(0.990099, rel=1e-4)

    # FCI-mitigated conducting wall c_w_eff = 0.0045203 -> 0.45 MPa/m
    dp_fci = calc_mhd_pressure_drop(1.0e6, 1.0, 10.0, c_w=0.0045203, regime="conducting")
    assert dp_fci == pytest.approx(0.45, rel=1e-3)

    # Insulating-wall Shercliff limit c_w = 0
    ha = calc_hartmann_number(10.0, 0.1, 1.0e6, MU_PB17LI_MARTELLI)
    dp_ins = calc_mhd_pressure_drop(1.0e6, 1.0, 10.0, c_w=0.0, regime="insulating", Ha=ha)
    assert dp_ins == pytest.approx(100.0 / ha, rel=1e-5)
    assert dp_ins < dp_fci < dp_cond


def test_interaction_parameter_consistency():
    ha = calc_hartmann_number(10.0, 0.1, 1.0e6, MU_PB17LI_MARTELLI)
    re = calc_reynolds_number(RHO_PB17LI_REF, 1.0, 0.1, MU_PB17LI_MARTELLI)
    n_from_ha_re = calc_interaction_parameter(ha, re)
    n_direct = calc_interaction_parameter(B0=10.0, a=0.1, sigma=1.0e6, rho=RHO_PB17LI_REF, u0=1.0)
    assert n_from_ha_re == pytest.approx(n_direct, rel=1e-6)
    assert n_direct == pytest.approx(1075.2688, rel=1e-4)


def test_solver_profile_no_overflow():
    solver = MHDSolver()
    y, u_y, delta_h, dp_dz = solver.compute_profile()
    assert len(y) == solver.n_points
    assert not any(math.isnan(v) or math.isinf(v) for v in u_y)
    assert delta_h * 1e6 == pytest.approx(3.6742, rel=1e-3)
    assert dp_dz == pytest.approx(0.9901, rel=1e-3)
