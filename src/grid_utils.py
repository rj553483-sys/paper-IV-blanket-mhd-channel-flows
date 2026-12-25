"""Monitor-function grids for defect runs: clustered at side walls and at crack edges."""
import numpy as np


def monitor_grid(n: int, monitor, lo: float = -1.0, hi: float = 1.0, nsamp: int = 200001) -> np.ndarray:
    x = np.linspace(lo, hi, nsamp)
    m = np.asarray(monitor(x), float)
    c = np.concatenate([[0.0], np.cumsum(0.5 * (m[1:] + m[:-1]) * np.diff(x))])
    targets = np.linspace(0.0, c[-1], n)
    g = np.interp(targets, c, x)
    g[0], g[-1] = lo, hi
    return g


def defect_z_grid(
    n: int,
    Ha: float,
    edges,
    wall_pts_side: float = 24.0,
    edge_width: float | None = None,
    edge_amp: float = 6.0,
) -> np.ndarray:
    """Cluster grid nodes near side-wall Shercliff layers and crack edges."""
    dS = 1.0 / np.sqrt(Ha)
    w_edge = edge_width if edge_width is not None else max(0.01, 0.5 * dS)
    A_wall = max(0.0, wall_pts_side - 1.0)

    def monitor(z):
        m = np.ones_like(z)
        m += A_wall * np.exp(-(1.0 - np.abs(z)) / dS)
        for e in edges:
            m += edge_amp * np.exp(-((z - e) / w_edge) ** 2)
        return m

    return monitor_grid(n, monitor)
