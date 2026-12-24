#!/usr/bin/env python3
"""Publication-grade figure generator for Paper IV: Pb-17Li Blanket MHD Channel Flows."""
import os, sys
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt

# Deterministic SVG output: stable element IDs across runs (matplotlib >= 3.x)
matplotlib.rcParams['svg.hashsalt'] = 'paper-IV-blanket-mhd-channel-flows'
SVG_METADATA = {'Date': None, 'Creator': None}
import numpy as np

plt.rcParams.update({
    'font.family': 'DejaVu Sans', 'font.size': 10, 'axes.titlesize': 11.5, 'axes.titleweight': 'bold',
    'axes.labelsize': 10.5, 'axes.labelweight': 'bold', 'xtick.labelsize': 9.5, 'ytick.labelsize': 9.5,
    'legend.fontsize': 8.3, 'legend.frameon': True, 'legend.framealpha': 0.92, 'legend.edgecolor': '#cbd5e1',
    'axes.grid': True, 'grid.color': '#e2e8f0', 'grid.linestyle': '--', 'grid.linewidth': 0.7,
    'axes.spines.top': False, 'figure.facecolor': 'white', 'axes.facecolor': 'white',
    'savefig.bbox': 'tight', 'savefig.pad_inches': 0.15,
})
NAVY, BLUE, TEAL, CRIMSON, AMBER, SLATE = '#0f172a', '#1d4ed8', '#0f766e', '#b91c1c', '#b45309', '#475569'

from src.utils import (
    RHO_PB17LI_REF, SIGMA_PB17LI_REF, MU_PB17LI_MARTELLI,
    calc_hartmann_number, calc_hartmann_boundary_layer,
    calc_reynolds_number, calc_interaction_parameter
)

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
FIG_DIR = os.path.join(ROOT, 'figures')
os.makedirs(FIG_DIR, exist_ok=True)

B0_REF, A_REF, U0_REF = 10.0, 0.1, 1.0
CW_COND, CW_FCI = 0.01, 0.00452

Ha_exact = calc_hartmann_number(B0_REF, A_REF, SIGMA_PB17LI_REF, MU_PB17LI_MARTELLI)
delta_H_um = calc_hartmann_boundary_layer(A_REF, Ha_exact) * 1e6
Re_exact = calc_reynolds_number(RHO_PB17LI_REF, U0_REF, A_REF, MU_PB17LI_MARTELLI)
N_exact = calc_interaction_parameter(Ha_exact, Re_exact)

def dp_dz_conducting(b, cw):
    return (SIGMA_PB17LI_REF * U0_REF * b**2 * (cw / (1.0 + cw))) / 1e6

def dp_dz_insulating(b):
    ha = calc_hartmann_number(b, A_REF, SIGMA_PB17LI_REF, MU_PB17LI_MARTELLI)
    return (SIGMA_PB17LI_REF * U0_REF * b**2 / ha) / 1e6

# --- FIGURE 1: Hartmann Velocity Profile & Smolentsev Pressure Drop Regimes ---
fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(12.4, 4.9), dpi=300)

y_wall_um = np.logspace(-1, 5, 500)
for Ha_val, col, ls, lbl in [
    (500.0, SLATE, ':', r'Low-Ha Benchmark ($\mathrm{Ha}=500$, $\delta_H=200\ \mu$m)'),
    (10000.0, BLUE, '--', r'Intermediate ($\mathrm{Ha}=10^4$, $\delta_H=10.0\ \mu$m)'),
    (Ha_exact, CRIMSON, '-', rf'Exact Reactor ($\mathrm{{Ha}}={Ha_exact:,.1f}$, $\delta_H={delta_H_um:.2f}\ \mu$m)'),
]:
    delta_um = (A_REF / Ha_val) * 1e6
    u_prof = 1.0 - np.exp(-y_wall_um / delta_um)
    ax1.semilogx(y_wall_um, u_prof, color=col, lw=2.4, ls=ls, label=lbl)

ax1.axvline(delta_H_um, color=CRIMSON, ls='-.', lw=1.4)
ax1.annotate(rf'$\delta_H = {delta_H_um:.2f}\ \mu$m' + '\n' + r'($a/\mathrm{Ha}$ at 10 T)',
             xy=(delta_H_um, 0.632), xytext=(18.0, 0.35), fontsize=8.5, fontweight='bold', color=CRIMSON,
             arrowprops=dict(arrowstyle='->', color=CRIMSON, lw=1.2),
             bbox=dict(boxstyle='round,pad=0.25', fc='white', ec=CRIMSON, alpha=0.92))
ax1.set_xlabel(r'Distance from Hartmann Wall $y$ ($\mu$m, log scale)')
ax1.set_ylabel(r'Normalized Velocity $u(y) / u_0$')
ax1.set_xlim(0.1, 1e5)
ax1.set_ylim(0, 1.08)
ax1.legend(loc='lower right', fontsize=8.0)
ax1.set_title('(a) Hartmann Boundary Layer Collapse (Pb-17Li, 723 K)')

B_sweep = np.linspace(1.0, 15.0, 200)
dp_cond = [dp_dz_conducting(b, CW_COND) for b in B_sweep]
dp_fci = [dp_dz_conducting(b, CW_FCI) for b in B_sweep]
dp_ins = [dp_dz_insulating(b) for b in B_sweep]

ax2.semilogy(B_sweep, dp_cond, color=CRIMSON, lw=2.5, label=r'Conducting Wall ($c_w=0.01$): 0.9901 MPa/m')
ax2.semilogy(B_sweep, dp_fci, color=AMBER, lw=2.5, ls='--', label=r'SiC FCI Wall ($c_w=0.00452$): 0.4500 MPa/m')
ax2.semilogy(B_sweep, dp_ins, color=TEAL, lw=2.5, ls='-.', label=r'Insulating Shercliff ($c_w=0$): 0.00367 MPa/m')

ax2.axvline(10.0, color=NAVY, ls=':', lw=1.4)
ax2.scatter([10.0, 10.0, 10.0], [dp_dz_conducting(10.0, CW_COND), dp_dz_conducting(10.0, CW_FCI), dp_dz_insulating(10.0)],
            color=NAVY, s=45, zorder=6)
ax2.annotate(r'$270\times$ reduction' + '\nvia insulation', xy=(10.0, 0.04), xytext=(10.7, 0.025),
             fontsize=8.3, fontweight='bold', color=TEAL,
             bbox=dict(boxstyle='round,pad=0.25', fc='white', ec=TEAL, alpha=0.92))
ax2.set_xlabel(r'Transverse Magnetic Field $B_0$ (T)')
ax2.set_ylabel(r'MHD Pressure Gradient $|dP/dz|$ (MPa/m)')
ax2.set_xlim(1, 15)
ax2.set_ylim(1e-4, 5.0)
ax2.legend(loc='lower right', fontsize=8.0)
ax2.set_title(r'(b) Smolentsev MHD Pressure-Gradient Regimes ($u_0=1$ m/s)')

fig.suptitle(r'Paper IV: High-Hartmann Pb-17Li Blanket MHD ($\mu=1.35\times 10^{-3}$ Pa$\cdot$s, Martelli et al. 2019)',
             fontsize=12.2, fontweight='bold', y=1.02)
plt.tight_layout()
fig.savefig(os.path.join(FIG_DIR, 'figure1_300dpi.png'), dpi=300)
fig.savefig(os.path.join(FIG_DIR, 'figure1_vector.svg'), metadata=SVG_METADATA)
plt.close(fig)

# --- FIGURE 2: Hartmann Number & Stuart Interaction Parameter N Scaling ---
fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(12.2, 4.6), dpi=300)
Ha_sweep = [calc_hartmann_number(b, A_REF, SIGMA_PB17LI_REF, MU_PB17LI_MARTELLI) for b in B_sweep]
N_sweep = [calc_interaction_parameter(ha, Re_exact) for ha in Ha_sweep]

ax1.plot(B_sweep, np.array(Ha_sweep)/1e3, color=NAVY, lw=2.5, label=r'$\mathrm{Ha} = B_0 a \sqrt{\sigma / \mu}$')
ax1.axhspan(25.0, 31.623, color='#eff6ff', alpha=0.8, label='Literature Band (25,000–31,623)')
ax1.scatter([10.0], [Ha_exact/1e3], color=CRIMSON, s=60, zorder=6)
ax1.annotate(f'Baseline (10 T)\nHa = {Ha_exact:,.1f}', xy=(10.0, Ha_exact/1e3), xytext=(4.2, 33.5),
             fontsize=8.5, fontweight='bold', color=CRIMSON,
             arrowprops=dict(arrowstyle='->', color=CRIMSON, lw=1.2),
             bbox=dict(boxstyle='round,pad=0.25', fc='white', ec=CRIMSON, alpha=0.92))
ax1.set_xlabel(r'Magnetic Field $B_0$ (T)')
ax1.set_ylabel(r'Hartmann Number $\mathrm{Ha}$ ($\times 10^3$)')
ax1.set_xlim(1, 15)
ax1.legend(loc='lower right', fontsize=8.2)
ax1.set_title('(a) Exact Hartmann Number Scaling')

ax2.plot(B_sweep, N_sweep, color=TEAL, lw=2.5, label=r'Interaction Parameter $N = \mathrm{Ha}^2 / \mathrm{Re}$')
ax2.scatter([10.0], [N_exact], color=CRIMSON, s=60, zorder=6)
ax2.annotate(f'10 T Baseline\n$N = {N_exact:,.1f}$\n' + r'($\mathrm{Re} = 6.89\times 10^5$)',
             xy=(10.0, N_exact), xytext=(3.0, 1650), fontsize=8.5, fontweight='bold', color=NAVY,
             arrowprops=dict(arrowstyle='->', color=NAVY, lw=1.2),
             bbox=dict(boxstyle='round,pad=0.25', fc='white', ec=NAVY, alpha=0.92))
ax2.set_xlabel(r'Magnetic Field $B_0$ (T)')
ax2.set_ylabel(r'Stuart Interaction Parameter $N$')
ax2.set_xlim(1, 15)
ax2.legend(loc='upper left', fontsize=8.2)
ax2.set_title(r'(b) Electromagnetic-to-Inertial Dominance ($N \gg 1$)')

fig.suptitle('Paper IV: Dimensionless MHD Similarity Parameters for Pb-17Li Blanket Channels',
             fontsize=12.2, fontweight='bold', y=1.02)
plt.tight_layout()
fig.savefig(os.path.join(FIG_DIR, 'figure2_300dpi.png'), dpi=300)
fig.savefig(os.path.join(FIG_DIR, 'figure2_vector.svg'), metadata=SVG_METADATA)
plt.close(fig)
print("Paper IV figures generated.")
