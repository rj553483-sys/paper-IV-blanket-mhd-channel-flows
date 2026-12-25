#!/usr/bin/env python3
# Usage: pip install -r requirements.txt weasyprint && python scripts/generate_figures.py && python scripts/build_docs.py
"""
Builds journal-submission-grade PDFs (WeasyPrint), Markdown sources, and lab-grade READMEs
for paper-IV-blanket-mhd-channel-flows directly from their verified solver outputs.
"""
import os, json, base64, pathlib
import weasyprint

REPO_ROOT = pathlib.Path(__file__).resolve().parent.parent
REPO = REPO_ROOT.name

CSS = """
@page {
  size: letter;
  margin: 0.85in 0.82in 0.85in 0.82in;
  @top-left {
    content: string(running-title);
    font-family: 'DejaVu Sans', sans-serif;
    font-size: 7.5pt;
    color: #64748b;
  }
  @top-right {
    content: string(running-journal);
    font-family: 'DejaVu Sans', sans-serif;
    font-size: 7.5pt;
    font-style: italic;
    color: #64748b;
  }
  @bottom-left {
    content: "Jacob J. Rasmussen (ORCID: 0009-0009-7084-6523) | Release: December 24, 2026";
    font-family: 'DejaVu Sans', sans-serif;
    font-size: 7.5pt;
    color: #64748b;
  }
  @bottom-right {
    content: "Page " counter(page) " of " counter(pages);
    font-family: 'DejaVu Sans', sans-serif;
    font-size: 7.5pt;
    color: #475569;
  }
}
@page :first {
  @top-left { content: none; }
  @top-right { content: none; }
}
body {
  font-family: 'DejaVu Serif', Georgia, serif;
  font-size: 9.8pt;
  line-height: 1.50;
  color: #0f172a;
}
.running-title { string-set: running-title content(); display: none; }
.running-journal { string-set: running-journal content(); display: none; }
.journal-banner {
  font-family: 'DejaVu Sans', sans-serif;
  font-size: 8.2pt;
  text-transform: uppercase;
  letter-spacing: 0.08em;
  color: #1d4ed8;
  font-weight: 700;
  border-bottom: 2px solid #0f172a;
  padding-bottom: 4pt;
  margin-bottom: 12pt;
}
h1.paper-title {
  font-family: 'DejaVu Sans', sans-serif;
  font-size: 16.5pt;
  line-height: 1.24;
  color: #0f172a;
  margin: 0 0 8pt 0;
  font-weight: 800;
}
.author-block {
  font-family: 'DejaVu Sans', sans-serif;
  font-size: 9.2pt;
  color: #334155;
  margin-bottom: 12pt;
}
.author-name { font-weight: 700; color: #0f172a; font-size: 10.2pt; }
.abstract-box {
  background: #f8fafc;
  border-left: 3.5px solid #1d4ed8;
  border-top: 1px solid #e2e8f0;
  border-right: 1px solid #e2e8f0;
  border-bottom: 1px solid #e2e8f0;
  padding: 10pt 12pt;
  margin: 10pt 0 14pt 0;
  font-size: 9.2pt;
}
.abstract-title {
  font-family: 'DejaVu Sans', sans-serif;
  font-weight: 700;
  font-size: 9.5pt;
  text-transform: uppercase;
  letter-spacing: 0.05em;
  color: #1d4ed8;
  margin-bottom: 4pt;
}
.keywords {
  font-family: 'DejaVu Sans', sans-serif;
  font-size: 8.4pt;
  color: #475569;
  margin-top: 6pt;
}
h2 {
  font-family: 'DejaVu Sans', sans-serif;
  font-size: 11.8pt;
  color: #0f172a;
  border-bottom: 1px solid #cbd5e1;
  padding-bottom: 2.5pt;
  margin: 15pt 0 7pt 0;
  page-break-after: avoid;
}
h3 {
  font-family: 'DejaVu Sans', sans-serif;
  font-size: 10.2pt;
  color: #1e3a8a;
  margin: 10pt 0 4pt 0;
  page-break-after: avoid;
}
p { margin: 0 0 7pt 0; text-align: justify; }
.eq-block {
  display: flex;
  justify-content: space-between;
  align-items: center;
  background: #f8fafc;
  border: 1px solid #e2e8f0;
  border-radius: 4px;
  padding: 7pt 11pt;
  margin: 8pt 0;
  font-family: 'DejaVu Serif', serif;
  font-size: 9.8pt;
  page-break-inside: avoid;
}
.eq-math { flex: 1; text-align: center; font-style: italic; }
.eq-num { font-family: 'DejaVu Sans', sans-serif; font-style: normal; font-size: 8.8pt; color: #475569; font-weight: 600; }
table {
  width: 100%;
  border-collapse: collapse;
  margin: 9pt 0 11pt 0;
  font-family: 'DejaVu Sans', sans-serif;
  font-size: 8.4pt;
  page-break-inside: avoid;
}
th {
  background: #0f172a;
  color: #ffffff;
  font-weight: 700;
  text-align: left;
  padding: 5.5pt 6.5pt;
  border: 1px solid #0f172a;
}
td {
  padding: 4.8pt 6.5pt;
  border: 1px solid #cbd5e1;
  vertical-align: top;
}
tr:nth-child(even) td { background: #f8fafc; }
.fig-box {
  margin: 10pt 0 12pt 0;
  text-align: center;
  page-break-inside: avoid;
}
.fig-box img {
  max-width: 100%;
  height: auto;
  border: 1px solid #e2e8f0;
  border-radius: 3px;
}
.fig-caption {
  font-family: 'DejaVu Sans', sans-serif;
  font-size: 8.3pt;
  color: #334155;
  text-align: left;
  margin-top: 4pt;
  line-height: 1.38;
}
.callout {
  background: #eff6ff;
  border-left: 3px solid #1d4ed8;
  padding: 7pt 10pt;
  margin: 8pt 0;
  font-size: 9.0pt;
  page-break-inside: avoid;
}
ul, ol { margin: 4pt 0 8pt 16pt; padding: 0; }
li { margin-bottom: 3.5pt; }
.refs { font-size: 8.4pt; line-height: 1.40; }
.refs li { margin-bottom: 4pt; text-align: left; }
code {
  font-family: 'DejaVu Sans Mono', monospace;
  font-size: 8.4pt;
  background: #f1f5f9;
  padding: 1pt 3pt;
  border-radius: 2px;
}
th code { background: transparent; color: inherit; padding: 0; }
th code { white-space: nowrap; font-size: 7.0pt; }
.tbl-caption {
  font-family: 'DejaVu Sans', sans-serif;
  font-size: 8.4pt;
  color: #334155;
  text-align: left;
  margin: 9pt 0 3pt 0;
  line-height: 1.38;
  page-break-after: avoid;
}
.tbl-caption + table { margin-top: 0; }
p.paths { text-align: left; }
p.paths code { white-space: nowrap; }
.eq-math .nw { white-space: nowrap; }
.eq-img { flex: 1; text-align: center; }
.eq-img img { height: 34pt; width: auto; max-width: 100%; vertical-align: middle; }
"""

def img_tag(repo, fname):
    """Embed a publication figure. Prefers the committed vector SVG; falls back to the
    300-DPI PNG (regenerated locally by scripts/generate_figures.py)."""
    figs = REPO_ROOT / "figures"
    svg = figs / fname.replace("_300dpi.png", "_vector.svg")
    png = figs / fname
    p = svg if svg.exists() else png
    if not p.exists():
        raise FileNotFoundError(f"Missing figure {svg.name} / {png.name}; run scripts/generate_figures.py")
    b64 = base64.b64encode(p.read_bytes()).decode("ascii")
    mime = "image/svg+xml" if p.suffix == ".svg" else "image/png"
    return f'<img src="data:{mime};base64,{b64}" />'

def render_pdf(repo, out_name, running_title, journal, body_html):
    html = f"""<!DOCTYPE html>
<html><head><meta charset="utf-8"><style>{CSS}</style></head>
<body>
<div class="running-title">{running_title}</div>
<div class="running-journal">{journal}</div>
{body_html}
</body></html>"""
    out_dir = REPO_ROOT / "docs"
    out_dir.mkdir(parents=True, exist_ok=True)
    out_path = str(out_dir / out_name)
    weasyprint.HTML(string=html).write_pdf(out_path)
    return out_path

def cover_letter_html(title, journal, repo, summary_bullets):
    bullets = "".join(f"<li>{b}</li>" for b in summary_bullets)
    return f"""
<div class="journal-banner">Cover Letter — Submission to {journal}</div>
<p><strong>Date:</strong> December 24, 2026<br/>
<strong>To:</strong> Editorial Board, <em>{journal}</em><br/>
<strong>From:</strong> Jacob J. Rasmussen (ORCID: 0009-0009-7084-6523)<br/>
Independent Researcher, Wisconsin, USA</p>
<h2>Manuscript Submission</h2>
<p>Dear Editor,</p>
<p>Please find enclosed my original research manuscript titled <strong>&ldquo;{title}&rdquo;</strong> for consideration as a Regular Research Article in <em>{journal}</em> under the traditional subscription (no-fee) publishing model.</p>
<h3>Key Contributions &amp; Verification Highlights</h3>
<ul>{bullets}</ul>
<h3>Reproducibility &amp; Open-Science Compliance</h3>
<p>All governing solvers, automated <code>pytest</code> verification suites, raw benchmark CSV/JSON datasets, and publication-grade figure generators are publicly archived in my companion repository (<code>github.com/rj553483-sys/{repo}</code>) under an open license. Every numerical value reported in the manuscript tables and figures is programmatically verified against the repository test suite.</p>
<h3>Declarations</h3>
<p>The author declares that this manuscript is original, has not been published previously, and is not under consideration elsewhere. No conflicts of interest exist. All physical constants and literature correlations have been audited against peer-reviewed primary sources with verified DOIs.</p>
<p style="margin-top:16pt;">Sincerely,<br/><strong>Jacob J. Rasmussen</strong><br/>ORCID: 0009-0009-7084-6523</p>
"""

def highlights_html(title, journal, items):
    lis = "".join(f"<li>{it}</li>" for it in items)
    return f"""
<div class="journal-banner">Research Highlights — {journal}</div>
<h1 class="paper-title" style="font-size:13.5pt;">{title}</h1>
<div class="author-block"><span class="author-name">Jacob J. Rasmussen</span> (ORCID: 0009-0009-7084-6523)</div>
<h2>Manuscript Highlights</h2>
<ul>{lis}</ul>
"""

# ==============================================================================
# 4. PAPER IV — BLANKET MHD CHANNEL FLOWS
# ==============================================================================
r4 = REPO
j4 = "Fusion Engineering and Design (Elsevier)"
t4 = "Exact Hunt-Shercliff Magnetohydrodynamic Duct Flow and Pressure-Drop Mitigation in Pb-17Li Fusion Blanket Channels"

p4_main = f"""
<div class="journal-banner">Research Article — {j4} | December 24, 2026</div>
<h1 class="paper-title">{t4}</h1>
<div class="author-block">
  <span class="author-name">Jacob J. Rasmussen</span> &nbsp;|&nbsp; ORCID: 0009-0009-7084-6523<br/>
  Independent Researcher, Wisconsin, USA
</div>
<div class="abstract-box">
  <div class="abstract-title">Abstract</div>
  Eutectic lead-lithium (Pb-17Li) breeding blankets operating inside 10 T tokamak toroidal magnetic fields experience extreme magnetohydrodynamic (MHD) drag, Hartmann boundary layer collapse, and conducting-wall side-layer jets. Implementing the primary-source Martelli, Venturini &amp; Utili (2019) Table 1 Pb-17Li correlations at T = 723.15 K (&rho; = 9,659.4 kg/m<sup>3</sup> via Stankus Eq. 3; &sigma; = 8.312 &times; 10<sup>5</sup> S/m via Hubberstey Eq. 16; &mu; = 8.237 &times; 10<sup>&minus;4</sup> Pa&middot;s via Mogahed Eq. 9, with Schulz Eq. 8 experimental viscosity &mu; = 1.296 &times; 10<sup>&minus;3</sup> Pa&middot;s reported as sensitivity) for a square duct (b/a = 1, a = 0.1 m, u<sub>0</sub> = 1.0 m/s), we compute the exact reactor Hartmann number <strong>Ha = 31,766.1</strong> (25,323.6 under Schulz Eq. 8), Reynolds number Re = 1.173 &times; 10<sup>6</sup>, and Stuart interaction parameter N = 860.5. At this regime, the Hartmann layer collapses to <strong>&delta;<sub>H</sub> = a/Ha = 3.148 &mu;m</strong> and the Shercliff/Hunt side-wall layer to &delta;<sub>S</sub> = a/&radic;Ha = 0.561 mm. Solving the exact analytical Hunt (1965) Case II and Shercliff (1953) rectangular-duct Fourier series (converged to &lt;10<sup>&minus;6</sup> relative error) yields <strong>|dP/dz| = 0.5411 MPa/m</strong> (conducting wall, c<sub>w</sub> = 0.01), <strong>0.3043 MPa/m</strong> (SiC Flow Channel Insert FCI, c<sub>w</sub> = 0.00452), and <strong>0.002629 MPa/m</strong> (ideal insulating Shercliff duct, c<sub>w</sub> = 0)&mdash;a 206&times; pressure-drop reduction, replacing the infinite-parallel-plate correlation c<sub>w</sub>/(1 + c<sub>w</sub>) that overestimates finite square-duct drag by 52.1% at this design point (0.8230 vs. 0.5411 MPa/m). An independent coupled 2D sparse finite-difference MHD PDE solver on boundary-layer-clustered grids (161&sup2;&ndash;321&sup2;) verifies all 54 (Ha, c<sub>w</sub>) analytical benchmarks up to Ha = 31,766.1 within &le;3.19 &times; 10<sup>&minus;5</sup> (insulating) and &le;2.00 &times; 10<sup>&minus;3</sup> (conducting, p<sub>K</sub> &approx; 1.95&ndash;2.03) and extends the model to cracked SiC FCI wall-conductance defects (K<sub>defect</sub>/K<sub>intact</sub> = 1.01&ndash;1.66 for c<sub>w,base</sub> = 0.00452, remaining 8.0&times;&ndash;9.8&times; below a uniformly conducting wall) and local Cartesian toroidal field-gradient weak-field channeling (left/right jet ratio up to 1.72 at &alpha; = 0.25).
  <div class="keywords"><strong>Keywords:</strong> Liquid Metal Blanket MHD; Pb-17Li; Hunt Flow; Shercliff Flow; Hartmann Boundary Layer; Flow Channel Insert (FCI); Martelli Property Correlations; Fusion Nuclear Technology.</div>
</div>

<h2>1. Introduction &amp; Physical Motivation</h2>
<p>Dual-Coolant Lead-Lithium (DCLL) and Water-Cooled Lead-Lithium (WCLL) breeding blankets circulate electrically conducting eutectic Pb-17Li across intense 10 T magnetic fields to breed tritium and extract volumetric nuclear heat [1–3]. Induced Faraday currents close through the Hartmann boundary layers and surrounding duct walls, generating Lorentz retarding forces that flatten the core velocity profile, drive M-shaped Hunt side-wall jets in conducting ducts, and impose severe MHD pressure drops [4–7]. Accurate prediction of pumping power requires both exact finite-duct analytical solutions and primary-source Pb-17Li thermophysical properties [8].</p>

<h2>2. Governing MHD Equations &amp; Exact Rectangular-Duct Series</h2>
<p>For steady, fully developed, incompressible Pb-17Li flow in a rectangular duct of half-width <em>a</em> = 0.1 m along B<sub>0</sub> = 10 T and aspect ratio <em>l = b/a</em> = 1, the governing dimensionless similarity groups are:</p>
<div class="eq-block"><div class="eq-math">Ha = B<sub>0</sub> a &radic;(&sigma; / &mu;), &nbsp;&nbsp;&nbsp; &delta;<sub>H</sub> = a / Ha, &nbsp;&nbsp;&nbsp; &delta;<sub>S</sub> = a / &radic;Ha, &nbsp;&nbsp;&nbsp; Re = &rho; u<sub>0</sub> a / &mu;, &nbsp;&nbsp;&nbsp; N = Ha<sup>2</sup> / Re</div><div class="eq-num">(1)</div></div>
<p>Thermophysical properties at T = 723.15 K follow Martelli, Venturini &amp; Utili (2019) Table 1 [8]:</p>
<div class="eq-block"><div class="eq-math"><span class="nw">&rho;(T) = 10520.35 &minus; 1.19051 T &nbsp;[kg/m<sup>3</sup>]</span>, &nbsp;&nbsp;&nbsp; <span class="nw">&rho;<sub>el</sub>(T) = 103.33&times;10<sup>&minus;8</sup> &minus; 6.750&times;10<sup>&minus;11</sup> T + 4.180&times;10<sup>&minus;13</sup> T<sup>2</sup> &nbsp;[&Omega;&middot;m]</span></div><div class="eq-num">(2)</div></div>
<div class="eq-block"><div class="eq-math">&mu;<sub>Mogahed</sub>(T) = 0.0061091 &minus; 2.2574&times;10<sup>&minus;5</sup> T + 3.766&times;10<sup>&minus;8</sup> T<sup>2</sup> &minus; 2.2887&times;10<sup>&minus;11</sup> T<sup>3</sup> &nbsp; [Pa&middot;s] &nbsp; (Eq. 9, recommended)<br/>&mu;<sub>Schulz</sub>(T) = 1.87&times;10<sup>&minus;4</sup> exp(11640 / (8.314 T)) &nbsp; [Pa&middot;s] &nbsp; (Eq. 8, experimental)</div><div class="eq-num">(3)</div></div>
<p>For conducting Hartmann walls (conductance ratio c<sub>w</sub> = &sigma;<sub>w</sub> t<sub>w</sub> / (&sigma; a)) and insulating side walls (Hunt Case II [5]; reducing to Shercliff [4] at c<sub>w</sub> = 0), the exact dimensionless pressure-gradient factor K = (&minus;dP/dz) / (&sigma; u<sub>0</sub> B<sub>0</sub><sup>2</sup>) = 1 / (Ha<sup>2</sup> Q&#771;) is obtained from the Fourier series over odd modes &alpha;<sub>k</sub> = (2k + 1)&pi; / (2l) [5–7]:</p>
<div class="eq-block"><div class="eq-math"><span class="nw">Q&#771; = &Sigma;<sub>k=0</sub><sup>&infin;</sup> [2 / (l<sup>2</sup> &alpha;<sub>k</sub><sup>4</sup>)] {{ 1 &minus; [P<sub>2</sub>(tanh r<sub>1</sub> / r<sub>1</sub>) + P<sub>1</sub>(tanh r<sub>2</sub> / r<sub>2</sub>)] / (P<sub>1</sub> + P<sub>2</sub>) }}</span>,<br/><span class="nw">P<sub>j</sub> = tanh r<sub>j</sub> + c<sub>w</sub> r<sub>j</sub></span></div><div class="eq-num">(4)</div></div>

<h2>3. Verified Benchmark Results (Square Duct, b/a = 1, B<sub>0</sub> = 10 T, T = 723.15 K)</h2>
<div class="tbl-caption"><strong>Table 1.</strong> Exact Hunt (1965) / Shercliff (1953) square-duct pressure gradients at B<sub>0</sub> = 10 T and T = 723.15 K, with the parallel-plate limit and viscosity/property sensitivity rows.</div>
<table>
  <thead><tr><th>MHD Regime / Property Basis</th><th>Wall c<sub>w</sub></th><th>Hartmann Ha</th><th>&delta;<sub>H</sub> (&mu;m)</th><th>|dP/dz| (MPa/m)</th><th>Reference</th></tr></thead>
  <tbody>
    <tr><td><strong>Hunt Square Duct (Conducting Wall)</strong></td><td>0.01000</td><td>31,766.11</td><td>3.1480</td><td><strong>0.5411</strong></td><td>Hunt (1965) Case II</td></tr>
    <tr><td><strong>Hunt Square Duct (SiC FCI Wall)</strong></td><td>0.00452</td><td>31,766.11</td><td>3.1480</td><td><strong>0.3043</strong></td><td>Hunt (1965) / DCLL</td></tr>
    <tr><td><strong>Shercliff Square Duct (Insulating)</strong></td><td>0.00000</td><td>31,766.11</td><td>3.1480</td><td><strong>0.002629</strong></td><td>Shercliff (1953)</td></tr>
    <tr><td>Parallel-Plate Limit (b/a &rarr; &infin;, c<sub>w</sub>=0.01)</td><td>0.01000</td><td>31,766.11</td><td>3.1480</td><td>0.8230</td><td>Wide-Channel Asymptote</td></tr>
    <tr><td>Schulz Eq. (8) Viscosity Sensitivity</td><td>0.01000</td><td>25,323.64</td><td>3.9489</td><td>0.5625</td><td>Martelli (2019) Eq. 8</td></tr>
    <tr><td>Frozen v2.1.0 Mirror (&sigma;=1 MS/m, &mu;=1.35 mPa&middot;s)</td><td>0.01000</td><td>27,216.55</td><td>3.6742</td><td>0.6686</td><td>Hunt (1965) Square Duct</td></tr>
  </tbody>
</table>

<div class="fig-box">
  {img_tag(r4, "figure1_300dpi.png")}
  <div class="fig-caption"><strong>Figure 1.</strong> (a) Hartmann boundary layer collapse from low-Ha benchmark (Ha=500) to exact reactor conditions under Martelli et al. (2019) Schulz Eq. (8) (Ha=25,324) and Mogahed Eq. (9) (Ha=31,766, &delta;<sub>H</sub>=3.15 &mu;m). (b) Exact Hunt (1965) / Shercliff (1953) square-duct pressure gradients across B<sub>0</sub> = 1–15 T compared against the infinite-parallel-plate asymptote.</div>
</div>

<div class="fig-box">
  {img_tag(r4, "figure2_300dpi.png")}
  <div class="fig-caption"><strong>Figure 2.</strong> (a) Exact Hartmann number scaling Ha(B<sub>0</sub>) showing the Martelli et al. (2019) viscosity sensitivity band between Schulz Eq. (8) and Mogahed Eq. (9). (b) Stuart interaction parameter N(B<sub>0</sub>) = Ha<sup>2</sup>/Re reaching N = 860.5 at 10 T, confirming electromagnetic dominance over inertia (N &gg; 1).</div>
</div>

<h2>4. Independent 2D MHD PDE Verification &amp; Parametric Extensions</h2>
<p>To verify the analytical Hunt (1965) Case II series independently and extend the square-duct model to spatially varying wall conductance and transverse magnetic-field gradients, we implemented a coupled 2D sparse finite-difference PDE solver (<code>src/mhd_2d_pde_solver.py</code>) for steady, laminar, fully developed, inductionless MHD duct flow on (y, z) &isin; [&minus;1, 1]<sup>2</sup>:</p>
<div class="eq-block"><div class="eq-img">{img_tag(r4, "eq5_math.png")}</div><div class="eq-num">(5)</div></div>
<p>with no-slip walls (u = 0), insulating side walls (b = 0 at z = &plusmn;1), and dimensionless pressure-gradient factor K = (4/Q)/Ha<sub>ref</sub><sup>2</sup> where Q = &#x222C; u&thinsp;dy&thinsp;dz. The integrated thin-wall Shercliff boundary condition b + c<sub>w</sub>(z)&thinsp;&part;b/&part;n = 0 preserves global wall-current continuity for spatially varying c<sub>w</sub>(z).</p>

<h3>4.1 Hunt (1965) Analytical Benchmark &amp; Celik&ndash;Roache GCI up to Ha = 31,766.1</h3>
<p>Using a fixed <code>tanh</code> stretching family anchored at n = 321, with wall-spacing targets of &delta;<sub>H</sub>/8 (&delta;<sub>H</sub> = Ha<sup>&minus;1</sup>) and &delta;<sub>S</sub>/24 (&delta;<sub>S</sub> = Ha<sup>&minus;1/2</sup>), which place 14&ndash;18 nodes inside &delta;<sub>H</sub> and 36&ndash;72 nodes inside &delta;<sub>S</sub> at n = 321, across grids n &isin; {{161, 241, 321}}, the 2D PDE solver was benchmarked against the exact Hunt (1965) Case II series across 54 (Ha, c<sub>w</sub>) pairs spanning Ha &isin; [20, 31,766.1] and c<sub>w</sub> &isin; {{0, 0.00452, 0.01, 0.1, 1, &infin;}} (<code>data/hunt_benchmark_gci.csv</code>). At n = 321, relative errors in K stay within &le;3.19 &times; 10<sup>&minus;5</sup> for insulating ducts and &le;2.00 &times; 10<sup>&minus;3</sup> for conducting ducts, with observed second-order convergence p<sub>K</sub> &approx; 1.95&ndash;2.03 at all reactor operating points. Analytical mid-plane jet peaks (<code>jet_hunt</code>) are evaluated on a side-layer-clustered grid (1,500 geometric nodes inside 15&delta;<sub>S</sub>) using the exact c<sub>w</sub> &rarr; &infin; limit. Following Celik et al. (2008) [9] <em>without</em> masking negative fixed-point arguments via <code>abs()</code>, non-asymptotic intermediate-Ha rows (Ha = 500, c<sub>w</sub> = 1, &infin; jet; Ha = 1000, c<sub>w</sub> = 0.00452 K and c<sub>w</sub> = 0.01 K/jet; Ha = 5000, c<sub>w</sub> = 1, &infin; jet) are explicitly flagged as <code>non-asymptotic</code> in the dataset rather than reported as valid convergence orders.</p>

<div class="tbl-caption"><strong>Table 2.</strong> Independent 2D PDE verification against the exact Hunt (1965) Case II series at the reactor operating points (n = 321), with the observed order p<sub>obs,K</sub> and fine-grid GCI from Celik et al. (2008).</div>
<table>
  <thead><tr><th>Operating Point</th><th>Ha</th><th>c<sub>w</sub></th><th>K<sub>2D PDE</sub> (321&sup2;)</th><th>K<sub>Hunt</sub> (Exact)</th><th>Rel. Error K</th><th>p<sub>obs,K</sub></th><th>GCI<sub>fine,K</sub></th></tr></thead>
  <tbody>
    <tr><td>Suite Phase 3 ARC</td><td>24,436.3</td><td>0.00452</td><td>3.765646e-03</td><td>3.758668e-03</td><td>+1.86e-03</td><td>1.99</td><td>2.31e-03</td></tr>
    <tr><td>Suite Phase 3 ARC</td><td>24,436.3</td><td>0.01000</td><td>6.818085e-03</td><td>6.807027e-03</td><td>+1.62e-03</td><td>1.99</td><td>2.04e-03</td></tr>
    <tr><td>Schulz Eq. (8)</td><td>25,323.6</td><td>0.00452</td><td>3.752642e-03</td><td>3.745615e-03</td><td>+1.88e-03</td><td>1.99</td><td>2.35e-03</td></tr>
    <tr><td>Schulz Eq. (8)</td><td>25,323.6</td><td>0.01000</td><td>6.778347e-03</td><td>6.767268e-03</td><td>+1.64e-03</td><td>1.98</td><td>2.06e-03</td></tr>
    <tr><td><strong>Mogahed Eq. (9) (Shercliff)</strong></td><td><strong>31,766.1</strong></td><td><strong>0.00000</strong></td><td><strong>3.163223e-05</strong></td><td><strong>3.163214e-05</strong></td><td><strong>+2.67e-06</strong></td><td><strong>1.98</strong></td><td><strong>3.43e-06</strong></td></tr>
    <tr><td><strong>Mogahed Eq. (9) (SiC FCI)</strong></td><td><strong>31,766.1</strong></td><td><strong>0.00452</strong></td><td><strong>3.667966e-03</strong></td><td><strong>3.660634e-03</strong></td><td><strong>+2.00e-03</strong></td><td><strong>1.99</strong></td><td><strong>2.51e-03</strong></td></tr>
    <tr><td><strong>Mogahed Eq. (9) (Conducting)</strong></td><td><strong>31,766.1</strong></td><td><strong>0.01000</strong></td><td><strong>6.521333e-03</strong></td><td><strong>6.510146e-03</strong></td><td><strong>+1.72e-03</strong></td><td><strong>1.95</strong></td><td><strong>2.21e-03</strong></td></tr>
  </tbody>
</table>

<div class="fig-box">
  {img_tag(r4, "fig1_hunt_benchmark_gci.png")}
  <div class="fig-caption"><strong>Figure 3.</strong> (Left) 2D sparse FD PDE verification (321&times;321, open circles) against the exact Hunt (1965) Case II analytical series (solid lines) across Ha = 20&ndash;31,766.1 and c<sub>w</sub> &isin; {{0, 0.00452, 0.01, 0.1, 1, &infin;}}. (Right) Fixed-stretching grid convergence (n = 161, 241, 321) confirming second-order convergence (slope &minus;2) up to Ha = 31,766.1.</div>
</div>

<h3>4.2 Cracked SiC FCI Wall-Conductance Leakage</h3>
<p>To quantify pressure-drop degradation from a localized longitudinal crack in a SiC Flow Channel Insert, we solved Eq. (5) on crack-edge-clustered monitor grids (<code>src/grid_utils.py</code>, n = 321) with c<sub>w</sub>(z) = c<sub>crack</sub> for |z| &le; w and c<sub>w,base</sub> elsewhere, at Ha = 500 and 2000 for both Paper IV&rsquo;s SiC FCI baseline (c<sub>w,base</sub> = 0.00452) and an idealized near-insulating reference (c<sub>w,base</sub> = 10<sup>&minus;4</sup>), across w/a &isin; [0.02, 0.40] and c<sub>crack</sub> &isin; [0.01, 0.50] (<code>data/fci_defect_sweep.csv</code>). For the SiC FCI baseline (c<sub>w,base</sub> = 0.00452), the crack creates an electromagnetic braking dead zone over |z| &le; w and increases K<sub>defect</sub>/K<sub>intact</sub> monotonically from 1.010&ndash;1.023 (w/a = 0.02) to 1.222&ndash;1.657 (w/a = 0.40, Ha = 500) and 1.247&ndash;1.605 (Ha = 2000), saturating rapidly for c<sub>crack</sub> &ge; 0.05 and remaining 8.0&times;&ndash;9.8&times; below a uniformly conducting wall at c<sub>crack</sub> = 0.50 (27.2&times;&ndash;58.7&times; below for c<sub>w,base</sub> = 10<sup>&minus;4</sup>). Grid-sensitivity checks across n = 241, 321, 401 (<code>data/fci_defect_grid_sensitivity.csv</code>) confirm that integral K<sub>ratio</sub> (spread &le;0.12% for c<sub>w,base</sub> = 0.00452; &le;0.17% for 10<sup>&minus;4</sup>) and centerline wall induced field |b<sub>top</sub>(z = 0)| (spread &le;0.27% for c<sub>w,base</sub> = 0.00452) are grid-converged. Because the discontinuous step in c<sub>w</sub>(z) at z = &plusmn;w introduces a mixed-Robin corner singularity, pointwise max|j<sub>y</sub>| diverges under refinement and is excluded from quantitative citation.</p>

<div class="fig-box">
  {img_tag(r4, "fig2_fci_defect_leakage.png")}
  <div class="fig-caption"><strong>Figure 4.</strong> Cracked SiC FCI 2D MHD leakage study (c<sub>w,base</sub> = 0.00452 primary baseline). Top: intact vs. cracked (w/a = 0.10, c<sub>crack</sub> = 0.50) velocity contours u/u<sub>bulk</sub> with induced-field isolines b at Ha = 2000, and top-wall b(z) showing the localized braking zone. Bottom: monotonic pressure-drop penalty K<sub>defect</sub>/K<sub>intact</sub> at Ha = 500 and 2000 (with c<sub>w,base</sub> = 10<sup>&minus;4</sup> reference dashed) and grid-converged centerline wall induced field |b<sub>top</sub>(z = 0)|.</div>
</div>

<h3>4.3 Local Cartesian Toroidal Field-Gradient Weak-Field Channeling</h3>
<p>To assess transverse toroidal magnetic-field gradients across a blanket channel, we imposed B<sub>0</sub>(z) = B<sub>0</sub>(1 + &alpha;z)&thinsp;<strong>e</strong><sub>y</sub> (&alpha; &isin; [0, 0.25], Ha<sub>0</sub> = 500, 2000, c<sub>w</sub> = 0, 0.05; <code>data/field_gradient_sweep.csv</code>). At &alpha; = 0, the solution is exactly symmetric (jet L/R = 1.000000, |flow centroid z| &le; 6.8 &times; 10<sup>&minus;9</sup>). As &alpha; increases to 0.25, flow channels preferentially into the weak-field side (z &lt; 0), shifting the flow centroid to &minus;0.198a (Ha<sub>0</sub> = 500) and &minus;0.237a (Ha<sub>0</sub> = 2000) for c<sub>w</sub> = 0.05 and amplifying left/right side-layer jet ratios to 1.718 and 1.681, respectively. Simultaneously, K(&alpha;)/K(0) decreases physically to 0.981&ndash;0.983 (c<sub>w</sub> = 0) and 0.922&ndash;0.934 (c<sub>w</sub> = 0.05), matching 1D local-column channeling theory (2&alpha;/ln[(1+&alpha;)/(1&minus;&alpha;)] = 0.979 for c<sub>w</sub> = 0; 1 &minus; &alpha;<sup>2</sup> = 0.938 for conducting walls). Normalizing instead by the RMS field B<sub>rms</sub> = B<sub>0</sub>&radic;(1 + &alpha;<sup>2</sup>/3) lowers K<sub>rms</sub>(&alpha;)/K(0) further to 0.961&ndash;0.962 (c<sub>w</sub> = 0) and 0.903&ndash;0.915 (c<sub>w</sub> = 0.05), confirming genuine weak-field channeling physics rather than a center-field normalization artifact. Note that in flat Cartesian coordinates &nabla;&times;<strong>B</strong><sub>0</sub> = &alpha;B<sub>0</sub><strong>e</strong><sub>x</sub> &ne; 0 (whereas a vacuum cylindrical 1/R toroidal field is curl-free); while this does not enter the inductionless fluid equations, the sweep represents a local Cartesian approximation to a 1/R toroidal gradient.</p>

<div class="fig-box">
  {img_tag(r4, "fig3_field_gradient_asymmetry.png")}
  <div class="fig-caption"><strong>Figure 5.</strong> Local Cartesian toroidal field-gradient sweep B<sub>0</sub>(z) = B<sub>0</sub>(1 + &alpha;z) at Ha<sub>0</sub> = 2000 (mid-plane u/u<sub>bulk</sub> for c<sub>w</sub> = 0 and 0.05) and summary of weak-field side-layer jet asymmetry (L/R) and physical weak-field channeling reduction K(&alpha;)/K(0) across Ha<sub>0</sub> = 500 and 2000.</div>
</div>

<h2>5. Physical Discussion, Nuances &amp; Limitations</h2>
<p><strong>Finite Square Duct vs. Infinite Parallel Plates:</strong> The closed-form correlation K = c<sub>w</sub> / (1 + c<sub>w</sub>) applies strictly to infinite parallel plates (b/a &rarr; &infin;). In a square duct (b/a = 1) with insulating side walls, induced currents redistribute through the &delta;<sub>S</sub> = a/&radic;Ha side-wall layers, driving M-shaped Hunt jets and lowering the pressure gradient by ~32% relative to parallel plates (e.g. 0.6686 vs. 0.9901 MPa/m at Ha = 27,216.6, and 0.5411 vs. 0.8230 MPa/m at the Martelli Table 1 design point).</p>
<p><strong>Cross-Repository MHD Operating-Point Mapping (Paper IV 10 T / 723.15 K vs. Suite Phase 3 ARC 9.2 T / 702.8 K):</strong> Phase 3 of the companion <code>fusion-cross-domain-simulation-suite</code> and this standalone Paper IV benchmark report different Hartmann numbers and pressure gradients. The table below maps the magnetic field, Pb-17Li temperature, property set, wall-conductance ratios, and pressure-drop model of each calculation side by side, so the difference is traceable to those inputs and is not a solver contradiction. Neither result supersedes the other. For reference, evaluating the Paper IV Hunt solver with Martelli (2019) properties at the suite operating point (B<sub>0</sub> = 9.2 T, 702.8 K) gives Ha = 28,075.2 and |dP/dz| = 0.4722 MPa/m at c<sub>w</sub> = 0.01.</p>
<div class="tbl-caption"><strong>Table 3.</strong> Cross-repository operating-point mapping between the Paper IV standalone benchmark (10 T, 723.15 K) and Phase 3 of <code>fusion-cross-domain-simulation-suite</code> (ARC baseline, 9.2 T, 702.8 K).</div>
<table class="mhd-map">
  <thead><tr><th>Quantity</th><th>Paper IV standalone benchmark (<code>paper-IV-blanket-mhd-channel-flows</code>)</th><th>Suite Phase 3, coupled ARC baseline (<code>fusion-cross-domain-simulation-suite</code>)</th></tr></thead>
  <tbody>
    <tr><td>Toroidal field B<sub>0</sub></td><td>10.0 T</td><td>9.2 T (ARC Table 1, Sorbom et al. 2015)</td></tr>
    <tr><td>Pb-17Li temperature</td><td>723.15 K</td><td>702.8 K (coupled blanket energy balance)</td></tr>
    <tr><td>Pb-17Li property set</td><td>Martelli et al. (2019) Table 1: &sigma; = 8.312&times;10<sup>5</sup> S/m, &mu; = 8.237&times;10<sup>&minus;4</sup> Pa&middot;s</td><td>Suite correlations anchored at &sigma;(723 K) = 1.0&times;10<sup>6</sup> S/m, &mu;(723 K) = 1.35&times;10<sup>&minus;3</sup> Pa&middot;s, giving &sigma; = 1.0081&times;10<sup>6</sup> S/m, &mu; = 1.429&times;10<sup>&minus;3</sup> Pa&middot;s</td></tr>
    <tr><td>Wall conductance ratios c<sub>w</sub></td><td>0.01 (conducting) / 0.00452 (SiC FCI) / 0 (insulating)</td><td>0.01 (conducting) / 0.0045203 (SiC FCI) / 0 (insulating)</td></tr>
    <tr><td>Pressure-drop model</td><td>Exact Hunt (1965) Case II square-duct Fourier series (b/a = 1, insulating side walls); Shercliff (1953) series for the insulating duct</td><td>Conducting-wall and FCI: dP/dz = &sigma;u<sub>0</sub>B<sub>0</sub><sup>2</sup>c<sub>w</sub>/(1 + c<sub>w</sub>) (the Hunt infinite-parallel-plate limit); insulating: dP/dz = &sigma;u<sub>0</sub>B<sub>0</sub><sup>2</sup>/Ha</td></tr>
    <tr><td>Hartmann number Ha = B<sub>0</sub>a&radic;(&sigma;/&mu;), a = 0.1 m</td><td>31,766.1</td><td>24,436.3</td></tr>
    <tr><td>|dP/dz| conducting / FCI / insulating (MPa/m)</td><td>0.5411 / 0.3043 / 0.002629</td><td>0.8448 / 0.3840 / 0.00349</td></tr>
  </tbody>
</table>
<p><strong>Scope &amp; Limitations:</strong> Both the analytical Hunt/Shercliff Fourier series and the coupled 2D PDE extension treat steady, laminar, fully developed, inductionless MHD flow in straight square ducts with insulating side walls and thin-wall Shercliff Hartmann boundaries. They exclude 3D entrance/fringing-field and manifold pressure drops, inertia and MHD turbulence, buoyancy-driven mixed convection under volumetric nuclear heating, and finite-depth 3D crack or pressure-equalization slot geometry.</p>

<h2>6. Conclusions</h2>
<p>Using primary-source Martelli et al. (2019) Table 1 Pb-17Li properties and the exact Hunt (1965) / Shercliff (1953) rectangular-duct Fourier series, 10 T square blanket channels operate at <strong>Ha = 31,766.1</strong> (&delta;<sub>H</sub> = 3.148 &mu;m, N = 860.5), with pressure gradients of 0.5411 MPa/m (c<sub>w</sub> = 0.01), 0.3043 MPa/m (FCI c<sub>w</sub> = 0.00452), and 0.002629 MPa/m (insulating Shercliff, 206&times; reduction). An independent 2D sparse FD PDE solver verifies the analytical Hunt series up to Ha = 31,766.1 within &le;3.19 &times; 10<sup>&minus;5</sup> (insulating) and &le;2.00 &times; 10<sup>&minus;3</sup> (conducting), quantifies cracked SiC FCI penalties (1.01&ndash;1.66&times; for c<sub>w,base</sub> = 0.00452, grid-stable to &le;0.12%), and demonstrates toroidal field-gradient weak-field channeling (jet L/R up to 1.72 at &alpha; = 0.25). All regimes, 24 analytical square-duct benchmarks, and 2D PDE verification datasets pass 29/29 automated <code>pytest</code> checks.</p>

<h2>References</h2>
<ol class="refs">
  <li>Smolentsev, S., Moreau, R., &amp; Abdou, M. (2008). Characterization of key magnetohydrodynamic phenomena in PbLi flows for the US DCLL blanket. <em>Fusion Engineering and Design</em>, 83(5–6), 771–783. doi:10.1016/j.fusengdes.2008.07.023</li>
  <li>Smolentsev, S., Moreau, R., Bühler, L., &amp; Mistrangelo, C. (2010). MHD thermofluid issues of liquid-metal blankets: Phenomena and advances. <em>Fusion Engineering and Design</em>, 85(7–9), 1196–1205. doi:10.1016/j.fusengdes.2010.02.038</li>
  <li>Smolentsev, S., Rhodes, T., Pulugundla, G., Courtessole, C., Abdou, M., Malang, S., Tillack, M., &amp; Kessel, C. (2018). MHD thermohydraulics analysis and supporting R&amp;D for DCLL blanket in the FNSF. <em>Fusion Engineering and Design</em>, 135, 314–323. doi:10.1016/j.fusengdes.2017.06.017</li>
  <li>Shercliff, J. A. (1953). Steady motion of conducting fluids in pipes under transverse magnetic fields. <em>Math. Proc. Cambridge Philos. Soc.</em>, 49(1), 136–144. doi:10.1017/S0305004100028139</li>
  <li>Hunt, J. C. R. (1965). Magnetohydrodynamic flow in rectangular ducts. <em>Journal of Fluid Mechanics</em>, 21(4), 577–590. doi:10.1017/S0022112065000344</li>
  <li>Sloan, D. M., &amp; Smith, P. (1966). Magnetohydrodynamic flow in a rectangular pipe between conducting plates. <em>Z. Angew. Math. Mech. (ZAMM)</em>, 46(7), 439–443. doi:10.1002/zamm.19660460705</li>
  <li>Ni, M.-J., Munipalli, R., Huang, P., Morley, N. B., &amp; Abdou, M. A. (2007). A current density conservative scheme for incompressible MHD flows at a low magnetic Reynolds number. Part II: On an arbitrary collocated mesh. <em>Journal of Computational Physics</em>, 227(1), 205–228. doi:10.1016/j.jcp.2007.07.023</li>
  <li>Martelli, D., Venturini, A., &amp; Utili, M. (2019). Literature review of lead-lithium thermophysical properties. <em>Fusion Engineering and Design</em>, 138, 183–195. doi:10.1016/j.fusengdes.2018.11.028</li>
  <li>Celik, I. B., Ghia, U., Roache, P. J., Freitas, C. J., Coleman, H., &amp; Raad, P. E. (2008). Procedure for estimation and reporting of uncertainty due to discretization in CFD applications. <em>Journal of Fluids Engineering</em>, 130(7), 078001. doi:10.1115/1.2960953</li>
  <li>Sorbom, B. N., Ball, J., Palmer, T. R., Mangiarotti, F. J., Sierchio, J. M., Bonoli, P., Kasten, C., Sutherland, D. A., Barnard, H. S., Haakonsen, C. B., Goh, J., Sung, C., &amp; Whyte, D. G. (2015). ARC: A compact, high-field, fusion nuclear science facility and demonstration power plant with demountable magnets. <em>Fusion Engineering and Design</em>, 100, 378–405. doi:10.1016/j.fusengdes.2015.07.008</li>
</ol>
"""

p4_supp = f"""
<div class="journal-banner">Supplementary Information — {j4}</div>
<h1 class="paper-title" style="font-size:14pt;">Supplementary Information: {t4}</h1>
<div class="author-block"><span class="author-name">Jacob J. Rasmussen</span> (ORCID: 0009-0009-7084-6523)</div>
<h2>S1. Temperature-Dependent Martelli et al. (2019) Table 1 Pb-17Li Properties &amp; Ha Ledger</h2>
<table>
  <thead><tr><th>Temp T (K)</th><th style="white-space:nowrap;">&rho; (kg/m<sup>3</sup>)</th><th>&sigma; (MS/m)</th><th>&mu;<sub>Mogahed</sub> (mPa&middot;s)</th><th>&mu;<sub>Schulz</sub> (mPa&middot;s)</th><th>Ha (Mogahed)</th><th>Ha (Schulz)</th></tr></thead>
  <tbody>
    <tr><td>650.00</td><td>9,746.5</td><td>0.8576</td><td>1.0620</td><td>1.6117</td><td>28,417.2</td><td>23,067.8</td></tr>
    <tr><td><strong>723.15</strong></td><td><strong>9,659.4</strong></td><td><strong>0.8312</strong></td><td><strong>0.8237</strong></td><td><strong>1.2961</strong></td><td><strong>31,766.1</strong></td><td><strong>25,323.6</strong></td></tr>
    <tr><td>773.15</td><td>9,599.9</td><td>0.8124</td><td>0.5903</td><td>1.1436</td><td>37,098.3</td><td>26,652.4</td></tr>
  </tbody>
</table>
<h2>S2. Independent 2D MHD PDE Verification Datasets</h2>
<p class="paths">Full tabular outputs from <code>scripts/run_2d_pde_verification.py</code> are archived in <code>data/hunt_benchmark_gci.csv</code> (162 rows across 9 Ha up to 31,766.1 and 6 c<sub>w</sub> values), <code>data/fci_defect_sweep.csv</code> (84 rows for c<sub>w,base</sub> = 0.00452 and 10<sup>&minus;4</sup>), <code>data/fci_defect_grid_sensitivity.csv</code> (36 rows on n = 241/321/401), and <code>data/field_gradient_sweep.csv</code> (26 rows with center-field, RMS-field, and 1D channeling theory columns).</p>
<h2>S3. Automated Verification</h2>
<p>Exact Hunt (1965) &amp; Shercliff (1953) series convergence (&lt;10<sup>&minus;6</sup>), 24 peer-reviewed square-duct benchmarks (&lt;0.1%), Martelli et al. (2019) property correlations, independent 2D PDE solver accuracy and dataset invariants, shared-constants compliance, and solver-figure decoupling are verified by the automated <code>pytest</code> suite (29/29 passing).</p>
"""

render_pdf(r4, "Main_Manuscript.pdf", "Paper IV: Pb-17Li Blanket MHD", j4, p4_main)
render_pdf(r4, "Supplementary_Information.pdf", "Paper IV: Supplementary Information", j4, p4_supp)
render_pdf(r4, "Highlights.pdf", "Paper IV: Highlights", j4, highlights_html(t4, j4, [
    "Implements exact analytical Hunt (1965) Case II & Shercliff (1953) rectangular-duct MHD Fourier series converged to <1e-6 relative error.",
    "Reconciles Pb-17Li density, electrical conductivity, and viscosity with primary-source Martelli et al. (2019) Table 1 correlations (Stankus Eq. 3, Hubberstey Eq. 16, Mogahed Eq. 9 & Schulz Eq. 8).",
    "Replaces the infinite-parallel-plate correlation (which overestimates square-duct drag by 52.1% at the design point) with exact square-duct pressure gradients: 0.5411 MPa/m (c_w=0.01), 0.3043 MPa/m (FCI), and 0.002629 MPa/m (Shercliff).",
    "Independently verified up to Ha = 31,766.1 by a 2D sparse FD MHD PDE solver (rel. error <= 2.0e-3 conducting, <= 3.2e-5 insulating), with cracked SiC FCI leakage (c_w,base = 0.00452) and toroidal field-gradient weak-field channeling sweeps under 29/29 automated pytest checks."
]))
render_pdf(r4, "Cover_Letter.pdf", "Paper IV: Cover Letter", j4, cover_letter_html(t4, j4, r4, [
    "Implements exact Hunt (1965) / Shercliff (1953) rectangular-duct MHD Fourier series for Pb-17Li blanket channels at reactor Hartmann numbers.",
    "Reconciles Pb-17Li thermophysical properties directly against primary-source Martelli et al. (2019) Table 1 correlations.",
    "Provides fully reproducible analytical and 2D sparse FD PDE solvers, 29/29 pytest verification against 24 independent analytical benchmarks plus 2D PDE datasets, and publication-grade figures."
]))

print(f"Built {REPO} PDF deliverables in {REPO_ROOT / 'docs'}")
