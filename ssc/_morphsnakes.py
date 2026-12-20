# SPDX-License-Identifier: BSD-3-Clause
# Copyright (c) 2013-2015, P. M. Neila (upstream MorphSnakes)
# SSC adaptations Copyright (c) 2026, Norbert G. Gyenge
# See THIRD_PARTY_NOTICES.md for the full BSD-3-Clause notice.
"""Morphological Chan-Vese active contours (2D).

Reduced from the ``morphsnakes`` module by P. Marquez Neila
(https://github.com/pmneila/morphsnakes), which implements

    Marquez-Neila, P., Baumela, L., Alvarez, L., "A morphological approach to
    curvature-based evolution of curves and surfaces", IEEE TPAMI, 2013.

Only the pieces SSC uses are kept (2D, MorphACWE). The algorithm is unchanged;
the alternating curvature operator is local to each evolution for repeatable
results across calls.
"""

import numpy as np
from scipy.ndimage import binary_dilation, binary_erosion

# Structuring elements of the SI / IS operators (2D).
_P2 = [np.eye(3), np.array([[0, 1, 0]] * 3), np.flipud(np.eye(3)), np.rot90([[0, 1, 0]] * 3)]


def _si(u):
    return np.max([binary_erosion(u, p) for p in _P2], axis=0).astype(float)


def _is(u):
    return np.min([binary_dilation(u, p) for p in _P2], axis=0).astype(float)


def evolve(data, init_mask, iterations=100, smoothing=0, lambda1=1.0, lambda2=1.0):
    """Run the morphological Chan-Vese evolution and return a boolean mask.

    Parameters
    ----------
    data : 2D float array without NaNs.
    init_mask : 2D bool array, the initial level set.
    iterations : number of evolution steps.
    smoothing : repetitions of the curvature (smoothing) operator per step.
    lambda1, lambda2 : weights of the inside / outside pixels.
    """
    u = np.asarray(init_mask, dtype=float)
    curvature_step = 0
    with np.errstate(divide="ignore", invalid="ignore"):
        for _ in range(int(iterations)):
            inside = u > 0
            outside = ~inside
            if not inside.any() or not outside.any():
                break
            c1 = data[inside].sum() / float(inside.sum())
            c0 = data[outside].sum() / float(outside.sum())

            slope = sum(
                np.abs(np.gradient(u, axis=axis)) for axis, size in enumerate(u.shape) if size > 1
            )
            attachment = slope * (lambda1 * (data - c1) ** 2 - lambda2 * (data - c0) ** 2)

            res = np.copy(u)
            res[attachment < 0] = 1
            res[attachment > 0] = 0

            for _step in range(int(smoothing)):
                if curvature_step % 2 == 0:
                    res = _si(_is(res))
                else:
                    res = _is(_si(res))
                curvature_step += 1
            # Without curvature smoothing the update is a deterministic
            # function of u. A fixed point remains unchanged on all later steps.
            if not smoothing and np.array_equal(u, res):
                break
            u = res
    return u > 0
