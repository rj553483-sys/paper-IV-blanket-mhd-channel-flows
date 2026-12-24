# Shercliff-Hartmann MHD Velocity Profiles and Pressure Drop Characteristics in Liquid Metal Divertor Channels

**Paper IV Open-Science Computational Repository**  
**Author:** Jacob James Rasmussen (ORCID: 0009-0009-7084-6523)  
**Target Journal:** *Fusion Engineering and Design* (Elsevier — Traditional No-Fee Subscription Publishing Model)

---

## 1. Executive Summary & Physics Overview

This repository provides open-source, high-fidelity numerical solvers, analytical derivations, and benchmark datasets for magnetohydrodynamic (MHD) liquid metal flows in high-field fusion reactor divertor and blanket channels (Pb-17Li eutectic fluid).

Under extreme transverse magnetic fields ($B_0 = 10\text{ T}$), Lorentz forces ($\mathbf{J} \times \mathbf{B}$) reshape parabolic velocity profiles into flattened slug-flow cores bounded by ultra-thin Hartmann boundary layers ($\delta_H \sim 3.2\text{--}4.0\,\mu\text{m}$).

### Key MHD Governing Equations

1. **Hartmann Number ($Ha$):**
   $$Ha = B_0 a \sqrt{\frac{\sigma}{\mu}}$$
   *Measures the ratio of electromagnetic Lorentz forces to viscous forces. With Pb-17Li thermophysical properties from Martelli et al. (2019, Fusion Eng. Des. 138, 183, doi:10.1016/j.fusengdes.2018.11.028), $\mu(723\text{ K}) = 1.35 \times 10^{-3}\text{ Pa}\cdot\text{s}$ ($+35\%$ relative to the simplified $1.0 \times 10^{-3}\text{ Pa}\cdot\text{s}$), giving $Ha = 27{,}216.6$ (physical range $25{,}000\text{--}31{,}623$ across $650\text{--}850\text{ K}$).*

2. **Interaction Parameter / Stuart Number ($N$):**
   $$N = \frac{Ha^2}{Re} = \frac{\sigma B_0^2 a}{\rho u_0} = 1075.3$$

3. **Hartmann Boundary Layer Thickness ($\delta_H$):**
   $$\delta_H = \frac{a}{Ha} = 3.67\,\mu\text{m} \quad (\text{range } 3.16\text{--}4.00\,\mu\text{m})$$

4. **MHD Pressure Drop Gradient ($dP/dz$) — Conducting vs. Insulating Wall Regimes** (Smolentsev et al. 2010, *Fusion Eng. Des.* 85, 1107; 2018, *Fusion Eng. Des.* 135, 314):
   - **Bare conducting wall ($c_w = 0.01$):**
     $$\frac{dP}{dz} = \sigma u_0 B_0^2 \left(\frac{c_w}{1 + c_w}\right) = 0.9901\text{ MPa/m}$$
   - **FCI-mitigated conducting wall ($c_{w,\text{eff}} = 0.00452$, e.g. SiC flow-channel insert):**
     $$\frac{dP}{dz} = 0.4500\text{ MPa/m}$$
   - **Fully insulating-wall (Shercliff) limit ($c_w = 0$):**
     $$\frac{dP}{dz} = \frac{\sigma u_0 B_0^2}{Ha} = 0.00367\text{ MPa/m}\;(3.67\text{ kPa/m})$$

---

## 2. Self-Consistent Operational Parameters (Pb-17Li at 723 K / 450 °C)

| Parameter / Metric | Symbol / Formula | Value | Physical Unit |
| :--- | :--- | :--- | :--- |
| **Hartmann Number (Physical)** | $Ha = B_0 a \sqrt{\sigma/\mu}$ | **27,216.6** (range 25,000–31,623) | Dimensionless |
| **Reynolds Number** | $Re = \rho u_0 a / \mu$ | **688,889** | Dimensionless |
| **Interaction Parameter** | $N = Ha^2 / Re$ | **1,075.3** | Dimensionless |
| **Half-Channel Width** | $a$ | **0.10** | $\text{m}$ |
| **Magnetic Field Strength** | $B_0$ | **10.0** | $\text{T}$ |
| **Bulk Fluid Velocity** | $u_0$ | **1.0** | $\text{m/s}$ |
| **Hartmann Boundary Layer** | $\delta_H = a / Ha$ | **3.67** (range 3.16–4.00) | $\mu\text{m}$ |
| **MHD Pressure Drop (Conducting, $c_w=0.01$)** | $dP/dz$ | **0.9901** | $\text{MPa/m}$ |
| **MHD Pressure Drop (FCI-Mitigated, $c_{w,\text{eff}}=0.00452$)** | $dP/dz$ | **0.4500** | $\text{MPa/m}$ |
| **MHD Pressure Drop (Insulating Wall, $c_w=0$)** | $dP/dz$ | **0.00367** | $\text{MPa/m}$ |
| **Fluid Density (Pb-17Li)** | $\rho$ | **9,300.0** | $\text{kg/m}^3$ |
| **Electrical Conductivity** | $\sigma$ | **$1.0 \times 10^6$** | $\text{S/m}$ |
| **Dynamic Viscosity (Martelli et al. 2019, 723 K)** | $\mu$ | **$1.35 \times 10^{-3}$** | $\text{Pa}\cdot\text{s}$ |

---

## 3. Running Tests & Regenerating Artifacts

```bash
pytest -v
python src/solver.py .
```

## 4. References

- Martelli, D., Venturini, A., & Utili, M. (2019). Literature review of lead-lithium thermophysical properties. *Fusion Engineering and Design*, 138, 183–195. doi:10.1016/j.fusengdes.2018.11.028
- Smolentsev, S., Moreau, R., Bühler, L., & Mistrangelo, C. (2010). MHD thermofluid issues of liquid-metal blankets: Phenomena and advances. *Fusion Engineering and Design*, 85(7–9), 1107–1112.
- Smolentsev, S., et al. (2018). MHD and heat transfer issues in liquid metal blankets. *Fusion Engineering and Design*, 135, 314–322.
