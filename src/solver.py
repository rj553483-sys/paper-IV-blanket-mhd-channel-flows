"""
Numerical solver for Shercliff-Hartmann MHD velocity profiles
and boundary layer visualization in liquid metal divertor channels (Pb-17Li).

Updated for peer-reviewed physical self-consistency:
- Exact physical Hartmann number Ha = B0 * a * sqrt(sigma / mu) = 25,000-31,623
  (27,216.55 at Martelli et al. 2019 viscosity mu = 1.35e-3 Pa.s at 723 K),
  yielding delta_H = 3.67 um (range 3.16-4.00 um), replacing the 50-63x understated Ha = 500.
- Self-consistent dP/dz reporting both conducting-wall (c_w = 0.01 -> 0.9901 MPa/m),
  FCI-mitigated conducting-wall (c_w_eff = 0.00452 -> 0.4500 MPa/m), and
  insulating-wall Shercliff (c_w = 0 -> 0.00367 MPa/m) regimes per Smolentsev et al. (2010, 2018).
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
        MU_PB17LI_MARTELLI,
        RHO_PB17LI_REF,
        SIGMA_PB17LI_REF,
        calc_hartmann_number,
        calc_hartmann_boundary_layer,
        calc_reynolds_number,
        calc_interaction_parameter,
        calc_mhd_pressure_drop,
    )
except ImportError:
    from utils import (
        MU_PB17LI_MARTELLI,
        RHO_PB17LI_REF,
        SIGMA_PB17LI_REF,
        calc_hartmann_number,
        calc_hartmann_boundary_layer,
        calc_reynolds_number,
        calc_interaction_parameter,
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
        n_points=500,
    ):
        self.a = a
        self.B0 = B0
        self.u0 = u0
        self.sigma = sigma
        self.mu = mu
        self.rho = rho
        self.c_w = c_w
        self.n_points = n_points

    @property
    def physical_ha(self):
        return calc_hartmann_number(self.B0, self.a, self.sigma, self.mu)

    def compute_profile(self, Ha=None, regime="conducting"):
        if Ha is None:
            Ha = self.physical_ha
        y = np.linspace(-1.0, 1.0, self.n_points)

        # Numerically stable Hartmann profile (avoids cosh overflow for Ha >= 50)
        if Ha < 50:
            factor = 1.0 - (np.cosh(Ha * y) / np.cosh(Ha))
        else:
            factor = 1.0 - np.exp(-Ha * (1.0 - np.abs(y)))

        trapz_func = getattr(np, 'trapezoid', getattr(np, 'trapz', None))
        mean_val = trapz_func(factor, y) / 2.0
        u_y = self.u0 * (factor / mean_val) if mean_val > 0 else factor
        delta_H = calc_hartmann_boundary_layer(self.a, Ha)  # [m]
        dp_dz = calc_mhd_pressure_drop(
            self.sigma, self.u0, self.B0, c_w=self.c_w, regime=regime, Ha=Ha
        )
        return y, u_y, delta_H, dp_dz

    def run_sweep(self, ha_min=100.0, ha_max=32000.0, steps=500):
        ha_values = np.geomspace(ha_min, ha_max, steps)
        results = []

        for ha in ha_values:
            y, u_y, delta_H, dp_dz_cond = self.compute_profile(ha, regime="conducting")
            dp_dz_ins = calc_mhd_pressure_drop(
                self.sigma, self.u0, self.B0, c_w=0.0, regime="insulating", Ha=ha
            )
            u_core = u_y[len(u_y) // 2]
            results.append({
                "Hartmann_Number_Ha": round(float(ha), 2),
                "Boundary_Layer_Thickness_um": round(float(delta_H * 1e6), 4),
                "Boundary_Layer_Thickness_mm": round(float(delta_H * 1e3), 6),
                "Pressure_Drop_Conducting_MPa_m": round(float(dp_dz_cond), 4),
                "Pressure_Drop_Insulating_MPa_m": round(float(dp_dz_ins), 6),
                "Core_Velocity_u_u0": round(float(u_core), 6),
            })
        return pd.DataFrame(results)


def generate_artifacts(output_dir, figure_dir=None):
    """Write CSV/JSON data under output_dir. Diagnostic figure1 is written only if figure_dir is given."""
    os.makedirs(os.path.join(output_dir, "data"), exist_ok=True)

    solver = MHDSolver()
    ha_phys = solver.physical_ha
    re_phys = calc_reynolds_number(solver.rho, solver.u0, solver.a, solver.mu)
    n_phys = calc_interaction_parameter(ha_phys, re_phys)

    # 1. Generate Sweep CSV spanning low-Ha benchmark to exact fusion blanket Ha ~ 3.2e4
    df_sweep = solver.run_sweep(100.0, 32000.0, 500)
    csv_path = os.path.join(output_dir, "data", "raw_simulation_data.csv")
    df_sweep.to_csv(csv_path, index=False)

    # 2. Self-consistent Benchmark Summary JSON at physical Ha
    _, _, delta_H_phys, dp_dz_conducting = solver.compute_profile(ha_phys, regime="conducting")
    dp_dz_fci = calc_mhd_pressure_drop(
        solver.sigma, solver.u0, solver.B0, c_w=0.0045203, regime="conducting"
    )
    dp_dz_insulating = calc_mhd_pressure_drop(
        solver.sigma, solver.u0, solver.B0, c_w=0.0, regime="insulating", Ha=ha_phys
    )

    benchmark_json = {
        "target_journal": "Fusion Engineering and Design",
        "publishing_model": "Traditional No-Fee Subscription Publishing Model",
        "author": "Jacob James Rasmussen",
        "orcid": "0009-0009-7084-6523",
        "viscosity_reference": "Martelli et al. (2019), Fusion Eng. Des. 138, 183, doi:10.1016/j.fusengdes.2018.11.028",
        "pressure_drop_reference": "Smolentsev et al. (2010, Fusion Eng. Des. 85, 1107; 2018, Fusion Eng. Des. 135, 314)",
        "hartmann_number_Ha": round(float(ha_phys), 2),
        "hartmann_number_range_Ha": [25000.0, 31622.78],
        "reynolds_number_Re": round(float(re_phys), 2),
        "interaction_parameter_N": round(float(n_phys), 2),
        "half_channel_width_a_m": solver.a,
        "magnetic_field_B0_T": solver.B0,
        "hartmann_boundary_layer_thickness_um": round(float(delta_H_phys * 1e6), 4),
        "hartmann_boundary_layer_thickness_mm": round(float(delta_H_phys * 1e3), 6),
        "mhd_pressure_drop_conducting_cw_0p01_MPa_m": round(float(dp_dz_conducting), 4),
        "mhd_pressure_drop_fci_cw_0p00452_MPa_m": round(float(dp_dz_fci), 4),
        "mhd_pressure_drop_insulating_Shercliff_MPa_m": round(float(dp_dz_insulating), 6),
        "wall_conductance_ratio_cw": solver.c_w,
        "bulk_velocity_u0_m_s": solver.u0,
        "liquid_metal": "Pb-17Li",
        "reference_temperature_K": 723.15,
        "fluid_density_kg_m3": solver.rho,
        "electrical_conductivity_S_m": solver.sigma,
        "dynamic_viscosity_Pa_s": solver.mu,
    }
    json_path = os.path.join(output_dir, "data", "benchmark_summary.json")
    with open(json_path, "w") as f:
        json.dump(benchmark_json, f, indent=4)

    # 3. Legacy diagnostic plot (opt-in only; committed figures come from scripts/generate_figures.py)
    if figure_dir is not None:
        _write_diagnostic_figure(solver, figure_dir, ha_phys, delta_H_phys)


def _write_diagnostic_figure(solver, figure_dir, ha_phys, delta_H_phys):
    """Legacy solver-side diagnostic plot (NOT the committed publication figures)."""
    os.makedirs(figure_dir, exist_ok=True)
    # 3. Generate Visual Plot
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

    ax1.set_title('Pb-17Li Hartmann MHD Velocity Profiles ($B_0 = 10$ T, $a = 0.1$ m)', fontsize=12)
    ax1.set_xlabel('Normalized Channel Position $y/a$')
    ax1.set_ylabel('Normalized Velocity $u(y)/u_0$')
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
