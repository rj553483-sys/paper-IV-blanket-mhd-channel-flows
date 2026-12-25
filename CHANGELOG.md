# Changelog

## v2.4.0 — 2026-12-24 (Independent 2D MHD PDE Verification, Cracked SiC FCI & Toroidal Field-Gradient Extensions)

### Added
- **Coupled 2D Sparse Finite-Difference MHD PDE Solver (`src/mhd_2d_pde_solver.py`, `src/grid_utils.py`):** Independently verifies steady, laminar, fully developed, inductionless MHD square-duct flow on boundary-layer-clustered grids (161²–321²) across 54 `(Ha, c_w)` pairs up to Paper IV's exact reactor operating points: `Ha = 31,766.1` (Mogahed Eq. 9), `Ha = 25,323.6` (Schulz Eq. 8), and `Ha = 24,436.3` (companion Suite Phase 3 ARC), including Paper IV's SiC FCI wall conductance `c_w = 0.00452`.
- **Verified Production Datasets & 300-DPI Figures (`scripts/run_2d_pde_verification.py`):**
  - `data/hunt_benchmark_gci.csv` & `figures/fig1_hunt_benchmark_gci.png`: 321² relative errors `≤ 3.19e-5` (insulating) and `≤ 2.00e-3` (conducting), with Celik et al. (2008) GCI evaluated without `abs()` masking of negative arguments (non-asymptotic rows explicitly flagged) and side-layer-clustered exact analytical jet peaks.
  - `data/fci_defect_sweep.csv`, `data/fci_defect_grid_sensitivity.csv` & `figures/fig2_fci_defect_leakage.png`: Cracked SiC FCI wall-conductance sweep for both Paper IV's actual `c_w,base = 0.00452` baseline (`K_defect/K_intact = 1.010–1.657`, `8.0×–9.8×` below uniform `c_w = 0.50`) and idealized `1e-4` reference, with grid-converged `K_ratio` (`≤ 0.12%` spread) and centerline wall induced field `|b_top(z = 0)|` (`≤ 0.27%` spread) replacing the singular corner-sensitive metric.
  - `data/field_gradient_sweep.csv` & `figures/fig3_field_gradient_asymmetry.png`: Local Cartesian toroidal field-gradient sweep `B0(z) = B0(1 + alpha z)` (`alpha ∈ [0, 0.25]`) documenting weak-field channeling (`K(alpha)/K(0) = 0.981–0.983` insulating, `0.922–0.934` conducting, persisting under RMS-field normalization and matching 1D local-column theory) and side-layer jet asymmetry (up to `1.72×`).
- **Automated Verification (`tests/test_2d_pde_verification.py`):** Expanded the `pytest` suite from 21 to 29 passing checks.
- **Manuscript Integration (`scripts/build_docs.py`):** Added Section 4 (Independent 2D MHD PDE Verification & Parametric Extensions), Table 2, Figures 3–5, and Celik et al. (2008) reference; rebuilt `docs/Main_Manuscript.pdf` and companion PDF deliverables.

### Pre-Publication Polish (final audit fixes)
- **Page 8 table header:** `th code` now uses a transparent background and inherited color, with the repository names kept on one line, so `paper-IV-blanket-mhd-channel-flows` and `fusion-cross-domain-simulation-suite` are readable on the dark header.
- **Numerical wording:** abstract observed-order range corrected to `p_K ≈ 1.95–2.03`; abstract and Highlights now state the parallel-plate overestimate as `52.1%` at the design point (0.8230 vs. 0.5411 MPa/m); Section 4.1 describes the `δ_H/8` and `δ_S/24` wall-spacing targets and the resulting 14–18 / 36–72 nodes at `n = 321`.
- **References:** added Sorbom et al. (2015), *Fusion Engineering and Design*, 100, 378–405, doi:10.1016/j.fusengdes.2015.07.008.
- **Figures and layout:** moved the Figure 4 (file `figures/fig2_fci_defect_leakage.png`) top-right legend to the upper center so it no longer covers the `b_top(z)` curves; typeset Equation (5) as math; kept Equations (2) and (4) from breaking inside a term; added numbered captions for Tables 1–3; left-aligned the Supplementary S2 file-path paragraph.
- **Metadata:** `src/__init__.py` version set to 2.4.0; README pytest badge and reproduction comment set to 29/29; README scope note and figure gallery updated for the 2D PDE, cracked-FCI, and field-gradient figures; cover letter uses "my" for the solo author.

## Unreleased — 2026-12-24 (cross-repo MHD operating-point note)

- README: added a cross-repository note explaining why this Paper IV benchmark (`B0 = 10 T`, `723.15 K`, Martelli 2019 Table 1 Pb-17Li properties, exact Hunt square duct: `Ha = 31,766.1`, `dP/dz = 0.5411 MPa/m`) differs from Phase 3 of `fusion-cross-domain-simulation-suite` (`B0 = 9.2 T`, `T = 702.8 K`, suite property anchors, conducting-wall correlation: `Ha = 24,436.3`, `dP/dz = 0.8448 MPa/m`). Solver and data unchanged.

## v2.3.0 — 2026-12-24 (Exact Hunt/Shercliff Rectangular-Duct Solver & Martelli 2019 Reconciliation)

### Fixed
- **Exact Hunt (1965) & Shercliff (1953) Rectangular-Duct Fourier Series:** Replaced the infinite-parallel-plate conducting-wall correlation $K = c_w / (1 + c_w)$ (which overestimated square-duct pressure drop by ~48%, e.g. $0.9901$ vs $0.6686\text{ MPa/m}$ at $\mathrm{Ha} = 27{,}216.6$) with the exact analytical Hunt (1965) Case II and Shercliff (1953) rectangular-duct Fourier series ($\mathrm{Ha}$, $c_w$, aspect ratio $b/a$), verified to converge to $<10^{-6}$ relative error and matching all 24 independent square-duct benchmarks within $<0.1\%$.
- **Exact 2D Hunt Velocity Slices:** Added `calc_hunt_velocity_slice` and `MHDSolver.compute_sidewall_profile` capturing wall-conductance-dependent M-shaped Hunt side-wall jets ($c_w > 0$) and Hartmann boundary layers without overflow.
- **Martelli et al. (2019) Primary-Source Property Reconciliation:** Replaced the misattributed `1.87e-4 * exp(1430/T)` viscosity fit and fixed `9300 kg/m^3` / `1.0e6 S/m` constants with exact Table 1 equations from Martelli, Venturini & Utili (2019, doi:10.1016/j.fusengdes.2018.11.028): Stankus Eq. (3) density, Hubberstey Eq. (16) electrical resistivity/conductivity, and Mogahed Eq. (9) recommended viscosity (plus Schulz Eq. 8 experimental viscosity sensitivity). Preserved byte-identical `data/shared_physical_constants.json` (schema v2.1.0) compliance.
- **Citation & Docstring Corrections:** Removed the erroneous DOI `10.1016/j.fusengdes.2010.02.011` (which resolved to Fujiki et al. 2010); corrected Smolentsev et al. (2008, 2010, 2018) years, titles, page ranges, and DOIs; added verified Hunt (1965), Sloan & Smith (1966), and Ni et al. (2007) citations; corrected `src/` docstrings from "divertor" to "breeding-blanket" channels.

### Regenerated
- Regenerated `data/raw_simulation_data.csv`, `data/benchmark_summary.json`, and deterministic `figures/figure{1,2}_vector.svg` via `scripts/generate_figures.py` (keeping `src/solver.py` decoupled from committed figures).
- Expanded `tests/test_mhd.py` and `tests/test_peer_benchmarks.py` (21/21 passing).

## Peer-Reviewed Benchmark Fixtures - 2026-12-24

- Added data/peer_benchmarks.json: 24 square-duct Shercliff/Hunt series reference values (Ha = 20-27,216.6; c_w = 0, 0.0045203, 0.01, 0.05) with verified DOIs (Shercliff 1953, Hunt 1965, Sloan & Smith 1966, Ni et al. 2007), Martelli et al. (2019) Pb-17Li viscosity/density correlation values, and a citation audit.
- Added tests/test_peer_benchmarks.py (6 tests; suite 14 -> 20). Tests pin the documented comparison: insulating limit agrees within 1 %; conducting-wall correlation exceeds the square-duct series by ~48 % (c_w = 0.01) and ~21 % (FCI).
- README test badge/count updated to 20/20. No solver code or solver output was changed.

## Repository Metadata Polish - 2026-12-24

- Added live GitHub Actions CI badge to `README.md`.
- Synchronized `CITATION.cff` (author Jacob James Rasmussen, ORCID 0009-0009-7084-6523).
- Added `.zenodo.json` deposition metadata (used by Zenodo for any future archived release).

## Deterministic SVG Output — 2026-12-24 (Final Compliance Cleanup)

- **`scripts/generate_figures.py`**: set `matplotlib.rcParams['svg.hashsalt'] = 'paper-IV-blanket-mhd-channel-flows'` so Matplotlib's internal SVG element IDs are stable across runs, and passed `metadata={"Date": None, "Creator": None}` to every `.svg` `savefig(...)` call so the generation timestamp and Matplotlib creator string are omitted.
- Regenerated the 2 committed `figures/*_vector.svg` file(s). Two consecutive runs produce byte-identical SVGs (identical SHA-256). Compared with the previous committed SVGs, the drawing content is unchanged after normalizing the Matplotlib timestamp/creator metadata and internal element IDs.
- No solver, physics, or numerical result was changed.

## Figure-Source Decoupling — 2026-12-24

### Changed
- **`src/solver.py` no longer writes figures by default.** Previously, running `python src/solver.py` / `python -m src.solver` (including the CI "Run solver verification" step) silently overwrote the committed `figures/*_vector.svg` with legacy solver-side plots of different dimensions and styling. The default solver run now only computes and writes the `data/` CSV/JSON outputs; its numerical results are unchanged.
- The legacy solver-side plotting code is retained but opt-in only: `python -m src.solver --write-figures [--figure-dir DIR]` writes diagnostic plots to a scratch directory (default `scratch/solver_figures/`, now git-ignored) and refuses to write into the committed `figures/` directory.
- **`scripts/generate_figures.py` is the single deterministic builder of the committed `figures/*_vector.svg`** (it uses the same verified physics functions in `src/utils.py` as the solver).

### Added
- **`tests/test_solver_figure_decoupling.py`**: runs `python -m src.solver` and `python src/solver.py` and asserts every committed `figures/*.svg` is byte-for-byte unchanged; also checks that `--figure-dir figures/` is refused and that opt-in diagnostic plots go only to the scratch directory.

## Compliance Pass — 2026-12-24 (GitHub Repository Compliance Checklist)

### Added
- **Scope & Status banner** near the top of `README.md` (tier classification, explicit 0D/1D screening vs. 3D FEM/CFD/MHD validity boundary, MIT code vs. CC BY 4.0 prose/figures licensing note).
- **`pyproject.toml`** (setuptools, `requires-python = ">=3.10"`, CI baseline Python 3.12, `src` package) so `pip install -e .` works without `PYTHONPATH` hacks.
- **`.gitignore`** ignoring `__pycache__/`, `*.py[cod]`, `.pytest_cache/`, `.venv/`, packaging artifacts, and locally generated `docs/*.pdf` and `figures/*_300dpi.png` (rebuilt via `scripts/build_docs.py` / `scripts/generate_figures.py`; distributed through release archives).
- **`src/constants_loader.py`** and **`tests/test_shared_constants.py`**: load `data/shared_physical_constants.json`, validate schema `v2.1.0`, required SI keys/units and unit conversions, confirm the file is byte-identical to the canonical mirror (SHA-256 `2e3ad1a0…aec`), and assert this repository's solver parameters match the shared reference. Implemented design-point values (ARC-class `a = 1.10 m`) are kept explicitly separate from literature reference values (published ARC `a = 1.13 m`). No solver output was changed.

### Changed
- **CI** (`.github/workflows/python-test.yml`): `actions/checkout@v4`, `actions/setup-python@v5` (`"3.12"`), `pip install -r requirements.txt` + `pip install -e . --no-deps`, shared-constants JSON schema check, `python -m src.constants_loader`, solver run, and `python -m pytest -v`.
- **README**: reproduction commands use `python -m pytest -v`; test count updated from 5/5 to 10/10 (adds 5 shared-constants compliance tests); added Artifact Policy & Licensing section.

## v2.0.0 — 2026-12-23 (Lab-Standard Publication Figures, Typeset PDFs & README Upgrade)

### Upgraded
- Added reproducible `scripts/generate_figures.py` generating 300-DPI PNG and crisp vector SVG publication figures directly from the fixed solvers.
- Rebuilt all `docs/*.pdf` manuscripts and technical artifacts via WeasyPrint with journal-grade typesetting, formatted equations, verified benchmark tables, embedded figures, physical discussions, and peer-reviewed DOIs (exported in release archive).
- Upgraded `README.md` to national-lab standard with badges, governing equations, verified benchmark tables, embedded vector figure previews, and exact reproduction commands.

## v2.0.0 — 2026-12-23 (Peer-Reviewed Physics & Dimensional Reconciliation)

### Fixed
- **Exact Physical Hartmann Number ($Ha$):** Removed the 50–63x understated $Ha = 500$ ($\delta_H = 0.20\text{ mm}$) benchmark discrepancy and updated `src/utils.py`, `src/solver.py`, `data/benchmark_summary.json`, and `README.md` to compute and report exact physical $Ha = B_0 a \sqrt{\sigma/\mu} = 27{,}216.6$ (physical temperature range $25{,}000\text{--}31{,}623$, $\delta_H = 3.16\text{--}4.00\,\mu\text{m}$).
- **Pb-17Li Dynamic Viscosity:** Updated reference dynamic viscosity from $1.0 \times 10^{-3}\text{ Pa}\cdot\text{s}$ to $1.35 \times 10^{-3}\text{ Pa}\cdot\text{s}$ at $723\text{ K}$ ($+35\%$ correction) with temperature-dependent correlation `calc_pb17li_viscosity(T_K)` per Martelli et al. (2019, *Fusion Eng. Des.* 138, 183, doi:10.1016/j.fusengdes.2018.11.028).
- **MHD Pressure Drop ($dP/dz$) Self-Consistency:** Reconciled the $0.9901\text{ MPa/m}$ vs. $0.45\text{ MPa/m}$ discrepancy by explicitly separating bare conducting-wall ($c_w = 0.01 \rightarrow 0.9901\text{ MPa/m}$), FCI-mitigated ($c_{w,\text{eff}} = 0.00452 \rightarrow 0.4500\text{ MPa/m}$), and insulating-wall Shercliff ($c_w = 0 \rightarrow 0.00367\text{ MPa/m}$) regimes per Smolentsev et al. (2010, 2018).
- **Interaction Parameter ($N$):** Reconciled $N = Ha^2/Re = \sigma B_0^2 a/(\rho u_0) = 1075.3$.

### Added
- Unit test suite `tests/test_mhd.py` verifying physical $Ha$, $\delta_H$, Martelli viscosity, all three $dP/dz$ regimes, and overflow-free high-$Ha$ velocity profiles.
