"""Viana et al.'s (2003) universal correlation for a Taylor bubble's rise
velocity (task 0079; RESEARCH §7.10): Fr = U/√(gD) from the buoyancy
Reynolds number R = √(D³g(ρl−ρg)ρl)/μ and Eo = ρl g D²/σ."""
from __future__ import annotations

import math

#: (a, b, c, d) of L[Eo; …] for A, B and C, and m (G = m/C), from the abstract
A_, B_, C_ = (0.34, 14.793, -3.06, 0.58), (31.08, 29.868, -1.96, -0.49), \
    (-1.45, 24.867, -9.93, -0.094)
M = -1.0295


def logistic(x: float, a: float, b: float, c: float, d: float) -> float:
    """The logistic dose curve L[x; a, b, c, d] = a/(1 + (x/b)^c)^d."""
    return a / (1 + (x / b) ** c) ** d


def froude(r: float, eo: float) -> float:
    """Fr(R, Eo), the universal correlation."""
    a, b, c = logistic(eo, *A_), logistic(eo, *B_), logistic(eo, *C_)
    return a / (1 + (r / b) ** c) ** (M / c)


def froude_large_r(eo: float) -> float:
    """The paper's form for R > 200."""
    return 0.34 / (1 + 3805 / eo ** 3.06) ** 0.58


def froude_small_r(r: float, eo: float) -> float:
    """The paper's form for R < 10."""
    return 9.494e-3 / (1 + 6197 / eo ** 2.561) ** 0.5793 * r ** 1.026


def numbers(d: float, rho_l: float, rho_g: float, mu: float, sigma: float,
            g: float = 9.81) -> tuple[float, float]:
    """(R, Eo) of a tube of diameter *d*."""
    return (math.sqrt(d ** 3 * g * (rho_l - rho_g) * rho_l) / mu,
            rho_l * g * d ** 2 / sigma)
