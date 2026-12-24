"""
Utility functions for exact Shercliff-Hunt MHD duct solutions, Hartmann boundary
layer scaling, and Pb-17Li thermophysical properties in liquid-metal
breeding-blanket channels.

Pb-17Li thermophysical property correlations follow primary-source Table 1 and
numbered equations of Martelli, Venturini & Utili (2019), Fusion Engineering
and Design 138, 183-195, doi:10.1016/j.fusengdes.2018.11.028:
  - Density (Table 1 / Eq. 3, Stankus et al. 2006, 508-880 K):
        rho(T) = 10520.35 - 1.19051 * T   [kg/m^3]
  - Electrical resistivity (Table 1 / Eq. 16 & Table 11, Hubberstey et al. 1991, 600-800 K):
        rho_el(T) = 103.33e-8 - 6.750e-11 * T + 4.180e-13 * T^2   [Ohm.m]
        sigma(T)  = 1 / rho_el(T)                                  [S/m]
  - Dynamic viscosity:
      * Mogahed et al. (1995) Eq. (9) (recommended reference in Martelli 2019 Table 1, 508-873 K):
            mu(T) = 0.0061091 - 2.2574e-5*T + 3.766e-8*T^2 - 2.2887e-11*T^3   [Pa.s]
      * Schulz (1991) Eq. (8) (experimental Searle-type viscometer, 16.8 at.% Li):
            mu(T) = 1.87e-4 * exp(11640 / (R * T)), R = 8.314 J/(mol.K)       [Pa.s]

Fully developed rectangular-duct MHD pressure-drop and velocity solutions follow:
  - Shercliff, J. A. (1953), Math. Proc. Cambridge Philos. Soc. 49(1), 136-144,
    doi:10.1017/S0305004100028139 (insulating walls, c_w = 0).
  - Hunt, J. C. R. (1965), J. Fluid Mech. 21(4), 577-590,
    doi:10.1017/S0022112065000344 (Case II: conducting Hartmann walls c_w,
    insulating side walls).
  - Sloan, D. M., & Smith, P. (1966), Z. Angew. Math. Mech. 46(7), 439-443,
    doi:10.1002/zamm.19660460705.
  - Ni, M.-J., Munipalli, R., Huang, P., Morley, N. B., & Abdou, M. A. (2007),
    J. Comput. Phys. 227(1), 205-228, doi:10.1016/j.jcp.2007.07.023 (Appendix A).
  - Smolentsev, S., Moreau, R., & Abdou, M. (2008), Fusion Eng. Des. 83(5-6),
    771-783, doi:10.1016/j.fusengdes.2008.07.023.
  - Smolentsev, S., Moreau, R., Buhler, L., & Mistrangelo, C. (2010),
    Fusion Eng. Des. 85(7-9), 1196-1205, doi:10.1016/j.fusengdes.2010.02.038.
  - Smolentsev, S., Rhodes, T., Pulugundla, G., et al. (2018),
    Fusion Eng. Des. 135, 314-323, doi:10.1016/j.fusengdes.2017.06.017.
"""

import math
import numpy as np

# Reference blanket operating temperature: T = 723.15 K (450 C)
T_REF_K = 723.15
R_UNIVERSAL_GAS = 8.314  # J/(mol.K), as quoted in Martelli et al. (2019) Eq. (8)

# Frozen cross-repository shared_physical_constants.json (schema v2.1.0) mirror
# values retained only for schema-mirror traceability (not active solver defaults).
RHO_PB17LI_SHARED_V21 = 9300.0        # kg/m^3
SIGMA_PB17LI_SHARED_V21 = 1.0e6       # S/m
MU_PB17LI_SHARED_V21 = 1.35e-3        # Pa.s


def calc_pb17li_density(T_K=T_REF_K, model="stankus_table1"):
    """
    Pb-17Li liquid density rho(T) [kg/m^3] from Martelli et al. (2019),
    Fusion Eng. Des. 138, 183-195, doi:10.1016/j.fusengdes.2018.11.028.

    Models (valid 508-880 K, 17.0 at.% Li, Stankus et al. 2006):
      - 'stankus_table1' (default, Table 1 / Eq. 3, recommended):
            rho(T) = 10520.35 - 1.19051 * T   (9659.43 kg/m^3 at 723.15 K)
      - 'stankus_eq1' (Eq. 1, first measurement series):
            rho(T) = 10534.01 - 1.20784 * T   (9660.56 kg/m^3 at 723.15 K)
      - 'stankus_eq2' (Eq. 2, second measurement series):
            rho(T) = 10504.47 - 1.17061 * T   (9657.94 kg/m^3 at 723.15 K)
    """
    T = np.asarray(T_K, dtype=float)
    if model == "stankus_table1":
        res = 10520.35 - 1.19051 * T
    elif model == "stankus_eq1":
        res = 10534.01 - 1.20784 * T
    elif model == "stankus_eq2":
        res = 10504.47 - 1.17061 * T
    else:
        raise ValueError(
            f"Unknown density model '{model}'; expected 'stankus_table1', 'stankus_eq1', or 'stankus_eq2'."
        )
    return float(res) if np.ndim(T_K) == 0 else res


def calc_pb17li_electrical_resistivity(T_K=T_REF_K):
    """
    Pb-17Li electrical resistivity rho_el(T) [Ohm.m] from Martelli et al. (2019)
    Table 1, Eq. (16), and Table 11 (Hubberstey et al. 1991, 17.0 at.% Li,
    valid 600-800 K, +/-2% accuracy):

        rho_el(T) = 103.33e-8 - 6.750e-11 * T + 4.180e-13 * T^2

    Evaluated values:
      - T = 650.00 K: 1.1660e-6 Ohm.m  (sigma = 8.5761e5 S/m)
      - T = 723.15 K: 1.2031e-6 Ohm.m  (sigma = 8.3121e5 S/m)
      - T = 773.15 K: 1.2310e-6 Ohm.m  (sigma = 8.1237e5 S/m)
    """
    T = np.asarray(T_K, dtype=float)
    res = 103.33e-8 - 6.750e-11 * T + 4.180e-13 * (T ** 2)
    return float(res) if np.ndim(T_K) == 0 else res


def calc_pb17li_electrical_conductivity(T_K=T_REF_K):
    """
    Pb-17Li electrical conductivity sigma(T) = 1 / rho_el(T) [S/m] from
    Martelli et al. (2019) Table 1 / Eq. (16) (Hubberstey et al. 1991).
    """
    rho_el = calc_pb17li_electrical_resistivity(T_K)
    res = 1.0 / np.asarray(rho_el, dtype=float)
    return float(res) if np.ndim(T_K) == 0 else res


def calc_pb17li_viscosity(T_K=T_REF_K, model="mogahed"):
    """
    Pb-17Li dynamic viscosity mu(T) [Pa.s] from Martelli et al. (2019),
    Fusion Eng. Des. 138, 183-195, doi:10.1016/j.fusengdes.2018.11.028.

    Models:
      - 'mogahed' (default, Table 1 & Eq. 9, proposed as reference by Martelli
        et al. 2019; valid 508-873 K):
            mu(T) = 0.0061091 - 2.2574e-5*T + 3.766e-8*T^2 - 2.2887e-11*T^3
          Evaluated values:
            * T = 650.00 K: 1.0620e-3 Pa.s
            * T = 723.15 K: 8.2372e-4 Pa.s
            * T = 773.15 K: 5.9026e-4 Pa.s
      - 'schulz' (Eq. 8, Schulz 1991 experimental Searle-type viscometer,
        16.8 at.% Li, +/-7% std dev):
            mu(T) = 1.87e-4 * exp(11640 / (8.314 * T))
          Evaluated values:
            * T = 650.00 K: 1.6117e-3 Pa.s
            * T = 723.15 K: 1.2961e-3 Pa.s
            * T = 773.15 K: 1.1436e-3 Pa.s
    """
    T = np.asarray(T_K, dtype=float)
    if model == "mogahed":
        res = (
            0.0061091
            - 2.2574e-5 * T
            + 3.766e-8 * (T ** 2)
            - 2.2887e-11 * (T ** 3)
        )
    elif model == "schulz":
        res = 1.87e-4 * np.exp(11640.0 / (R_UNIVERSAL_GAS * T))
    else:
        raise ValueError(f"Unknown viscosity model '{model}'; expected 'mogahed' or 'schulz'.")
    return float(res) if np.ndim(T_K) == 0 else res


# Exact Martelli et al. (2019) Table 1 reference properties at T = 723.15 K (450 C)
RHO_PB17LI_REF = calc_pb17li_density(T_REF_K, model="stankus_table1")
SIGMA_PB17LI_REF = calc_pb17li_electrical_conductivity(T_REF_K)
MU_PB17LI_MARTELLI = calc_pb17li_viscosity(T_REF_K, model="mogahed")
MU_PB17LI_SCHULZ = calc_pb17li_viscosity(T_REF_K, model="schulz")


def calc_hartmann_number(B0, a, sigma=SIGMA_PB17LI_REF, mu=MU_PB17LI_MARTELLI):
    """
    Calculate exact physical Hartmann number:
        Ha = B0 * a * sqrt(sigma / mu)

    At B0 = 10 T, a = 0.1 m, T = 723.15 K (Martelli et al. 2019 Table 1
    sigma = 8.3121e5 S/m):
      - Mogahed Eq. (9) mu = 8.2372e-4 Pa.s: Ha = 31,766.11 (delta_H = 3.148 um)
      - Schulz  Eq. (8) mu = 1.2961e-3 Pa.s: Ha = 25,323.64 (delta_H = 3.949 um)
    """
    return float(B0 * a * np.sqrt(sigma / mu))


def calc_hartmann_boundary_layer(a, Ha):
    """
    Calculate Hartmann boundary layer thickness: delta_H = a / Ha [m].
    """
    return float(a / Ha)


def calc_sidewall_boundary_layer(a, Ha):
    """
    Calculate Shercliff/Hunt side-wall boundary layer thickness:
        delta_S = a / sqrt(Ha) [m].
    """
    return float(a / math.sqrt(Ha))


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


def _default_hunt_terms(Ha, aspect_ratio):
    """Choose a Fourier mode count guaranteeing < 1e-6 relative convergence.

    Side-wall Shercliff/Hunt layers have width delta_S / a = Ha^(-1/2), so the
    Fourier sum peaks near k ~ (aspect_ratio / pi) * sqrt(Ha) and decays as k^-4
    for k >> sqrt(Ha). Taking N >= 25 * aspect_ratio * sqrt(Ha) (with floor 2000)
    achieves < 1e-6 relative error across Ha in [1, 1e5].
    """
    return max(2000, int(math.ceil(25.0 * aspect_ratio * math.sqrt(max(float(Ha), 1.0)))))


def calc_hunt_pressure_gradient_factor(Ha, c_w=0.0, aspect_ratio=1.0, n_terms=None):
    """
    Exact analytical Hunt (1965) Case II / Shercliff (1953) dimensionless MHD
    pressure-gradient factor K = (-dP/dz) / (sigma * u0 * B0^2) for fully
    developed laminar flow in a rectangular duct of half-width a along B0 and
    half-width b perpendicular to B0 (aspect_ratio = b / a).

    Boundary conditions:
      - Hartmann walls at y = +/-a: thin conducting walls with conductance ratio
        c_w = (sigma_w * t_w) / (sigma * a) >= 0.
      - Side walls at x = +/-b: electrically insulating (c_s = 0).
      - At c_w = 0, reduces identically to the exact Shercliff (1953) solution.
      - As aspect_ratio -> infinity, approaches the infinite-parallel-plate
        asymptotes c_w / (1 + c_w) (for c_w > 0) and 1 / Ha (for c_w = 0).

    References:
      - Hunt (1965), J. Fluid Mech. 21(4), 577-590, doi:10.1017/S0022112065000344.
      - Shercliff (1953), Math. Proc. Cambridge Philos. Soc. 49(1), 136-144,
        doi:10.1017/S0305004100028139.
      - Ni et al. (2007), J. Comput. Phys. 227(1), 205-228, Appendix A,
        doi:10.1016/j.jcp.2007.07.023.
    """
    Ha = float(Ha)
    c_w = float(c_w)
    aspect_ratio = float(aspect_ratio)
    if Ha <= 0.0:
        raise ValueError("Hartmann number Ha must be positive.")
    if c_w < 0.0:
        raise ValueError("Wall conductance ratio c_w must be non-negative.")
    if aspect_ratio <= 0.0:
        raise ValueError("Duct aspect_ratio (b/a) must be positive.")

    n = _default_hunt_terms(Ha, aspect_ratio) if n_terms is None else int(n_terms)
    if n < 1:
        raise ValueError("n_terms must be a positive integer.")

    k = np.arange(n, dtype=np.float64)
    alpha = (2.0 * k + 1.0) * (math.pi / (2.0 * aspect_ratio))
    N_k = np.hypot(Ha, 2.0 * alpha)
    r1 = 0.5 * (N_k + Ha)
    # Cancellation-free root r2 = (N_k - Ha)/2 = alpha^2 / r1
    r2 = (alpha * alpha) / r1
    t1 = np.tanh(r1)
    t2 = np.tanh(r2)
    P1 = t1 + c_w * r1
    P2 = t2 + c_w * r2

    bracket = 1.0 - (P2 * (t1 / r1) + P1 * (t2 / r2)) / (P1 + P2)
    q_tilde = float(np.sum((2.0 / ((aspect_ratio ** 2) * (alpha ** 4))) * bracket))
    return float(1.0 / ((Ha ** 2) * q_tilde))


def _cosh_ratio(r, y):
    """Overflow-safe evaluation of cosh(r * y) / cosh(r) for r > 0 and |y| <= 1."""
    abs_y = np.abs(y)
    return (np.exp(-r * (1.0 - abs_y)) + np.exp(-r * (1.0 + abs_y))) / (1.0 + np.exp(-2.0 * r))


def calc_hunt_velocity_slice(
    Ha,
    c_w=0.0,
    aspect_ratio=1.0,
    *,
    axis="y",
    coords=None,
    fixed_coord=0.0,
    n_terms=None,
):
    """
    Evaluate an exact 1D slice of the 2D Hunt (1965) Case II / Shercliff (1953)
    normalized velocity field u(x, y) / u0 in a rectangular duct.

    Parameters
    ----------
    Ha : float
        Hartmann number.
    c_w : float
        Hartmann-wall conductance ratio (>= 0; c_w = 0 gives Shercliff flow).
    aspect_ratio : float
        Duct aspect ratio l = b / a (default 1.0, square duct).
    axis : {'y', 'x'}
        'y': Hartmann-wall-normal slice y/a in [-1, 1] at fixed x/b = fixed_coord.
        'x': Side-wall-normal slice x/b in [-1, 1] at fixed y/a = fixed_coord
             (reveals M-shaped Hunt side-wall jets for c_w > 0).
    coords : array-like or None
        Normalized coordinates in [-1, 1] along the chosen axis.
    fixed_coord : float
        Normalized coordinate in [-1, 1] on the orthogonal axis (default 0.0).
    n_terms : int or None
        Number of Fourier modes.
    """
    Ha = float(Ha)
    c_w = float(c_w)
    aspect_ratio = float(aspect_ratio)
    if coords is None:
        coords = np.linspace(-1.0, 1.0, 501)
    coords = np.asarray(coords, dtype=np.float64)

    n = min(_default_hunt_terms(Ha, aspect_ratio), 4000) if n_terms is None else int(n_terms)
    k = np.arange(n, dtype=np.float64)
    alpha = (2.0 * k + 1.0) * (math.pi / (2.0 * aspect_ratio))
    N_k = np.hypot(Ha, 2.0 * alpha)
    r1 = 0.5 * (N_k + Ha)
    r2 = (alpha * alpha) / r1
    t1 = np.tanh(r1)
    t2 = np.tanh(r2)
    P1 = t1 + c_w * r1
    P2 = t2 + c_w * r2

    # Exact mean dimensionless flow rate Q_tilde for unit-mean normalization
    bracket = 1.0 - (P2 * (t1 / r1) + P1 * (t2 / r2)) / (P1 + P2)
    q_tilde = float(np.sum((2.0 / ((aspect_ratio ** 2) * (alpha ** 4))) * bracket))

    coeff_x = (2.0 * ((-1.0) ** k)) / (aspect_ratio * (alpha ** 3))
    w1 = P2 / (P1 + P2)
    w2 = P1 / (P1 + P2)

    if axis == "y":
        x_val = float(fixed_coord) * aspect_ratio
        cos_x = np.cos(alpha * x_val)
        # Sum over k for each y
        # Shape: (len(coords), n) would be large; accumulate in chunks for low memory
        v_raw = np.zeros_like(coords)
        chunk = 250
        for i0 in range(0, n, chunk):
            i1 = min(i0 + chunk, n)
            r1_c = r1[i0:i1][None, :]
            r2_c = r2[i0:i1][None, :]
            y_c = coords[:, None]
            mode_y = 1.0 - w1[i0:i1][None, :] * _cosh_ratio(r1_c, y_c) - w2[i0:i1][None, :] * _cosh_ratio(r2_c, y_c)
            v_raw += mode_y @ (coeff_x[i0:i1] * cos_x[i0:i1])
    elif axis == "x":
        y_val = float(fixed_coord)
        mode_y = 1.0 - w1 * _cosh_ratio(r1, y_val) - w2 * _cosh_ratio(r2, y_val)
        x_phys = coords * aspect_ratio
        v_raw = np.zeros_like(coords)
        chunk = 250
        for i0 in range(0, n, chunk):
            i1 = min(i0 + chunk, n)
            cos_mat = np.cos(x_phys[:, None] * alpha[i0:i1][None, :])
            v_raw += cos_mat @ (coeff_x[i0:i1] * mode_y[i0:i1])
    else:
        raise ValueError(f"Unknown axis '{axis}'; expected 'y' or 'x'.")

    return coords, v_raw / q_tilde


def calc_mhd_pressure_drop(
    sigma,
    u0,
    B0,
    c_w=0.01,
    regime="conducting",
    Ha=None,
    aspect_ratio=1.0,
    n_terms=None,
):
    """
    Calculate MHD pressure drop gradient magnitude |dP/dz| in a rectangular
    duct [MPa/m].

    Regimes:
      - 'conducting' (default, exact Hunt 1965 Case II rectangular-duct Fourier
        series with conducting Hartmann walls c_w and insulating side walls):
            |dP/dz| = sigma * u0 * B0^2 * K_Hunt(Ha, c_w, aspect_ratio)
      - 'insulating' (exact Shercliff 1953 rectangular-duct Fourier series,
        c_w = 0):
            |dP/dz| = sigma * u0 * B0^2 * K_Shercliff(Ha, aspect_ratio)
      - 'parallel_plate' (infinite-parallel-plate b/a -> infinity asymptote;
        NOT a finite square duct):
            |dP/dz| = sigma * u0 * B0^2 * (c_w / (1 + c_w))   for c_w > 0
            |dP/dz| = sigma * u0 * B0^2 / Ha                  for c_w = 0
    """
    if regime in ("conducting", "hunt"):
        if Ha is None or Ha <= 0:
            raise ValueError("Exact Hunt rectangular-duct regime requires a positive Hartmann number Ha.")
        K = calc_hunt_pressure_gradient_factor(Ha, c_w=c_w, aspect_ratio=aspect_ratio, n_terms=n_terms)
        dp_dz_pascals = sigma * u0 * (B0 ** 2) * K
    elif regime in ("insulating", "shercliff"):
        if Ha is None or Ha <= 0:
            raise ValueError("Exact Shercliff insulating-wall regime requires a positive Hartmann number Ha.")
        K = calc_hunt_pressure_gradient_factor(Ha, c_w=0.0, aspect_ratio=aspect_ratio, n_terms=n_terms)
        dp_dz_pascals = sigma * u0 * (B0 ** 2) * K
    elif regime == "parallel_plate":
        if c_w > 0.0:
            dp_dz_pascals = sigma * u0 * (B0 ** 2) * (c_w / (1.0 + c_w))
        else:
            if Ha is None or Ha <= 0:
                raise ValueError("Parallel-plate insulating limit requires a positive Hartmann number Ha.")
            dp_dz_pascals = (sigma * u0 * (B0 ** 2)) / Ha
    else:
        raise ValueError(
            f"Unknown regime '{regime}'; expected 'conducting', 'insulating', or 'parallel_plate'."
        )
    return float(dp_dz_pascals / 1.0e6)
