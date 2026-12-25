# Reproducibility & Artifact Lineage — Paper IV (v2.4.1)

**Author:** Jacob J. Rasmussen — Independent Researcher, Wisconsin, USA (ORCID: 0009-0009-7084-6523)
**Concept DOI:** 10.5281/zenodo.25610737

## Environment
Install dependencies with `python3 -m pip install -r requirements.txt`.

## Script-to-Artifact Map
| Artifact | Generator Script | Primary Inputs | Deterministic / Seed | Runtime |
|---|---|---|---|---|
| `data/hunt_verification_54cases.csv`, `fci_crack_sweep.csv`, `field_gradient_sweep.csv`, `grid_convergence_gci.csv` | `scripts/run_2d_pde_verification.py` | `src/` 2D MHD solver + `data/shared_physical_constants.json` | Deterministic (no RNG) | ~45 s |
| `figures/fig1_*.png` – `fig4_*.png` | `scripts/run_2d_pde_verification.py` & `scripts/generate_figures.py` | `data/*.csv` | Deterministic | ~5 s |
| `docs/Main_Manuscript.pdf`, `Cover_Letter.pdf`, `Highlights.pdf`, `Supplementary_Information.pdf` | `scripts/build_docs.py` | `data/*.csv` + `figures/*.png` | Deterministic | ~4 s |
| Verification test suite (29/29 tests) | `pytest -q` | `tests/` + `data/` | Deterministic | ~3 s |

## Full Reproduction
Run `pytest -q && python3 scripts/run_2d_pde_verification.py && python3 scripts/build_docs.py`.
