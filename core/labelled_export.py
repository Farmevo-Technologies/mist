"""
labelled_export.py
==================
Export a whole source with its corrected labels (instance + semantic per point), the
format segmentation pipelines read back. Pure file operation like the other exports
(developer_guide.md §8.2): reads the project's npy files, never the loaded pools.

Instance ids: a tree imported from a segmented cloud keeps the id it had in the file
(`TreeEntry.instance_id`); trees made in MIST (splits, new trees) get fresh ids above the
largest one in use. Unassigned points get the source's `unassigned_id` (-1 or 0, from import).

Functions:
──────────────────────────────────────
instance_labels ： tree id -> instance id for every tree of the catalog
source_labels   ： (instance, semantic) arrays for every point of a source
write_labelled  ： write xyz + labels as .las / .laz / .ply
"""

from __future__ import annotations

from pathlib import Path

import numpy as np

from core import project_store as ps
from core.semantic import UNLABELLED

INSTANCE_FIELD = "instance_pred"
SEMANTIC_FIELD = "semantic_pred"
EXPORT_EXTENSIONS = (".las", ".laz", ".ply")
FILE_DIALOG_FILTER = "LAS (*.las);;LAZ (*.laz);;PLY (*.ply)"


def instance_labels(cat: ps.Catalog, reserved: set[int] = frozenset()) -> dict[int, int]:
    """tree_id -> exported instance id. Imported ids (0 included: some pipelines use -1 for
    unassigned) are kept; colliding, missing, negative or `reserved` ids (the source's
    unassigned id) are replaced by new ones above the maximum, in tree-id order."""
    out: dict[int, int] = {}
    used: set[int] = set()
    fresh: list[int] = []
    for tid in sorted(cat.trees):
        iid = cat.trees[tid].instance_id
        if iid is not None and iid >= 0 and iid not in used and iid not in reserved:
            out[tid] = iid
            used.add(iid)
        else:
            fresh.append(tid)
    nxt = max(used | set(reserved), default=0) + 1
    for tid in fresh:
        out[tid] = nxt
        nxt += 1
    return out


def source_labels(folder: str | Path, cat: ps.Catalog, source_id: int,
                  labels: dict[int, int] | None = None) -> tuple[np.ndarray, np.ndarray]:
    """Per-point (instance int32, semantic int8) for every point of a source."""
    entry = cat.sources[source_id]
    labels = instance_labels(cat, {entry.unassigned_id}) if labels is None else labels
    assignment = np.asarray(ps.load_source_assignment(folder, cat, source_id))
    lut_keys = np.fromiter(labels.keys(), dtype=np.int64, count=len(labels))
    lut_vals = np.fromiter(labels.values(), dtype=np.int64, count=len(labels))
    instance = np.full(len(assignment), entry.unassigned_id, dtype=np.int32)
    assigned = assignment > 0
    if assigned.any() and len(lut_keys):
        order = np.argsort(lut_keys)
        pos = np.searchsorted(lut_keys[order], assignment[assigned])
        pos = np.clip(pos, 0, len(order) - 1)
        instance[assigned] = lut_vals[order][pos]
    sem = ps.load_source_semantic(folder, cat, source_id)
    semantic = (np.full(len(assignment), UNLABELLED, dtype=np.int8) if sem is None
                else np.asarray(sem, dtype=np.int8))
    return instance, semantic


def write_labelled(path: str | Path, xyz: np.ndarray, instance: np.ndarray,
                   semantic: np.ndarray) -> Path:
    path = Path(path)
    ext = path.suffix.lower()
    if ext in (".las", ".laz"):
        _write_las(path, xyz, instance, semantic)
    elif ext == ".ply":
        _write_ply(path, xyz, instance, semantic)
    else:
        raise ValueError(f"Unsupported export type {ext!r} (use .las, .laz or .ply)")
    return path


def _write_las(path: Path, xyz, instance, semantic):
    import laspy
    header = laspy.LasHeader(point_format=6, version="1.4")
    header.offsets = np.floor(xyz.min(axis=0)) if len(xyz) else np.zeros(3)
    header.scales = np.array([0.001, 0.001, 0.001])
    header.add_extra_dim(laspy.ExtraBytesParams(name=INSTANCE_FIELD, type=np.int32))
    header.add_extra_dim(laspy.ExtraBytesParams(name=SEMANTIC_FIELD, type=np.int32))
    las = laspy.LasData(header)
    las.x, las.y, las.z = xyz[:, 0], xyz[:, 1], xyz[:, 2]
    las[INSTANCE_FIELD] = np.asarray(instance, dtype=np.int32)
    las[SEMANTIC_FIELD] = np.asarray(semantic, dtype=np.int32)
    las.write(str(path))


def _write_ply(path: Path, xyz, instance, semantic):
    """Binary little-endian PLY with the same layout the segmentation pipeline writes."""
    n = len(xyz)
    dt = np.dtype([("x", "<f8"), ("y", "<f8"), ("z", "<f8"),
                   (INSTANCE_FIELD, "<i4"), (SEMANTIC_FIELD, "<i4")])
    rec = np.empty(n, dtype=dt)
    rec["x"], rec["y"], rec["z"] = xyz[:, 0], xyz[:, 1], xyz[:, 2]
    rec[INSTANCE_FIELD] = instance
    rec[SEMANTIC_FIELD] = semantic
    head = ("ply\nformat binary_little_endian 1.0\n"
            f"element vertex {n}\n"
            "property double x\nproperty double y\nproperty double z\n"
            f"property int {INSTANCE_FIELD}\nproperty int {SEMANTIC_FIELD}\nend_header\n")
    with open(path, "wb") as f:
        f.write(head.encode("ascii"))
        rec.tofile(f)
