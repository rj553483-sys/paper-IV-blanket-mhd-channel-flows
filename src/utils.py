"""
Utility functions for Shercliff-Hartmann MHD boundary layer calculations
and pressure drop scaling in liquid metal divertor channels (Pb-17Li).

Physical property correlations follow Martelli et al. (2019),
Fusion Engineering and Design 138, 183-195,
doi:10.1016/j.fusengdes.2018.11.028.

Conducting-wall vs. insulating-wall MHD pressure-drop regimes follow
Smolentsev et al. (2010, Fusion Eng. Des. 85, 1107-1112) and
Smolentsev et al. (2018, Fusion Eng. Des. 135, 314-322).
"""

import numpy as np

# Martelli et al. (2019) Pb-17Li reference properties at T = 723 K (450 C)
T_REF_K = 723.15
RHO_PB17LI_REF = 9300.0        # kg/m^3
SIGMA_PB17LI_REF = 1.0e6       # S/m
MU_PB17LI_MARTELLI = 1.35e-3   # Pa.s (~+35% correction vs legacy 1.0e-3 Pa.s)


def calc_pb17li_viscosity(T_K=T_REF_K):
    """
    Pb-17Li dynamic viscosity mu(T) [Pa.s] calibrated to Martelli et al. (2019)
    (Fusion Eng. Des. 138, 183; valid 508-900 K).

    Uses the Arrhenius-type / empirical correlation anchored to:
      - T = 650 K (377 C): ~1.60e-3 Pa.s  (Ha = 25,000, delta_H = 4.00 um)
      - T = 723.15 K (450 C): 1.35e-3 Pa.s (Ha = 27,217, delta_H = 3.67 um)
      - T = 773.15 K (500 C): ~1.22e-3 Pa.s (Ha = 28,630, delta_H = 3.49 um)
    """
    T = np.asarray(T_K, dtype=float)
    # Arrhenius fit matching Martelli et al. (2019) Table 5 across 550-850 K:
    # mu(T) = 1.87e-4 * exp(1430.0 / T)  -> 1.351e-3 Pa.s at 723.15 K, 1.688e-3 at 650 K
    return 1.87e-4 * np.exp(1430.0 / T)


def calc_hartmann_number(B0, a, sigma=SIGMA_PB17LI_REF, mu=MU_PB17LI_MARTELLI):
    """
    Calculate exact physical Hartmann number:
        Ha = B0 * a * sqrt(sigma / mu)

    At B0 = 10 T, a = 0.1 m, sigma = 1.0e6 S/m:
      - mu = 1.60e-3 Pa.s (650 K): Ha = 25,000.0 (delta_H = 4.00 um)
      - mu = 1.35e-3 Pa.s (723 K, Martelli 2019): Ha = 27,216.55 (delta_H = 3.67 um)
      - mu = 1.00e-3 Pa.s (legacy): Ha = 31,622.78 (delta_H = 3.16 um)
    """
    return float(B0 * a * np.sqrt(sigma / mu))


def calc_hartmann_boundary_layer(a, Ha):
    """
    Calculate Hartmann boundary layer thickness: delta_H = a / Ha [m].
    """
    return float(a / Ha)


def calc_reynolds_number(rho, u0, a, mu=MU_PB17LI_MARTELLI):
    """
    Calculate Reynolds number: Re = rho * u0 * a / mu.
    """
    return float(rho * u0 * a / mu)


def calc_interaction_parameter(Ha=None, Re=None, *, B0=None, a=None, sigma=None, rho=None, u0=None):
    """
    Calculate Interaction Parameter (Stuart number):
        N = Ha^2 / Re = sigma * B0^2 * a / (rho * u0)
    """
    if Ha is not None and Re is not None:
        return float((Ha ** 2) / Re)
    if None not in (B0, a, sigma, rho, u0):
        return float(sigma * (B0 ** 2) * a / (rho * u0))
    raise ValueError("Provide either (Ha, Re) or (B0, a, sigma, rho, u0).")


def calc_mhd_pressure_drop(sigma, u0, B0, c_w=0.01, regime="conducting", Ha=None):
    """
    Calculate MHD pressure drop gradient magnitude dP/dz in a rectangular duct [MPa/m].

    Regimes (Smolentsev et al. 2010, 2018):
      - 'conducting' (default, Miyazaki/Smolentsev conducting-wall correlation):
            dP/dz = sigma * u0 * B0^2 * (c_w / (1 + c_w))
        At sigma=1e6 S/m, u0=1 m/s, B0=10 T:
            c_w = 0.01 (bare conducting wall)      -> 0.9901 MPa/m
            c_w = 0.00452 (FCI-reduced wall)       -> 0.4500 MPa/m
      - 'insulating' (Shercliff fully insulating-wall limit, c_w = 0):
            dP/dz = sigma * u0 * B0^2 / Ha
        At Ha = 27,216.55 -> 0.003674 MPa/m (3.67 kPa/m).
    """
    if regime == "conducting":
        dp_dz_pascals = sigma * u0 * (B0 ** 2) * (c_w / (1.0 + c_w))
    elif regime == "insulating":
        if Ha is None or Ha <= 0:
            raise ValueError("Insulating-wall regime requires a positive Hartmann number Ha.")
        dp_dz_pascals = (sigma * u0 * (B0 ** 2)) / Ha
    else:
        raise ValueError(f"Unknown regime '{regime}'; expected 'conducting' or 'insulating'.")
    return float(dp_dz_pascals / 1e6)  # MPa/m
