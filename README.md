# Paper IV — Exact Hunt-Shercliff Magnetohydrodynamic Duct Flow and Pressure-Drop Mitigation in Pb-17Li Fusion Blanket Channels

<!-- SCOPE-BOX-START -->
> **Scope & Limitations (v2.4.1 — 2D Fully Developed MHD Screening & Benchmark):**
> - **Claim tested:** Whether a sparse 2D finite-difference MHD solver reproduces exact Hunt (1965) Case II scaling up to ARC-class Hartmann numbers ($Ha = 31{,}766.1$) and bounds pressure-drop penalties from cracked SiC FCIs and toroidal field gradients.
> - **Not proven:** 3D entrance/exit effects, axial crack leakage currents, finite wall thickness, magnetoconvection/buoyancy, or turbulent MHD transition.
> - **What would falsify it:** A 3D full-vessel MHD simulation or liquid-metal loop experiment at reactor $Ha$ showing axial 3D current closure invalidating the 2D cracked-FCI penalty envelope ($1.01\text{--}1.66\times$).
<!-- SCOPE-BOX-END -->

![Target Journal](https://img.shields.io/badge/Target%20Journal-Fusion%20Engineering%20%26%20Design-1d4ed8)
![Tests](https://img.shields.io/badge/pytest-29%2F29%20passing-0f766e)
![Hartmann](https://img.shields.io/badge/Exact%20Ha-31%2C766.1%20%40%2010%20T-b91c1c)
![ORCID](https://img.shields.io/badge/ORCID-0009--0009--7084--6523-475569)
[![CI](https://github.com/rj553483-sys/paper-IV-blanket-mhd-channel-flows/actions/workflows/python-test.yml/badge.svg)](https://github.com/rj553483-sys/paper-IV-blanket-mhd-channel-flows/actions/workflows/python-test.yml)
[![DOI](https://zenodo.org/badge/DOI/10.5281/zenodo.25610737.svg)](https://doi.org/10.5281/zenodo.25610737) | Concept DOI: [`10.5281/zenodo.25610737`](https://doi.org/10.5281/zenodo.25610737)

**Author:** Jacob J. Rasmussen (ORCID: `0009-0009-7084-6523`)
**Affiliation:** Jacob J. Rasmussen — Independent Researcher, Wisconsin, USA

> [!NOTE]
> **Scope & Status:** Tier 2 — Exact Analytical 2D Rectangular-Duct MHD Solver (Paper IV, Pb-17Li breeding-blanket channels). **Validity boundary:** Steady, laminar, fully developed Hunt (1965) Case II (conducting Hartmann walls $c_w$, insulating side walls) and Shercliff (1953) ($c_w = 0$) rectangular-duct Fourier series solutions in uniform transverse magnetic fields. It is **not** a 3D MHD CFD simulation and excludes 3D fringing-field/manifold losses and buoyancy-driven mixed convection. A coupled 2D sparse finite-difference PDE extension independently verifies the analytical series up to Ha = 31,766.1 and adds a cracked SiC FCI wall-conductance (slot-leakage) sweep and a local Cartesian toroidal field-gradient sweep; finite-depth 3D crack or pressure-equalization slot geometry remains outside the model.
> **Licensing:** source code, tests and build scripts are released under the **MIT License** (`LICENSE`); manuscript prose, tables and figures are licensed under **CC BY 4.0** unless stated otherwise.
> **Shared constants:** `data/shared_physical_constants.json` (schema v2.1.0) is mirrored byte-identically across the six fusion repositories and validated by `src/constants_loader.py`. The active Paper IV physics solver uses primary-source **Martelli et al. (2019) Table 1** Pb-17Li correlations while retaining frozen v2.1.0 mirror traceability.
---

## Executive Summary
This repository implements an exact analytical **Hunt (1965) Case II & Shercliff (1953) rectangular-duct MHD solver** for **Pb-17Li breeding-blanket channels** (**Paper IV**). Anchored directly to the primary-source **Martelli, Venturini & Utili (2019) Table 1** Pb-17Li property correlations at $T = 723.15\text{ K}$ ($\rho = 9{,}659.4\text{ kg/m}^3$, $\sigma = 8.312\times 10^5\text{ S/m}$, $\mu_{\text{Mogahed}} = 8.237\times 10^{-4}\text{ Pa}\cdot\text{s}$), it computes the exact reactor Hartmann number **$\mathrm{Ha} = 31{,}766.1$** ($\delta_H = 3.148\ \mu\text{m}$, $\delta_S = 0.561\text{ mm}$, $\mathrm{Re} = 1.173\times 10^6$, $N = 860.5$; and $\mathrm{Ha} = 25{,}323.6$ under the Schulz Eq. 8 experimental viscosity) at $B_0 = 10\text{ T}, a = 0.1\text{ m}, b/a = 1, u_0 = 1.0\text{ m/s}$. Every pressure gradient is evaluated from the converged rectangular-duct Fourier series ($<10^{-6}$ relative error) and verified within $<0.1\%$ against 24 independent square-duct benchmarks.

## Governing Equations
$$\mathrm{Ha} = B_0 a\sqrt{\frac{\sigma}{\mu}}, \qquad \delta_H = \frac{a}{\mathrm{Ha}}, \qquad \delta_S = \frac{a}{\sqrt{\mathrm{Ha}}}, \qquad N = \frac{\mathrm{Ha}^2}{\mathrm{Re}}$$
$$\rho(T) = 10520.35 - 1.19051\,T\ [\text{kg/m}^3], \qquad \rho_{\text{el}}(T) = 103.33\times 10^{-8} - 6.750\times 10^{-11}T + 4.180\times 10^{-13}T^2\ [\Omega\cdot\text{m}]$$
$$\mu_{\text{Mogahed}}(T) = 0.0061091 - 2.2574\times 10^{-5}T + 3.766\times 10^{-8}T^2 - 2.2887\times 10^{-11}T^3\ [\text{Pa}\cdot\text{s}]$$
$$K = \frac{-dP/dz}{\sigma u_0 B_0^2} = \frac{1}{\mathrm{Ha}^2 \tilde{Q}}, \qquad \tilde{Q} = \sum_{k=0}^{\infty} \frac{2}{l^2 \alpha_k^4}\left[1 - \frac{P_2\frac{\tanh r_1}{r_1} + P_1\frac{\tanh r_2}{r_2}}{P_1 + P_2}\right], \qquad P_j = \tanh r_j + c_w r_j$$
where $l = b/a$, $\alpha_k = (2k+1)\pi/(2l)$, $r_{1,k} = \frac{1}{2}(\sqrt{\mathrm{Ha}^2 + 4\alpha_k^2} + \mathrm{Ha})$, and $r_{2,k} = \alpha_k^2 / r_{1,k}$.

## Verified Benchmark Table (`data/benchmark_summary.json`, Square Duct $b/a = 1$)
| MHD Wall Regime / Property Basis | Conductance $c_w$ | Exact $\mathrm{Ha}$ | $\delta_H$ ($\mu$m) | $|dP/dz|$ (MPa/m) | Reference |
|---|---:|---:|---:|---:|---|
| **Hunt Square Duct (Conducting Wall)** | 0.01000 | 31,766.11 | 3.1480 | **0.5411** | Hunt (1965) Case II |
| **Hunt Square Duct (SiC FCI Wall)** | 0.00452 | 31,766.11 | 3.1480 | **0.3043** | Hunt (1965) / DCLL |
| **Shercliff Square Duct (Insulating)** | 0.00000 | 31,766.11 | 3.1480 | **0.002629** | Shercliff (1953) |
| Parallel-Plate Limit ($b/a \to \infty$) | 0.01000 | 31,766.11 | 3.1480 | 0.8230 | Wide-Channel Asymptote |
| Schulz Eq. (8) Viscosity Sensitivity | 0.01000 | 25,323.64 | 3.9489 | 0.5625 | Martelli (2019) Eq. 8 |
| Frozen v2.1.0 Mirror ($\sigma=1$ MS/m, $\mu=1.35$ mPa$\cdot$s) | 0.01000 | 27,216.55 | 3.6742 | 0.6686 | Hunt (1965) Square Duct |

## Cross-Repository Note: Operating Point vs. the Cross-Domain Suite (Phase 3)

This repository and Phase 3 of [`fusion-cross-domain-simulation-suite`](https://github.com/rj553483-sys/fusion-cross-domain-simulation-suite) report different Hartmann numbers and pressure gradients because they evaluate different operating points, Pb-17Li property sets, and pressure-drop models. Neither result supersedes the other.

| | This repository (Paper IV benchmark) | Suite Phase 3 (coupled ARC baseline) |
|---|---|---|
| Toroidal field $B_0$ | $10\text{ T}$ | $9.2\text{ T}$ (ARC Table 1, Sorbom et al. 2015) |
| Pb-17Li temperature | $723.15\text{ K}$ | $702.8\text{ K}$ (coupled blanket energy balance) |
| Property basis | Martelli et al. (2019) Table 1: $\sigma = 8.312\times 10^5\text{ S/m}$, $\mu = 8.237\times 10^{-4}\text{ Pa}\cdot\text{s}$ | Suite correlations anchored at $\sigma(723\text{ K}) = 1.0\times 10^6\text{ S/m}$, $\mu(723\text{ K}) = 1.35\times 10^{-3}\text{ Pa}\cdot\text{s}$: $\sigma = 1.0081\times 10^6\text{ S/m}$, $\mu = 1.429\times 10^{-3}\text{ Pa}\cdot\text{s}$ |
| Wall conductance ratios $c_w$ (conducting / SiC FCI / insulating) | $0.01$ / $0.00452$ / $0$ | $0.01$ / $0.0045203$ / $0$ |
| Pressure-drop model | Exact Hunt (1965) Case II square-duct Fourier series ($b/a = 1$, insulating side walls); Shercliff (1953) series for the insulating duct | Conducting-wall and FCI: $dP/dz = \sigma u_0 B_0^2 c_w/(1+c_w)$ (the Hunt infinite-parallel-plate limit); insulating: $dP/dz = \sigma u_0 B_0^2/\mathrm{Ha}$ |
| $\mathrm{Ha} = B_0 a\sqrt{\sigma/\mu}$ ($a = 0.1\text{ m}$) | $31{,}766.1$ | $24{,}436.3$ |
| Conducting-wall $|dP/dz|$ | $0.5411\text{ MPa/m}$ | $0.8448\text{ MPa/m}$ |
| FCI $|dP/dz|$ | $0.3043\text{ MPa/m}$ | $0.3840\text{ MPa/m}$ |
| Insulating $|dP/dz|$ | $0.002629\text{ MPa/m}$ | $0.00349\text{ MPa/m}$ |

For reference, evaluating this repository's Hunt solver with Martelli (2019) properties at the suite operating point ($B_0 = 9.2\text{ T}$, $702.8\text{ K}$) gives $\mathrm{Ha} = 28{,}075.2$ and $|dP/dz| = 0.4722\text{ MPa/m}$.

## Publication Figures
![Figure 1: Hartmann Boundary Layer Collapse and Exact Hunt/Shercliff Square-Duct Pressure Gradients](figures/figure1_vector.svg)
![Figure 2: Hartmann Number and Stuart Interaction Parameter Scaling](figures/figure2_vector.svg)
![Figure 3: 2D PDE Hunt Benchmark and Grid Convergence up to Ha = 31,766.1](figures/fig1_hunt_benchmark_gci.png)
![Figure 4: Cracked SiC FCI Wall-Conductance Leakage](figures/fig2_fci_defect_leakage.png)
![Figure 5: Local Cartesian Toroidal Field-Gradient Weak-Field Channeling](figures/fig3_field_gradient_asymmetry.png)

## Reproduction & Verification
```bash
pip install -r requirements.txt
pip install -e . --no-deps           # editable install of the src/ package (pyproject.toml)
python -m src.constants_loader        # shared-constants schema + mirror consistency report
python -m pytest -v                   # 29/29 automated unit & peer-benchmark tests
python3 src/solver.py                 # Regenerate MHD benchmark CSV & JSON (figures untouched)
python3 scripts/generate_figures.py   # Regenerate deterministic 300-DPI PNG & vector SVG figures
pip install weasyprint                # PDF build dependency
python3 scripts/build_docs.py         # Rebuild journal-grade docs/*.pdf deliverables
```

## Artifact Inventory
- `data/shared_physical_constants.json` — Shared physical constants (schema v2.1.0), mirrored byte-identically across all six fusion repositories.
- `src/utils.py`, `src/solver.py` — Exact Hunt (1965) / Shercliff (1953) rectangular-duct Fourier series solver & Martelli et al. (2019) Table 1 Pb-17Li property correlations.
- `scripts/generate_figures.py` — Single deterministic publication figure generator (`svg.hashsalt` + stripped metadata).
- `scripts/build_docs.py` — WeasyPrint builder for `docs/*.pdf` deliverables.
- `data/peer_benchmarks.json`, `tests/test_peer_benchmarks.py` — 24 square-duct Shercliff/Hunt reference benchmarks and Martelli (2019) property checks (all passing within $<0.1\%$).
- `tests/test_mhd.py`, `tests/test_2d_pde_verification.py`, `tests/test_shared_constants.py`, `tests/test_solver_figure_decoupling.py` — Analytical, 2D PDE, schema, and figure-decoupling verification suites (29/29 passing).
- `figures/figure{1,2}_vector.svg`, `figures/fig{1_hunt_benchmark_gci,2_fci_defect_leakage,3_field_gradient_asymmetry}.png` — Committed vector and 300-DPI 2D PDE verification figures.
- `data/hunt_benchmark_gci.csv`, `data/fci_defect_sweep.csv`, `data/fci_defect_grid_sensitivity.csv`, `data/field_gradient_sweep.csv` — Verified 2D MHD PDE benchmark, FCI defect, grid-sensitivity, and field-gradient datasets.
- `pyproject.toml`, `.gitignore` — Packaging metadata and binary-artifact policy.

## Key References
- Shercliff, J. A. (1953), *Math. Proc. Cambridge Philos. Soc.* 49(1), 136–144 — doi:10.1017/S0305004100028139
- Hunt, J. C. R. (1965), *J. Fluid Mech.* 21(4), 577–590 — doi:10.1017/S0022112065000344
- Sloan, D. M., & Smith, P. (1966), *Z. Angew. Math. Mech. (ZAMM)* 46(7), 439–443 — doi:10.1002/zamm.19660460705
- Ni, M.-J., Munipalli, R., Huang, P., Morley, N. B., & Abdou, M. A. (2007), *J. Comput. Phys.* 227(1), 205–228 — doi:10.1016/j.jcp.2007.07.023
- Smolentsev, S., Moreau, R., & Abdou, M. (2008), *Fusion Eng. Des.* 83(5–6), 771–783 — doi:10.1016/j.fusengdes.2008.07.023
- Smolentsev, S., Moreau, R., Bühler, L., & Mistrangelo, C. (2010), *Fusion Eng. Des.* 85(7–9), 1196–1205 — doi:10.1016/j.fusengdes.2010.02.038
- Smolentsev, S., Rhodes, T., Pulugundla, G., et al. (2018), *Fusion Eng. Des.* 135, 314–323 — doi:10.1016/j.fusengdes.2017.06.017
- Martelli, D., Venturini, A., & Utili, M. (2019), *Fusion Eng. Des.* 138, 183–195 — doi:10.1016/j.fusengdes.2018.11.028

## Artifact Policy & Licensing
- **Generated binaries:** compiled `docs/*.pdf` deliverables and 300-DPI `figures/*_300dpi.png` figures are intentionally not tracked in git (see `.gitignore`).
- **Licensing:** MIT for code (`LICENSE`); CC BY 4.0 for manuscript prose, tables and figures.
- **Citation:** see `CITATION.cff` (ORCID `0009-0009-7084-6523`).
