"""
semantic.py
===========
Semantic classes (per-point labels next to the tree instance) and display colors.

The class ids match the ForAINet / ForestFormer3D convention that `semantic_pred` uses:
0 = ground, 1 = wood, 2 = foliage. `UNLABELLED` (-1) is a point with no class yet
(a cloud imported without a semantic field, or a value outside the known set).

Per-point classes are stored as int8 (`SEMANTIC_DTYPE`) in
`data/sources/<sid>/<ref>/semantic.npy` (developer_guide.md §1.4).

Functions:
──────────────────────────────────────
normalise_semantic ： any integer array -> int8 classes; unknown values become UNLABELLED
semantic_rgba      ： (N,) classes -> (N,4) float32 colors via a lookup table
tree_color         ： distinct color for a tree id (golden-angle hue rotation)
"""

from __future__ import annotations

import colorsys

import numpy as np

SEMANTIC_DTYPE = np.int8

UNLABELLED = -1
GROUND = 0
WOOD = 1
FOLIAGE = 2

# Display order in the UI (left panel rows / buttons).
CLASSES: tuple[int, ...] = (GROUND, WOOD, FOLIAGE, UNLABELLED)

CLASS_NAMES: dict[int, str] = {
    GROUND: "Ground",
    WOOD: "Wood",
    FOLIAGE: "Foliage",
    UNLABELLED: "Unlabelled",
}

CLASS_COLORS: dict[int, list[float]] = {
    GROUND: [0.62, 0.50, 0.34],     # tan
    WOOD: [0.55, 0.27, 0.10],       # brown
    FOLIAGE: [0.30, 0.78, 0.32],    # green
    UNLABELLED: [0.62, 0.62, 0.66], # grey
}

# Lookup table indexed by class + 1 (so UNLABELLED=-1 maps to row 0).
_LUT = np.zeros((len(CLASS_COLORS), 4), dtype=np.float32)
for _cls, _rgb in CLASS_COLORS.items():
    _LUT[_cls + 1, :3] = _rgb
    _LUT[_cls + 1, 3] = 1.0


def normalise_semantic(values) -> np.ndarray:
    """Integer class array -> int8; anything that is not a known class becomes UNLABELLED."""
    v = np.asarray(values)
    out = np.full(v.shape, UNLABELLED, dtype=SEMANTIC_DTYPE)
    known = (v >= GROUND) & (v <= FOLIAGE)
    out[known] = v[known].astype(SEMANTIC_DTYPE)
    return out


def semantic_rgba(classes: np.ndarray, lut: np.ndarray | None = None) -> np.ndarray:
    """(N,) int8 classes -> (N,4) float32 RGBA. `lut` replaces the default table (e.g. dimmed)."""
    table = _LUT if lut is None else lut
    return table[np.asarray(classes, dtype=np.int64) + 1]


def semantic_lut() -> np.ndarray:
    """A copy of the color lookup table (row = class + 1), for callers that transform it."""
    return _LUT.copy()


def tree_color(tree_id: int) -> list[float]:
    """Distinct-ish color per tree id. Neighbouring ids get far-apart hues
    (golden-angle rotation), with saturation/value varied so similar hues still differ."""
    i = max(int(tree_id), 0)
    h = (i * 0.61803398875) % 1.0
    s = 0.55 + 0.35 * ((i % 3) / 2.0)
    v = 0.80 + 0.20 * (i % 2)
    r, g, b = colorsys.hsv_to_rgb(h, s, v)
    return [round(r, 4), round(g, 4), round(b, 4)]
