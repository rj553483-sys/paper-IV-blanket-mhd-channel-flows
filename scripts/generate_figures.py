#!/usr/bin/env python3
"""Publication-grade deterministic figure generator for Paper IV: Pb-17Li Blanket MHD Channel Flows."""
import os
import sys

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt

# Deterministic SVG output: stable element IDs and stripped timestamps across runs
matplotlib.rcParams['svg.hashsalt'] = 'paper-IV-blanket-mhd-channel-flows'
SVG_METADATA = {'Date': None, 'Creator': None}
import numpy as np

plt.rcParams.update({
    'font.family': 'DejaVu Sans', 'font.size': 10, 'axes.titlesize': 11.2, 'axes.titleweight': 'bold',
    'axes.labelsize': 10.2, 'axes.labelweight': 'bold', 'xtick.labelsize': 9.3, 'ytick.labelsize': 9.3,
    'legend.fontsize': 7.8, 'legend.frameon': True, 'legend.framealpha': 0.92, 'legend.edgecolor': '#cbd5e1',
    'axes.grid': True, 'grid.color': '#e2e8f0', 'grid.linestyle': '--', 'grid.linewidth': 0.7,
    'axes.spines.top': False, 'figure.facecolor': 'white', 'axes.facecolor': 'white',
    'savefig.bbox': 'tight', 'savefig.pad_inches': 0.15,
})
NAVY, BLUE, TEAL, CRIMSON, AMBER, SLATE = '#0f172a', '#1d4ed8', '#0f766e', '#b91c1c', '#b45309', '#475569'

from src.utils import (
    RHO_PB17LI_REF,
    SIGMA_PB17LI_REF,
    MU_PB17LI_MARTELLI,
    MU_PB17LI_SCHULZ,
    calc_hartmann_number,
    calc_hartmann_boundary_layer,
    calc_reynolds_number,
    calc_interaction_parameter,
    calc_mhd_pressure_drop,
)

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
FIG_DIR = os.path.join(ROOT, 'figures')
os.makedirs(FIG_DIR, exist_ok=True)

B0_REF, A_REF, U0_REF = 10.0, 0.1, 1.0
CW_COND, CW_FCI = 0.01, 0.0045203
ASPECT_RATIO = 1.0  # Square duct (b/a = 1)

Ha_exact = calc_hartmann_number(B0_REF, A_REF, SIGMA_PB17LI_REF, MU_PB17LI_MARTELLI)
Ha_schulz = calc_hartmann_number(B0_REF, A_REF, SIGMA_PB17LI_REF, MU_PB17LI_SCHULZ)
delta_H_um = calc_hartmann_boundary_layer(A_REF, Ha_exact) * 1e6
Re_exact = calc_reynolds_number(RHO_PB17LI_REF, U0_REF, A_REF, MU_PB17LI_MARTELLI)
N_exact = calc_interaction_parameter(Ha_exact, Re_exact)

dp_cond_10 = calc_mhd_pressure_drop(
    SIGMA_PB17LI_REF, U0_REF, B0_REF, c_w=CW_COND, regime='conducting', Ha=Ha_exact, aspect_ratio=ASPECT_RATIO
)
dp_fci_10 = calc_mhd_pressure_drop(
    SIGMA_PB17LI_REF, U0_REF, B0_REF, c_w=CW_FCI, regime='conducting', Ha=Ha_exact, aspect_ratio=ASPECT_RATIO
)
dp_ins_10 = calc_mhd_pressure_drop(
    SIGMA_PB17LI_REF, U0_REF, B0_REF, c_w=0.0, regime='insulating', Ha=Ha_exact, aspect_ratio=ASPECT_RATIO
)
dp_plate_10 = calc_mhd_pressure_drop(
    SIGMA_PB17LI_REF, U0_REF, B0_REF, c_w=CW_COND, regime='parallel_plate', Ha=Ha_exact
)
reduction_factor = dp_cond_10 / dp_ins_10

# --- FIGURE 1: Hartmann Boundary Layer & Exact Hunt/Shercliff Square-Duct Pressure Drop ---
fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(12.6, 5.0), dpi=300)

y_wall_um = np.logspace(-1, 5, 500)
for Ha_val, col, ls, lbl in [
    (500.0, SLATE, ':', r'Low-Ha Benchmark ($\mathrm{Ha}=500$, $\delta_H=200\ \mu$m)'),
    (Ha_schulz, BLUE, '--', rf'Schulz Eq. 8 ($\mathrm{{Ha}}={Ha_schulz:,.0f}$, $\delta_H={A_REF/Ha_schulz*1e6:.2f}\ \mu$m)'),
    (Ha_exact, CRIMSON, '-', rf'Mogahed Eq. 9 ($\mathrm{{Ha}}={Ha_exact:,.0f}$, $\delta_H={delta_H_um:.2f}\ \mu$m)'),
]:
    delta_um = (A_REF / Ha_val) * 1e6
    u_prof = 1.0 - np.exp(-y_wall_um / delta_um)
    ax1.semilogx(y_wall_um, u_prof, color=col, lw=2.3, ls=ls, label=lbl)

ax1.axvline(delta_H_um, color=CRIMSON, ls='-.', lw=1.3)
ax1.annotate(rf'$\delta_H = {delta_H_um:.2f}\ \mu$m' + '\n' + r'($a/\mathrm{Ha}$ at 10 T)',
             xy=(delta_H_um, 0.632), xytext=(18.0, 0.35), fontsize=8.4, fontweight='bold', color=CRIMSON,
             arrowprops=dict(arrowstyle='->', color=CRIMSON, lw=1.2),
             bbox=dict(boxstyle='round,pad=0.25', fc='white', ec=CRIMSON, alpha=0.92))
ax1.set_xlabel(r'Distance from Hartmann Wall $y$ ($\mu$m, log scale)')
ax1.set_ylabel(r'Normalized Velocity $u(y) / u_0$')
ax1.set_xlim(0.1, 1e5)
ax1.set_ylim(0, 1.08)
ax1.legend(loc='lower right', fontsize=7.8)
ax1.set_title('(a) Hartmann Boundary Layer Collapse (Pb-17Li, 723.15 K)')

B_sweep = np.linspace(1.0, 15.0, 80)
Ha_b = [calc_hartmann_number(b, A_REF, SIGMA_PB17LI_REF, MU_PB17LI_MARTELLI) for b in B_sweep]
dp_cond = [
    calc_mhd_pressure_drop(SIGMA_PB17LI_REF, U0_REF, b, c_w=CW_COND, regime='conducting', Ha=h, aspect_ratio=ASPECT_RATIO)
    for b, h in zip(B_sweep, Ha_b)
]
dp_fci = [
    calc_mhd_pressure_drop(SIGMA_PB17LI_REF, U0_REF, b, c_w=CW_FCI, regime='conducting', Ha=h, aspect_ratio=ASPECT_RATIO)
    for b, h in zip(B_sweep, Ha_b)
]
dp_ins = [
    calc_mhd_pressure_drop(SIGMA_PB17LI_REF, U0_REF, b, c_w=0.0, regime='insulating', Ha=h, aspect_ratio=ASPECT_RATIO)
    for b, h in zip(B_sweep, Ha_b)
]
dp_plate = [
    calc_mhd_pressure_drop(SIGMA_PB17LI_REF, U0_REF, b, c_w=CW_COND, regime='parallel_plate', Ha=h)
    for b, h in zip(B_sweep, Ha_b)
]

ax2.semilogy(B_sweep, dp_plate, color=SLATE, lw=1.6, ls=':', label=rf'Parallel-Plate Limit ($b/a\to\infty$): {dp_plate_10:.4f} MPa/m')
ax2.semilogy(B_sweep, dp_cond, color=CRIMSON, lw=2.5, label=rf'Hunt Square Duct ($c_w=0.01$): {dp_cond_10:.4f} MPa/m')
ax2.semilogy(B_sweep, dp_fci, color=AMBER, lw=2.4, ls='--', label=rf'Hunt Square Duct FCI ($c_w=0.00452$): {dp_fci_10:.4f} MPa/m')
ax2.semilogy(B_sweep, dp_ins, color=TEAL, lw=2.4, ls='-.', label=rf'Shercliff Square Duct ($c_w=0$): {dp_ins_10:.5f} MPa/m')

ax2.axvline(10.0, color=NAVY, ls=':', lw=1.3)
ax2.scatter([10.0, 10.0, 10.0], [dp_cond_10, dp_fci_10, dp_ins_10], color=NAVY, s=42, zorder=6)
ax2.annotate(f'{reduction_factor:.0f}x reduction\n(Hunt vs. Shercliff)', xy=(10.0, 0.03), xytext=(10.5, 0.018),
             fontsize=8.2, fontweight='bold', color=TEAL,
             bbox=dict(boxstyle='round,pad=0.25', fc='white', ec=TEAL, alpha=0.92))
ax2.set_xlabel(r'Transverse Magnetic Field $B_0$ (T)')
ax2.set_ylabel(r'MHD Pressure Gradient $|dP/dz|$ (MPa/m)')
ax2.set_xlim(1, 15)
ax2.set_ylim(1e-4, 4.0)
ax2.legend(loc='lower right', fontsize=7.5)
ax2.set_title(r'(b) Exact Hunt (1965) / Shercliff (1953) Square Duct ($b/a=1$)')

fig.suptitle(r'Paper IV: Exact Hunt/Shercliff Square-Duct Pb-17Li MHD (Martelli et al. 2019 Table 1, 723.15 K)',
             fontsize=11.8, fontweight='bold', y=1.02)
plt.tight_layout()
fig.savefig(os.path.join(FIG_DIR, 'figure1_300dpi.png'), dpi=300)
fig.savefig(os.path.join(FIG_DIR, 'figure1_vector.svg'), metadata=SVG_METADATA)
plt.close(fig)

# --- FIGURE 2: Hartmann Number & Stuart Interaction Parameter N Scaling ---
fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(12.2, 4.6), dpi=300)
Ha_mogahed_sweep = [calc_hartmann_number(b, A_REF, SIGMA_PB17LI_REF, MU_PB17LI_MARTELLI) for b in B_sweep]
Ha_schulz_sweep = [calc_hartmann_number(b, A_REF, SIGMA_PB17LI_REF, MU_PB17LI_SCHULZ) for b in B_sweep]
N_sweep = [calc_interaction_parameter(ha, Re_exact) for ha in Ha_mogahed_sweep]

ax1.fill_between(B_sweep, np.array(Ha_schulz_sweep) / 1e3, np.array(Ha_mogahed_sweep) / 1e3,
                 color='#dbeafe', alpha=0.75, label='Martelli (2019) Viscosity Band (Schulz Eq. 8 - Mogahed Eq. 9)')
ax1.plot(B_sweep, np.array(Ha_mogahed_sweep) / 1e3, color=NAVY, lw=2.4, label=r'Mogahed Eq. 9 ($\mu=0.824\ \mathrm{mPa\cdot s}$)')
ax1.plot(B_sweep, np.array(Ha_schulz_sweep) / 1e3, color=BLUE, lw=1.9, ls='--', label=r'Schulz Eq. 8 ($\mu=1.296\ \mathrm{mPa\cdot s}$)')
ax1.scatter([10.0], [Ha_exact / 1e3], color=CRIMSON, s=60, zorder=6)
ax1.annotate(f'10 T Baseline (Mogahed)\nHa = {Ha_exact:,.1f}', xy=(10.0, Ha_exact / 1e3), xytext=(3.6, 37.0),
             fontsize=8.3, fontweight='bold', color=CRIMSON,
             arrowprops=dict(arrowstyle='->', color=CRIMSON, lw=1.2),
             bbox=dict(boxstyle='round,pad=0.25', fc='white', ec=CRIMSON, alpha=0.92))
ax1.set_xlabel(r'Magnetic Field $B_0$ (T)')
ax1.set_ylabel(r'Hartmann Number $\mathrm{Ha}$ ($\times 10^3$)')
ax1.set_xlim(1, 15)
ax1.legend(loc='lower right', fontsize=7.6)
ax1.set_title('(a) Exact Hartmann Number Scaling (Martelli 2019 Table 1)')

ax2.plot(B_sweep, N_sweep, color=TEAL, lw=2.5, label=r'Interaction Parameter $N = \mathrm{Ha}^2 / \mathrm{Re}$')
ax2.scatter([10.0], [N_exact], color=CRIMSON, s=60, zorder=6)
ax2.annotate(f'10 T Baseline\nN = {N_exact:,.1f}\n' + rf'($\mathrm{{Re}} = {Re_exact/1e6:.2f}\times 10^6$)',
             xy=(10.0, N_exact), xytext=(2.8, 1350), fontsize=8.4, fontweight='bold', color=NAVY,
             arrowprops=dict(arrowstyle='->', color=NAVY, lw=1.2),
             bbox=dict(boxstyle='round,pad=0.25', fc='white', ec=NAVY, alpha=0.92))
ax2.set_xlabel(r'Magnetic Field $B_0$ (T)')
ax2.set_ylabel(r'Stuart Interaction Parameter $N$')
ax2.set_xlim(1, 15)
ax2.legend(loc='upper left', fontsize=8.2)
ax2.set_title(r'(b) Electromagnetic-to-Inertial Dominance ($N \gg 1$)')

fig.suptitle('Paper IV: Dimensionless MHD Similarity Parameters for Pb-17Li Blanket Channels',
             fontsize=12.0, fontweight='bold', y=1.02)
plt.tight_layout()
fig.savefig(os.path.join(FIG_DIR, 'figure2_300dpi.png'), dpi=300)
fig.savefig(os.path.join(FIG_DIR, 'figure2_vector.svg'), metadata=SVG_METADATA)
plt.close(fig)
print("Paper IV deterministic figures generated.")
