# Paper IV — High-Hartmann Shercliff-Hartmann Magnetohydrodynamic Boundary Layer Collapse and Pressure-Drop Mitigation in Pb-17Li Fusion Blanket Channels

![Target Journal](https://img.shields.io/badge/Target%20Journal-Fusion%20Engineering%20%26%20Design-1d4ed8)
![Tests](https://img.shields.io/badge/pytest-20%2F20%20passing-0f766e)
![Hartmann](https://img.shields.io/badge/Exact%20Ha-27%2C216.6%20%40%2010%20T-b91c1c)
![ORCID](https://img.shields.io/badge/ORCID-0009--0009--7084--6523-475569)
[![CI](https://github.com/rj553483-sys/paper-IV-blanket-mhd-channel-flows/actions/workflows/python-test.yml/badge.svg)](https://github.com/rj553483-sys/paper-IV-blanket-mhd-channel-flows/actions/workflows/python-test.yml)

**Author:** Jacob James Rasmussen (ORCID: `0009-0009-7084-6523`)
**Affiliation:** Independent Researcher, Shell Lake, WI 54871, USA; Incoming STEM Transfer Program Scholar, Chippewa Valley Technical College (CVTC)

> [!NOTE]
> **Scope & Status:** Tier 2 — Coupled 0D/1D Screening Module (Paper IV, Pb-17Li blanket MHD channel flows). **Validity boundary:** Analytical high-Hartmann Shercliff/Hunt-type 1D MHD channel solutions and pressure-drop correlations. It is **not** a 3D MHD CFD simulation and makes no claim of experimental validation.
> **Licensing:** source code, tests and build scripts are released under the **MIT License** (`LICENSE`); manuscript prose, tables and figures are licensed under **CC BY 4.0** unless stated otherwise.
> **Shared constants:** solver parameters are checked against `data/shared_physical_constants.json` (schema v2.1.0) by `src/constants_loader.py` and `tests/test_shared_constants.py`; the implemented ARC-class design point `a = 1.10 m` is recorded separately from the published ARC minor radius `a = 1.13 m` (Sorbom et al. 2015).
---

## Executive Summary
This repository implements the peer-reviewed high-Hartmann **Pb-17Li breeding-blanket MHD channel flow solver** (**Paper IV**). Anchored to the **Martelli et al. (2019)** Pb-17Li viscosity correlation ($\mu = 1.35\times 10^{-3}\text{ Pa}\cdot\text{s}$ at $723.15\text{ K}$), it resolves the exact reactor Hartmann number **$\text{Ha} = 27{,}216.6$** ($\delta_H = 3.674\ \mu\text{m}$, $\text{Re} = 6.89\times 10^5$, $N = 1{,}075.3$) at $B_0 = 10\text{ T}, a = 0.1\text{ m}, u_0 = 1.0\text{ m/s}$, and quantifies all three **Smolentsev** wall-conductance pressure-gradient regimes.

## Governing Equations
$$\text{Ha} = B_0 a\sqrt{\frac{\sigma}{\mu}}, \qquad \delta_H = \frac{a}{\text{Ha}}, \qquad \mu(T) = 1.87\times 10^{-4}\exp\left(\frac{1430}{T}\right)\text{ Pa}\cdot\text{s}$$
$$\left|\frac{dP}{dz}\right|_{\text{cond}} = \sigma u_0 B_0^2\frac{c_w}{1 + c_w}, \qquad \left|\frac{dP}{dz}\right|_{\text{ins}} = \frac{\sigma u_0 B_0^2}{\text{Ha}}$$

## Verified Benchmark Table (`data/benchmark_summary.json`)
| MHD Wall Regime | Conductance $c_w$ | Exact $\text{Ha}$ | $\delta_H$ ($\mu$m) | $|dP/dz|$ (MPa/m) | Reference |
|---|---:|---:|---:|---:|---|
| **Conducting Steel Wall** | 0.01000 | 27,216.55 | 3.6742 | **0.9901** | Smolentsev et al. (2010) |
| **SiC Flow Channel Insert (FCI)** | 0.00452 | 27,216.55 | 3.6742 | **0.4500** | DCLL FCI Target |
| **Insulating Shercliff Limit** | 0.00000 | 27,216.55 | 3.6742 | **0.003674** | Shercliff (1953) |

## Publication Figures
![Figure 1: Hartmann Boundary Layer Collapse and Smolentsev Pressure Drop Regimes](figures/figure1_vector.svg)
![Figure 2: Hartmann Number and Stuart Interaction Parameter Scaling](figures/figure2_vector.svg)

## Reproduction & Verification
```bash
pip install -r requirements.txt
pip install -e . --no-deps           # editable install of the src/ package (pyproject.toml)
python -m src.constants_loader        # shared-constants schema + solver-parameter consistency report
python -m pytest -v                             # 20/20 automated unit tests
python3 src/solver.py                 # Regenerate MHD benchmark CSV & JSON
python3 scripts/generate_figures.py   # Regenerate 300-DPI PNG & vector SVG figures
pip install weasyprint                # PDF build dependency
python3 scripts/build_docs.py         # Rebuild journal-grade docs/*.pdf deliverables
```

## Artifact Inventory
- `data/shared_physical_constants.json` — Shared physical constants, unit conversions, and constitutive closures (schema v2.1.0), mirrored byte-identically across `fusion-cross-domain-simulation-suite`, `paper-I`–`paper-IV`, and `tokamak-fusion-architecture-001` (Pass 4, 2026-12-24).
- `src/utils.py`, `src/solver.py` — Martelli (2019) Pb-17Li viscosity & Smolentsev MHD solver
- `scripts/build_docs.py` — WeasyPrint builder for the `docs/*.pdf` deliverables
- `scripts/generate_figures.py` — Publication figure generator
- `tests/test_mhd.py` — 5-test automated verification suite
- `figures/figure{1,2}_vector.svg` — Publication-grade vector figures (300-DPI PNGs via `scripts/generate_figures.py`)
- `docs/` — `Main_Manuscript.pdf`, `Supplementary_Information.pdf`, `Highlights.pdf`, `Cover_Letter.pdf` (generated locally via `scripts/build_docs.py`; not tracked in git)

> **Binary artifacts:** The repository tracks the vector SVG figures. The 300-DPI PNG figures and the `docs/*.pdf` deliverables are generated locally with the commands above (`scripts/build_docs.py` embeds the committed SVG figures) and are included in the accompanying release archive.

- `pyproject.toml` — packaging metadata (setuptools, Python >= 3.10, CI baseline 3.12) enabling `pip install -e .`
- `src/constants_loader.py`, `tests/test_shared_constants.py` — shared-constants schema and solver-parameter consistency checks
- `data/peer_benchmarks.json`, `tests/test_peer_benchmarks.py` - peer-reviewed benchmark fixtures (square-duct Shercliff 1953 / Hunt 1965 series solutions evaluated with LM-MHD-Toolbox; Martelli et al. 2019 Pb-17Li property correlations) and 6 comparison tests. Finding: at Ha = 27,216.6 the insulating 1/Ha limit agrees with the square-duct series within 1 %, but the conducting-wall correlation c_w/(1+c_w) (infinite parallel plates) exceeds the square-duct Hunt solution by ~48 % at c_w = 0.01 (0.9901 vs 0.6686 MPa/m) and ~21 % at the FCI c_w = 0.00452; the repository viscosity fit exp(1430/T) differs from the Schulz Eq. (8) form quoted by Martelli et al. (exp(1400/T)) and from the Mogahed Eq. (9) correlation they recommend.
- `.gitignore` — ignores caches, virtual environments, and locally generated `docs/*.pdf` and `figures/*_300dpi.png`

## Key References
- Martelli, Venturini & Utili (2019), *Fusion Eng. Des.* 138, 183–195 — doi:10.1016/j.fusengdes.2018.11.028
- Smolentsev et al. (2010), *Fusion Eng. Des.* 85(7–9), 1107–1112 — doi:10.1016/j.fusengdes.2010.02.011
- Smolentsev et al. (2018), *Fusion Eng. Des.* 135, 314–322 — doi:10.1016/j.fusengdes.2017.06.017
- Shercliff (1953), *Math. Proc. Cambridge Philos. Soc.* 49(1), 136–144 — doi:10.1017/S0305004100028139

## Artifact Policy & Licensing
- **Generated binaries:** compiled `docs/*.pdf` deliverables and 300-DPI `figures/*_300dpi.png` figures are intentionally not tracked in git (see `.gitignore`). They are generated locally and deterministically from source with `python scripts/build_docs.py` and `python scripts/generate_figures.py`, and are distributed through the release archives.
- **Licensing:** MIT for code (`LICENSE`); CC BY 4.0 for manuscript prose, tables and figures.
- **Citation:** see `CITATION.cff` (ORCID `0009-0009-7084-6523`). No Zenodo DOI has been minted yet.
