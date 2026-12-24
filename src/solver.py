"""
Analytical Fourier-series solver for Shercliff (1953) & Hunt (1965) MHD
velocity profiles, boundary layers, and pressure gradients in liquid-metal
breeding-blanket channels (Pb-17Li).

Physical basis (zero hard-coded pressure-drop constants):
- Exact rectangular-duct MHD Fourier series: Hunt (1965) Case II (conducting
  Hartmann walls c_w, insulating side walls; doi:10.1017/S0022112065000344) and
  Shercliff (1953) insulating limit (c_w = 0; doi:10.1017/S0305004100028139),
  verified against Ni et al. (2007) Appendix A (doi:10.1016/j.jcp.2007.07.023).
- Exact Martelli, Venturini & Utili (2019) Table 1 Pb-17Li properties at
  T = 723.15 K (doi:10.1016/j.fusengdes.2018.11.028):
    * Density (Stankus Table 1 / Eq. 3): rho = 9659.43 kg/m^3
    * Electrical conductivity (Hubberstey Table 1 / Eq. 16): sigma = 8.3121e5 S/m
    * Dynamic viscosity (Mogahed Table 1 / Eq. 9, recommended): mu = 8.2403e-4 Pa.s
      (with Schulz Eq. 8 experimental viscosity mu = 1.2963e-3 Pa.s reported
      alongside as sensitivity).
"""

# Figure policy: this solver does NOT write figures by default. The committed
# figures/*_vector.svg are produced solely by scripts/generate_figures.py (the single
# deterministic figure builder). Legacy solver-side diagnostic plots are written only
# with the explicit flag `--write-figures`, and then only to a scratch directory
# (default `scratch/solver_figures/`, git-ignored), never to figures/.
import argparse
import os
import json
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt

try:
    from src.utils import (
        T_REF_K,
        MU_PB17LI_MARTELLI,
        MU_PB17LI_SCHULZ,
        MU_PB17LI_SHARED_V21,
        RHO_PB17LI_REF,
        RHO_PB17LI_SHARED_V21,
        SIGMA_PB17LI_REF,
        SIGMA_PB17LI_SHARED_V21,
        calc_hartmann_number,
        calc_hartmann_boundary_layer,
        calc_sidewall_boundary_layer,
        calc_reynolds_number,
        calc_interaction_parameter,
        calc_hunt_pressure_gradient_factor,
        calc_hunt_velocity_slice,
        calc_mhd_pressure_drop,
    )
except ImportError:
    from utils import (
        T_REF_K,
        MU_PB17LI_MARTELLI,
        MU_PB17LI_SCHULZ,
        MU_PB17LI_SHARED_V21,
        RHO_PB17LI_REF,
        RHO_PB17LI_SHARED_V21,
        SIGMA_PB17LI_REF,
        SIGMA_PB17LI_SHARED_V21,
        calc_hartmann_number,
        calc_hartmann_boundary_layer,
        calc_sidewall_boundary_layer,
        calc_reynolds_number,
        calc_interaction_parameter,
        calc_hunt_pressure_gradient_factor,
        calc_hunt_velocity_slice,
        calc_mhd_pressure_drop,
    )


class MHDSolver:
    def __init__(
        self,
        a=0.1,
        B0=10.0,
        u0=1.0,
        sigma=SIGMA_PB17LI_REF,
        mu=MU_PB17LI_MARTELLI,
        rho=RHO_PB17LI_REF,
        c_w=0.01,
        aspect_ratio=1.0,
        n_points=500,
    ):
        self.a = a
        self.B0 = B0
        self.u0 = u0
        self.sigma = sigma
        self.mu = mu
        self.rho = rho
        self.c_w = c_w
        self.aspect_ratio = aspect_ratio
        self.n_points = n_points

    @property
    def physical_ha(self):
        return calc_hartmann_number(self.B0, self.a, self.sigma, self.mu)

    def compute_profile(self, Ha=None, regime="conducting", c_w=None):
        """Compute centerline Hartmann-wall-normal velocity profile u(0, y) and
        exact Hunt/Shercliff rectangular-duct pressure gradient [MPa/m]."""
        if Ha is None:
            Ha = self.physical_ha
        cw_eff = 0.0 if regime in ("insulating", "shercliff") else (self.c_w if c_w is None else c_w)
        y = np.linspace(-1.0, 1.0, self.n_points)
        _, u_norm = calc_hunt_velocity_slice(
            Ha, c_w=cw_eff, aspect_ratio=self.aspect_ratio, axis="y", coords=y, fixed_coord=0.0
        )
        u_y = self.u0 * u_norm
        delta_H = calc_hartmann_boundary_layer(self.a, Ha)
        dp_dz = calc_mhd_pressure_drop(
            self.sigma,
            self.u0,
            self.B0,
            c_w=cw_eff,
            regime=regime,
            Ha=Ha,
            aspect_ratio=self.aspect_ratio,
        )
        return y, u_y, delta_H, dp_dz

    def compute_sidewall_profile(self, Ha=None, c_w=None):
        """Compute exact Hunt (1965) mid-plane (y=0) side-wall velocity profile u(x, 0)."""
        if Ha is None:
            Ha = self.physical_ha
        cw_eff = self.c_w if c_w is None else c_w
        x = np.linspace(-1.0, 1.0, self.n_points)
        _, u_norm = calc_hunt_velocity_slice(
            Ha, c_w=cw_eff, aspect_ratio=self.aspect_ratio, axis="x", coords=x, fixed_coord=0.0
        )
        return x, self.u0 * u_norm

    def run_sweep(self, ha_min=100.0, ha_max=35000.0, steps=200):
        ha_values = np.geomspace(ha_min, ha_max, steps)
        results = []

        for ha in ha_values:
            delta_H = calc_hartmann_boundary_layer(self.a, ha)
            delta_S = calc_sidewall_boundary_layer(self.a, ha)
            k_cond = calc_hunt_pressure_gradient_factor(ha, c_w=self.c_w, aspect_ratio=self.aspect_ratio)
            k_fci = calc_hunt_pressure_gradient_factor(ha, c_w=0.0045203, aspect_ratio=self.aspect_ratio)
            k_ins = calc_hunt_pressure_gradient_factor(ha, c_w=0.0, aspect_ratio=self.aspect_ratio)

            scale_mpa = self.sigma * self.u0 * (self.B0 ** 2) / 1.0e6
            dp_dz_cond = scale_mpa * k_cond
            dp_dz_fci = scale_mpa * k_fci
            dp_dz_ins = scale_mpa * k_ins
            dp_dz_plate = scale_mpa * (self.c_w / (1.0 + self.c_w))

            _, u_center = calc_hunt_velocity_slice(
                ha, c_w=self.c_w, aspect_ratio=self.aspect_ratio, axis="y",
                coords=np.array([0.0]), fixed_coord=0.0, n_terms=1000
            )
            results.append({
                "Hartmann_Number_Ha": round(float(ha), 2),
                "Boundary_Layer_Thickness_um": round(float(delta_H * 1e6), 4),
                "Sidewall_Layer_Thickness_mm": round(float(delta_S * 1e3), 4),
                "K_Hunt_Conducting_cw_0p01": round(float(k_cond), 8),
                "K_Hunt_FCI_cw_0p00452": round(float(k_fci), 8),
                "K_Shercliff_Insulating": round(float(k_ins), 8),
                "Pressure_Drop_Conducting_Hunt_MPa_m": round(float(dp_dz_cond), 6),
                "Pressure_Drop_FCI_Hunt_MPa_m": round(float(dp_dz_fci), 6),
                "Pressure_Drop_Insulating_Shercliff_MPa_m": round(float(dp_dz_ins), 6),
                "Pressure_Drop_ParallelPlate_Asymptote_MPa_m": round(float(dp_dz_plate), 6),
                "Core_Velocity_u_u0": round(float(u_center[0]), 6),
            })
        return pd.DataFrame(results)


def generate_artifacts(output_dir, figure_dir=None):
    """Write CSV/JSON data under output_dir. Diagnostic figure1 is written only if figure_dir is given."""
    os.makedirs(os.path.join(output_dir, "data"), exist_ok=True)

    solver = MHDSolver()
    ha_phys = solver.physical_ha
    re_phys = calc_reynolds_number(solver.rho, solver.u0, solver.a, solver.mu)
    n_phys = calc_interaction_parameter(ha_phys, re_phys)
    delta_H_phys = calc_hartmann_boundary_layer(solver.a, ha_phys)
    delta_S_phys = calc_sidewall_boundary_layer(solver.a, ha_phys)

    # 1. Generate exact Hunt/Shercliff sweep CSV
    df_sweep = solver.run_sweep(100.0, 35000.0, 200)
    csv_path = os.path.join(output_dir, "data", "raw_simulation_data.csv")
    df_sweep.to_csv(csv_path, index=False)

    # 2. Primary design point (Martelli et al. 2019 Table 1: Mogahed Eq. 9 + Stankus Eq. 3 + Hubberstey Eq. 16)
    dp_dz_conducting = calc_mhd_pressure_drop(
        solver.sigma, solver.u0, solver.B0, c_w=0.01, regime="conducting", Ha=ha_phys, aspect_ratio=solver.aspect_ratio
    )
    dp_dz_fci = calc_mhd_pressure_drop(
        solver.sigma, solver.u0, solver.B0, c_w=0.0045203, regime="conducting", Ha=ha_phys, aspect_ratio=solver.aspect_ratio
    )
    dp_dz_insulating = calc_mhd_pressure_drop(
        solver.sigma, solver.u0, solver.B0, c_w=0.0, regime="insulating", Ha=ha_phys, aspect_ratio=solver.aspect_ratio
    )
    dp_dz_parallel_plate = calc_mhd_pressure_drop(
        solver.sigma, solver.u0, solver.B0, c_w=0.01, regime="parallel_plate", Ha=ha_phys
    )

    # Schulz Eq. (8) experimental-viscosity sensitivity (same Martelli Table 1 rho & sigma)
    ha_schulz = calc_hartmann_number(solver.B0, solver.a, solver.sigma, MU_PB17LI_SCHULZ)
    re_schulz = calc_reynolds_number(solver.rho, solver.u0, solver.a, MU_PB17LI_SCHULZ)
    dp_cond_schulz = calc_mhd_pressure_drop(
        solver.sigma, solver.u0, solver.B0, c_w=0.01, regime="conducting", Ha=ha_schulz, aspect_ratio=solver.aspect_ratio
    )
    dp_ins_schulz = calc_mhd_pressure_drop(
        solver.sigma, solver.u0, solver.B0, c_w=0.0, regime="insulating", Ha=ha_schulz, aspect_ratio=solver.aspect_ratio
    )

    # Cross-repo shared_physical_constants.json v2.1.0 reference point (exact Hunt/Shercliff)
    ha_v21 = calc_hartmann_number(solver.B0, solver.a, SIGMA_PB17LI_SHARED_V21, MU_PB17LI_SHARED_V21)
    dp_cond_v21 = calc_mhd_pressure_drop(
        SIGMA_PB17LI_SHARED_V21, solver.u0, solver.B0, c_w=0.01, regime="conducting", Ha=ha_v21, aspect_ratio=1.0
    )
    dp_fci_v21 = calc_mhd_pressure_drop(
        SIGMA_PB17LI_SHARED_V21, solver.u0, solver.B0, c_w=0.0045203, regime="conducting", Ha=ha_v21, aspect_ratio=1.0
    )
    dp_ins_v21 = calc_mhd_pressure_drop(
        SIGMA_PB17LI_SHARED_V21, solver.u0, solver.B0, c_w=0.0, regime="insulating", Ha=ha_v21, aspect_ratio=1.0
    )

    benchmark_json = {
        "target_journal": "Fusion Engineering and Design",
        "publishing_model": "Traditional No-Fee Subscription Publishing Model",
        "author": "Jacob James Rasmussen",
        "orcid": "0009-0009-7084-6523",
        "property_reference": "Martelli, Venturini & Utili (2019), Fusion Eng. Des. 138, 183-195, doi:10.1016/j.fusengdes.2018.11.028",
        "pressure_drop_references": [
            "Hunt (1965), J. Fluid Mech. 21(4), 577-590, doi:10.1017/S0022112065000344",
            "Shercliff (1953), Math. Proc. Cambridge Philos. Soc. 49(1), 136-144, doi:10.1017/S0305004100028139",
            "Ni et al. (2007), J. Comput. Phys. 227(1), 205-228, doi:10.1016/j.jcp.2007.07.023",
            "Sloan & Smith (1966), Z. Angew. Math. Mech. 46(7), 439-443, doi:10.1002/zamm.19660460705",
            "Smolentsev, Moreau & Abdou (2008), Fusion Eng. Des. 83(5-6), 771-783, doi:10.1016/j.fusengdes.2008.07.023",
            "Smolentsev et al. (2010), Fusion Eng. Des. 85(7-9), 1196-1205, doi:10.1016/j.fusengdes.2010.02.038",
            "Smolentsev et al. (2018), Fusion Eng. Des. 135, 314-323, doi:10.1016/j.fusengdes.2017.06.017",
        ],
        "duct_geometry": {
            "half_channel_width_a_m": solver.a,
            "aspect_ratio_b_over_a": solver.aspect_ratio,
            "wall_configuration": "Hunt Case II: conducting Hartmann walls (c_w), insulating side walls (c_s = 0)",
        },
        "liquid_metal": "Pb-17Li",
        "reference_temperature_K": T_REF_K,
        "magnetic_field_B0_T": solver.B0,
        "bulk_velocity_u0_m_s": solver.u0,
        "wall_conductance_ratio_cw": solver.c_w,
        "fluid_density_kg_m3": round(float(solver.rho), 2),
        "electrical_conductivity_S_m": round(float(solver.sigma), 1),
        "dynamic_viscosity_Pa_s": round(float(solver.mu), 8),
        "viscosity_model": "Martelli et al. (2019) Table 1 / Eq. (9) (Mogahed et al. 1995, recommended)",
        "hartmann_number_Ha": round(float(ha_phys), 2),
        "hartmann_number_sensitivity_schulz_vs_mogahed_Ha": [round(float(ha_schulz), 2), round(float(ha_phys), 2)],
        "reynolds_number_Re": round(float(re_phys), 2),
        "interaction_parameter_N": round(float(n_phys), 2),
        "hartmann_boundary_layer_thickness_um": round(float(delta_H_phys * 1e6), 4),
        "sidewall_boundary_layer_thickness_mm": round(float(delta_S_phys * 1e3), 4),
        "mhd_pressure_drop_conducting_cw_0p01_MPa_m": round(float(dp_dz_conducting), 6),
        "mhd_pressure_drop_fci_cw_0p00452_MPa_m": round(float(dp_dz_fci), 6),
        "mhd_pressure_drop_insulating_Shercliff_MPa_m": round(float(dp_dz_insulating), 6),
        "mhd_pressure_drop_parallel_plate_limit_cw_0p01_MPa_m": round(float(dp_dz_parallel_plate), 6),
        "insulation_reduction_factor_conducting_to_insulating": round(float(dp_dz_conducting / dp_dz_insulating), 2),
        "schulz_eq8_viscosity_sensitivity": {
            "dynamic_viscosity_Pa_s": round(float(MU_PB17LI_SCHULZ), 8),
            "hartmann_number_Ha": round(float(ha_schulz), 2),
            "reynolds_number_Re": round(float(re_schulz), 2),
            "hartmann_boundary_layer_thickness_um": round(float(calc_hartmann_boundary_layer(solver.a, ha_schulz) * 1e6), 4),
            "mhd_pressure_drop_conducting_cw_0p01_MPa_m": round(float(dp_cond_schulz), 6),
            "mhd_pressure_drop_insulating_Shercliff_MPa_m": round(float(dp_ins_schulz), 6),
        },
        "shared_constants_v21_traceability_square_duct": {
            "note": "Exact Hunt (1965) / Shercliff (1953) square-duct solution evaluated at frozen shared_physical_constants.json v2.1.0 properties (rho=9300, sigma=1e6, mu=1.35e-3).",
            "hartmann_number_Ha": round(float(ha_v21), 2),
            "mhd_pressure_drop_conducting_cw_0p01_MPa_m": round(float(dp_cond_v21), 6),
            "mhd_pressure_drop_fci_cw_0p00452_MPa_m": round(float(dp_fci_v21), 6),
            "mhd_pressure_drop_insulating_Shercliff_MPa_m": round(float(dp_ins_v21), 6),
            "insulation_reduction_factor": round(float(dp_cond_v21 / dp_ins_v21), 2),
        },
    }
    json_path = os.path.join(output_dir, "data", "benchmark_summary.json")
    with open(json_path, "w", encoding="utf-8") as f:
        json.dump(benchmark_json, f, indent=4)

    # 3. Legacy diagnostic plot (opt-in only; committed figures come from scripts/generate_figures.py)
    if figure_dir is not None:
        _write_diagnostic_figure(solver, figure_dir, ha_phys, delta_H_phys)


def _write_diagnostic_figure(solver, figure_dir, ha_phys, delta_H_phys):
    """Legacy solver-side diagnostic plot (NOT the committed publication figures)."""
    os.makedirs(figure_dir, exist_ok=True)
    fig, ax1 = plt.subplots(figsize=(8, 5), dpi=300)
    y_phys, u_phys, _, _ = solver.compute_profile(ha_phys)
    y_500, u_500, _, _ = solver.compute_profile(500.0)
    y_50, u_50, _, _ = solver.compute_profile(50.0)

    ax1.plot(y_phys, u_phys, color='#1e3a8a', linewidth=2.2,
             label=rf'Physical Ha = {ha_phys:,.0f} ($delta_H = {delta_H_phys*1e6:.2f} mu$m)')
    ax1.plot(y_500, u_500, color='#0ea5e9', linestyle='--', linewidth=1.8,
             label=r'Low-Ha Benchmark Ha = 500 ($delta_H = 0.20$ mm)')
    ax1.plot(y_50, u_50, color='#64748b', linestyle=':', linewidth=1.5,
             label=r'Ha = 50 ($delta_H = 2.00$ mm)')

    ax1.set_title('Pb-17Li Hunt-II Centerline MHD Velocity Profiles ($B_0 = 10$ T, $a = 0.1$ m)', fontsize=12)
    ax1.set_xlabel('Normalized Channel Position $y/a$')
    ax1.set_ylabel('Normalized Velocity $u(0, y)/u_0$')
    ax1.grid(True, alpha=0.3)
    ax1.legend(loc='lower center')
    plt.tight_layout()

    fig.savefig(os.path.join(figure_dir, "figure1_300dpi.png"), dpi=300)
    fig.savefig(os.path.join(figure_dir, "figure1_vector.svg"))
    plt.close(fig)


def _resolve_figure_dir(write_figures, figure_dir, root_dir, parser):
    """Return the scratch directory for opt-in legacy diagnostic plots, or None.

    Committed figures/*_vector.svg are produced solely by scripts/generate_figures.py;
    writing into the committed figures/ directory is refused.
    """
    if not write_figures:
        if figure_dir is not None:
            parser.error('--figure-dir requires --write-figures')
        return None
    committed = os.path.realpath(os.path.join(root_dir, 'figures'))
    out = os.path.realpath(figure_dir or os.path.join(root_dir, 'scratch', 'solver_figures'))
    if os.path.commonpath([out, committed]) == committed:
        parser.error('refusing to write into committed figures/; use scripts/generate_figures.py')
    return out


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Paper IV MHD solver (writes CSV/JSON data only by default).")
    parser.add_argument('output_dir', nargs='?', default=None,
                        help='directory under which data/ CSV & JSON are written (default: repository root)')
    parser.add_argument('--write-figures', action='store_true',
                        help='also write the legacy diagnostic plot to a scratch directory (never figures/)')
    parser.add_argument('--figure-dir', default=None,
                        help='scratch directory for --write-figures (default: scratch/solver_figures)')
    args = parser.parse_args()
    repo_root = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
    out_dir = args.output_dir if args.output_dir is not None else repo_root
    fig_out = _resolve_figure_dir(args.write_figures, args.figure_dir, repo_root, parser)
    generate_artifacts(out_dir, figure_dir=fig_out)
    print(f"Generated Paper IV MHD data artifacts in {out_dir}")
    if fig_out is not None:
        print(f"Legacy diagnostic plot written to {fig_out} (committed figures: scripts/generate_figures.py).")
