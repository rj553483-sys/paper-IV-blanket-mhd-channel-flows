"""
Genuine 2D PDE solver for steady, fully developed, inductionless MHD flow in a
rectangular duct, on a boundary-layer-clustered tensor-product grid, solved with
a sparse direct factorization (scipy.sparse.linalg.splu / spsolve).

Coordinates
-----------
(y, z) in [-1, 1] x [-1, 1].  y is parallel to the applied magnetic field
(Hartmann walls at y = +/-1); z is perpendicular to it (side walls at z = +/-1).
Lengths are scaled by the Hartmann-wall half-distance a.

Equations (velocity scaled by a^2 * G / mu, where G = -dp/dx > 0)
-----------------------------------------------------------------
    Lap u + Ha(z) * db/dy = -1
    Lap b + Ha(z) * du/dy =  0

This scaling makes the driving term exactly -1, so the flow rate is an output.
With u_bulk the cross-sectional mean velocity, the Paper IV pressure-gradient
factor is
    K = (-dp/dx) / (sigma * u_bulk * B0^2) = (4 / Q) / Ha_ref^2 ,
    Q = ∬ u dy dz ,
because u_bulk = (Q/4) * a^2 G / mu and Ha_ref^2 = sigma B0^2 a^2 / mu.
(The quantity 4/Q itself is G * a^2 / (mu * u_bulk), i.e. Ha_ref^2 * K.)

Induced-field scaling: b_dim = b * mu0 * G * a^2 * sqrt(sigma/mu).
With that scaling the currents are
    j_z = -(G a sqrt(sigma/mu)) * db/dy ,   j_y = (G a sqrt(sigma/mu)) * db/dz .

Boundary conditions
-------------------
u = 0 on every wall.
Side walls z = +/-1: b = 0 (insulating, Hunt Case II).
Hartmann walls y = +/-1: thin-wall condition, written with the OUTWARD normal,
    db/dn + b / c_w(z) = 0      (c_w > 0)
    b = 0                      (c_w = 0, insulating limit)
For c_w varying along the wall the underlying integrated sheet condition is
    -/+ c_w(z) db/dy = b      (top / bottom),
which is the form obtained by integrating wall-current conservation from an
insulating side wall (corner sheet current = 0). It is identical to the task
statement wherever c_w > 0 and stays well-defined if c_w passes through 0.

Spatially varying applied field B0(z) = B0 (1 + alpha z): Ha(z) = Ha0 (1 + alpha z).
The derivation (curl of Ohm's law) gives no extra term when B depends only on z,
because the curl involves d/dy of (u * B).
"""
from __future__ import annotations

import math
from dataclasses import dataclass, field

import numpy as np
import scipy.sparse as sp
import scipy.sparse.linalg as spla


# ---------------------------------------------------------------------------
# Grid
# ---------------------------------------------------------------------------

def clustered_coordinates(n: int, beta: float) -> np.ndarray:
    """n points in [-1, 1], symmetric, clustered at both ends by a tanh map.

    beta = 0 gives a uniform grid. Larger beta clusters more strongly.
    """
    if n < 5:
        raise ValueError("need at least 5 points")
    xi = np.linspace(-1.0, 1.0, n)
    if beta <= 0.0:
        x = xi
    else:
        x = np.tanh(beta * xi) / np.tanh(beta)
    x[0], x[-1] = -1.0, 1.0
    # enforce exact symmetry
    x = 0.5 * (x - x[::-1])
    x[0], x[-1] = -1.0, 1.0
    return x


def beta_for_wall_spacing(n: int, target_h: float) -> float:
    """Smallest beta >= 0 such that the wall spacing of clustered_coordinates
    is <= target_h. Returns 0 if the uniform grid already suffices."""
    h_uniform = 2.0 / (n - 1)
    if target_h >= h_uniform:
        return 0.0
    lo, hi = 0.0, 1.0
    while clustered_coordinates(n, hi)[1] - clustered_coordinates(n, hi)[0] > target_h:
        hi *= 1.5
        if hi > 60:
            raise RuntimeError("required stretching is extreme")
    for _ in range(80):
        mid = 0.5 * (lo + hi)
        if clustered_coordinates(n, mid)[1] - clustered_coordinates(n, mid)[0] > target_h:
            lo = mid
        else:
            hi = mid
    return hi


def choose_stretching(ny: int, Ha: float, nz: int | None = None,
                      pts_hartmann: float = 6.0, pts_side: float = 12.0):
    """Pick beta_y (Hartmann layers, thickness 1/Ha) and beta_z (side layers,
    thickness 1/sqrt(Ha)). Side walls also carry Hartmann-type layers when the
    field is wall-parallel there, but for B along y the side layers are
    Shercliff layers of thickness Ha^-1/2."""
    Ha = float(Ha)
    dH = 1.0 / Ha
    dS = 1.0 / math.sqrt(Ha)
    nz = ny if nz is None else nz
    beta_y = beta_for_wall_spacing(ny, dH / pts_hartmann)
    beta_z = beta_for_wall_spacing(nz, dS / pts_side)
    return beta_y, beta_z


# ---------------------------------------------------------------------------
# Non-uniform finite-difference operators (second order)
# ---------------------------------------------------------------------------

def fd_weights_1d(x: np.ndarray):
    """Return diagonals for interior first and second derivatives on a
    non-uniform grid, plus one-sided first-derivative weights at both ends.

    Interior, node i, h_m = x_i - x_{i-1}, h_p = x_{i+1} - x_i:
      f'  = -h_p/(h_m (h_m+h_p)) f_{i-1} + (h_p-h_m)/(h_m h_p) f_i + h_m/(h_p (h_m+h_p)) f_{i+1}
      f'' = 2/(h_m+h_p) [ f_{i-1}/h_m - f_i (1/h_m + 1/h_p) + f_{i+1}/h_p ]
    """
    x = np.asarray(x, float)
    n = len(x)
    hm = x[1:-1] - x[:-2]
    hp = x[2:] - x[1:-1]
    d1_m = -hp / (hm * (hm + hp))
    d1_0 = (hp - hm) / (hm * hp)
    d1_p = hm / (hp * (hm + hp))
    d2_m = 2.0 / (hm + hp) / hm
    d2_0 = -2.0 / (hm + hp) * (1.0 / hm + 1.0 / hp)
    d2_p = 2.0 / (hm + hp) / hp

    # one-sided first derivative at left end (nodes 0,1,2), second order
    h1 = x[1] - x[0]
    h2 = x[2] - x[1]
    left = np.array([
        -(2 * h1 + h2) / (h1 * (h1 + h2)),
        (h1 + h2) / (h1 * h2),
        -h1 / (h2 * (h1 + h2)),
    ])
    # right end (nodes n-1, n-2, n-3): mirror
    h1r = x[-1] - x[-2]
    h2r = x[-2] - x[-3]
    right = np.array([
        (2 * h1r + h2r) / (h1r * (h1r + h2r)),
        -(h1r + h2r) / (h1r * h2r),
        h1r / (h2r * (h1r + h2r)),
    ])
    return dict(d1=(d1_m, d1_0, d1_p), d2=(d2_m, d2_0, d2_p), left=left, right=right)


# ---------------------------------------------------------------------------
# Solver
# ---------------------------------------------------------------------------

@dataclass
class DuctSolution:
    y: np.ndarray
    z: np.ndarray
    u: np.ndarray            # shape (ny, nz), velocity for unit driving term
    b: np.ndarray
    Ha_ref: float
    Q: float                 # ∬ u dy dz
    K: float                 # Paper IV pressure-gradient factor
    Kp_4_over_Q: float       # 4/Q = Ha_ref^2 * K
    beta_y: float
    beta_z: float
    meta: dict = field(default_factory=dict)

    @property
    def u_bulk_scaled(self) -> np.ndarray:
        """Velocity normalized by the bulk (mean) velocity."""
        return self.u / (self.Q / 4.0)


def _trapz_weights(x: np.ndarray) -> np.ndarray:
    w = np.zeros_like(x)
    w[1:-1] = 0.5 * (x[2:] - x[:-2])
    w[0] = 0.5 * (x[1] - x[0])
    w[-1] = 0.5 * (x[-1] - x[-2])
    return w


def solve_duct(
    Ha: float,
    n: int | None = None,
    ny: int | None = None,
    nz: int | None = None,
    c_w_top=0.0,
    c_w_bottom=None,
    beta_y: float | None = None,
    beta_z: float | None = None,
    alpha: float = 0.0,
    pts_hartmann: float = 6.0,
    pts_side: float = 12.0,
    side_walls: str = "insulating",
    z_coords: np.ndarray | None = None,
    y_coords: np.ndarray | None = None,
) -> DuctSolution:
    """Solve the coupled 2D MHD duct problem.

    Ha : reference Hartmann number Ha0 (field at z = 0).
    c_w_top : float or callable(z) -> array, Hartmann-wall conductance ratio on y=+1.
    c_w_bottom : same for y=-1; defaults to c_w_top.
    alpha : transverse field gradient, Ha(z) = Ha * (1 + alpha z).
    n : points per direction if ny/nz not given.
    """
    if side_walls != "insulating":
        raise NotImplementedError("only insulating side walls (Hunt Case II) are implemented")
    ny = ny or n
    nz = nz or n
    if ny is None or nz is None:
        raise ValueError("grid size required")
    Ha = float(Ha)
    if c_w_bottom is None:
        c_w_bottom = c_w_top

    if beta_y is None or beta_z is None:
        by, bz = choose_stretching(ny, Ha * (1 + abs(alpha)), nz=nz, pts_hartmann=pts_hartmann, pts_side=pts_side)
        beta_y = by if beta_y is None else beta_y
        beta_z = bz if beta_z is None else beta_z

    y = clustered_coordinates(ny, beta_y)
    z = clustered_coordinates(nz, beta_z)
    # Optional caller-supplied coordinates (e.g. grids clustered at a defect).
    if y_coords is not None:
        y = np.asarray(y_coords, float)
        ny = len(y)
    if z_coords is not None:
        z = np.asarray(z_coords, float)
        nz = len(z)
    if np.any(np.diff(y) <= 0) or np.any(np.diff(z) <= 0):
        raise ValueError("coordinates must be strictly increasing")
    wy = fd_weights_1d(y)
    wz = fd_weights_1d(z)

    N = ny * nz

    def idx(i, j):
        return i * nz + j

    # local Ha on each z node
    Ha_z = Ha * (1.0 + alpha * z)
    if np.any(Ha_z <= 0):
        raise ValueError("Ha(z) must stay positive")

    def cw_values(cw):
        if callable(cw):
            v = np.asarray(cw(z), float)
        else:
            v = np.full(nz, float(cw))
        if np.any(v < 0):
            raise ValueError("c_w must be >= 0")
        return v

    cw_top = cw_values(c_w_top)
    cw_bot = cw_values(c_w_bottom)

    rows, cols, vals = [], [], []
    rhs = np.zeros(2 * N)

    def add(r, c, v):
        rows.append(r)
        cols.append(c)
        vals.append(v)

    d2y_m, d2y_0, d2y_p = wy["d2"]
    d2z_m, d2z_0, d2z_p = wz["d2"]
    d1y_m, d1y_0, d1y_p = wy["d1"]

    for i in range(ny):
        for j in range(nz):
            k = idx(i, j)
            ru = k
            rb = N + k
            boundary = i == 0 or i == ny - 1 or j == 0 or j == nz - 1
            if boundary:
                # u = 0
                add(ru, k, 1.0)
                on_side = (j == 0 or j == nz - 1)
                if on_side:
                    # insulating side wall (also corners): b = 0
                    add(rb, N + k, 1.0)
                    continue
                # Hartmann wall, interior in z
                top = i == ny - 1
                cw = cw_top[j] if top else cw_bot[j]
                if cw == 0.0:
                    add(rb, N + k, 1.0)
                    continue
                if np.isinf(cw):
                    # perfectly conducting Hartmann wall: db/dy = 0
                    if top:
                        wts = wy["right"]
                        nodes = (ny - 1, ny - 2, ny - 3)
                    else:
                        wts = wy["left"]
                        nodes = (0, 1, 2)
                    for nd, wt in zip(nodes, wts):
                        add(rb, N + idx(nd, j), wt)
                    continue
                # integrated thin-wall condition:  -s * c_w * db/dy = b
                # top s=+1 (outward +y):  -c_w db/dy = b
                # bottom s=-1 (outward -y): +c_w db/dy = b
                if top:
                    wts = wy["right"]  # derivative at node ny-1 using ny-1, ny-2, ny-3
                    nodes = (ny - 1, ny - 2, ny - 3)
                    s = +1.0
                else:
                    wts = wy["left"]
                    nodes = (0, 1, 2)
                    s = -1.0
                # b + s * c_w * db/dy = 0
                add(rb, N + idx(nodes[0], j), 1.0 + s * cw * wts[0])
                add(rb, N + idx(nodes[1], j), s * cw * wts[1])
                add(rb, N + idx(nodes[2], j), s * cw * wts[2])
                continue

            # interior: Lap u + Ha db/dy = -1
            ii = i - 1  # index into interior weight arrays
            jj = j - 1
            # y second derivative
            add(ru, idx(i - 1, j), d2y_m[ii])
            add(ru, idx(i, j), d2y_0[ii] + d2z_0[jj])
            add(ru, idx(i + 1, j), d2y_p[ii])
            add(ru, idx(i, j - 1), d2z_m[jj])
            add(ru, idx(i, j + 1), d2z_p[jj])
            # Ha db/dy
            Hl = Ha_z[j]
            add(ru, N + idx(i - 1, j), Hl * d1y_m[ii])
            add(ru, N + idx(i, j), Hl * d1y_0[ii])
            add(ru, N + idx(i + 1, j), Hl * d1y_p[ii])
            rhs[ru] = -1.0

            # Lap b + Ha du/dy = 0
            add(rb, N + idx(i - 1, j), d2y_m[ii])
            add(rb, N + idx(i, j), d2y_0[ii] + d2z_0[jj])
            add(rb, N + idx(i + 1, j), d2y_p[ii])
            add(rb, N + idx(i, j - 1), d2z_m[jj])
            add(rb, N + idx(i, j + 1), d2z_p[jj])
            add(rb, idx(i - 1, j), Hl * d1y_m[ii])
            add(rb, idx(i, j), Hl * d1y_0[ii])
            add(rb, idx(i + 1, j), Hl * d1y_p[ii])

    A = sp.coo_matrix((vals, (rows, cols)), shape=(2 * N, 2 * N)).tocsc()
    sol = spla.spsolve(A, rhs)
    u = sol[:N].reshape(ny, nz)
    b = sol[N:].reshape(ny, nz)

    wy_int = _trapz_weights(y)
    wz_int = _trapz_weights(z)
    Q = float(wy_int @ u @ wz_int)
    Kp = 4.0 / Q
    K = Kp / Ha ** 2
    return DuctSolution(y=y, z=z, u=u, b=b, Ha_ref=Ha, Q=Q, K=K, Kp_4_over_Q=Kp,
                        beta_y=beta_y, beta_z=beta_z,
                        meta=dict(ny=ny, nz=nz, alpha=alpha))


def current_densities(sol: DuctSolution):
    """Dimensionless currents in units of G*a*sqrt(sigma/mu):
        jz = -db/dy,  jy = db/dz.
    Derivatives by the same second-order non-uniform stencils (one-sided at walls).
    """
    y, z, b = sol.y, sol.z, sol.b
    ny, nz = b.shape
    wy = fd_weights_1d(y)
    wz = fd_weights_1d(z)
    dbdy = np.zeros_like(b)
    dbdz = np.zeros_like(b)
    d1y_m, d1y_0, d1y_p = wy["d1"]
    dbdy[1:-1, :] = d1y_m[:, None] * b[:-2, :] + d1y_0[:, None] * b[1:-1, :] + d1y_p[:, None] * b[2:, :]
    wl = wy["left"]
    dbdy[0, :] = wl[0] * b[0] + wl[1] * b[1] + wl[2] * b[2]
    wr = wy["right"]
    dbdy[-1, :] = wr[0] * b[-1] + wr[1] * b[-2] + wr[2] * b[-3]
    d1z_m, d1z_0, d1z_p = wz["d1"]
    dbdz[:, 1:-1] = d1z_m[None, :] * b[:, :-2] + d1z_0[None, :] * b[:, 1:-1] + d1z_p[None, :] * b[:, 2:]
    wl = wz["left"]
    dbdz[:, 0] = wl[0] * b[:, 0] + wl[1] * b[:, 1] + wl[2] * b[:, 2]
    wr = wz["right"]
    dbdz[:, -1] = wr[0] * b[:, -1] + wr[1] * b[:, -2] + wr[2] * b[:, -3]
    return dbdz, -dbdy  # jy, jz


def pressure_drop_MPa_per_m(K: float, sigma: float, u0: float, B0: float) -> float:
    return sigma * u0 * B0 ** 2 * K / 1e6
