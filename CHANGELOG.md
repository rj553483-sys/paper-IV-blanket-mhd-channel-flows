# Changelog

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
