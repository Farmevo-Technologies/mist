"""
cloud_io.py
===========
Reading point clouds for import: LAS / LAZ, PLY (ascii and binary) and PCD
(ascii, binary and binary_compressed).

Import streams a file in chunks (`read_chunks`) so a 35M-point cloud never sits in
RAM twice. Besides x/y/z the reader returns any scalar fields the caller asks for;
import uses this for the instance id and semantic class (`detect_instance_field` /
`detect_semantic_field` guess their names).

Functions:
──────────────────────────────────────
probe                 ： header only -> CloudHeader(format, n_points, fields)
read_chunks           ： yields dicts {"x","y","z", <field>...} of at most `chunk` points
detect_instance_field ： most plausible instance-id field among the header fields
detect_semantic_field ： most plausible semantic-class field (never LAS `classification`)
lzf_decompress        ： pure-python LZF (PCD binary_compressed)
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Iterator

import numpy as np

SUPPORTED_EXTENSIONS = (".las", ".laz", ".ply", ".pcd")
FILE_DIALOG_FILTER = "Point clouds (*.las *.laz *.ply *.pcd);;LAS (*.las *.laz);;PLY (*.ply);;PCD (*.pcd)"

DEFAULT_CHUNK = 1_000_000

# Ordered by how likely each is to be the field you meant.
INSTANCE_FIELD_CANDIDATES = (
    "instance_pred", "pred_instance", "predinstance", "instance", "instance_id", "instanceid",
    "treeid", "tree_id", "treeID", "segment_id", "segmentid", "cluster_id",
)
# LAS `classification` is deliberately absent: every LAS file has it, and a wrong
# guess would silently relabel every point.
SEMANTIC_FIELD_CANDIDATES = (
    "semantic_pred", "pred_semantic", "predsemantic", "semantic", "semantic_seg",
    "semantic_label", "sem", "sem_pred", "label_sem",
)


@dataclass(frozen=True)
class CloudHeader:
    path: Path
    format: str            # "las" / "ply" / "pcd"
    n_points: int
    fields: tuple[str, ...]  # scalar fields besides x/y/z, in file order


class CloudFormatError(ValueError):
    """The file is not a cloud this reader understands."""


def _detect(fields, candidates) -> str | None:
    lower = {f.lower(): f for f in fields}
    for cand in candidates:
        hit = lower.get(cand.lower())
        if hit is not None:
            return hit
    return None


def detect_instance_field(fields) -> str | None:
    return _detect(fields, INSTANCE_FIELD_CANDIDATES)


def detect_semantic_field(fields) -> str | None:
    return _detect(fields, SEMANTIC_FIELD_CANDIDATES)


def _ext(path: Path) -> str:
    return path.suffix.lower()


# ──────────────────────────────────────
# Public API
# ──────────────────────────────────────

def probe(path: str | Path) -> CloudHeader:
    path = Path(path)
    ext = _ext(path)
    if ext in (".las", ".laz"):
        import laspy
        with laspy.open(str(path)) as reader:
            names = list(reader.header.point_format.dimension_names)
            n = int(reader.header.point_count)
        fields = tuple(f for f in names if f.lower() not in ("x", "y", "z"))
        return CloudHeader(path, "las", n, fields)
    if ext == ".ply":
        h = _ply_header(path)
        return CloudHeader(path, "ply", h.n_points, tuple(n for n in h.names if n not in ("x", "y", "z")))
    if ext == ".pcd":
        h = _pcd_header(path)
        return CloudHeader(path, "pcd", h.n_points, tuple(n for n in h.names if n not in ("x", "y", "z")))
    raise CloudFormatError(f"Unsupported file type {ext!r} (supported: {', '.join(SUPPORTED_EXTENSIONS)})")


def read_chunks(path: str | Path, fields: list[str] | tuple[str, ...] = (),
                chunk: int = DEFAULT_CHUNK) -> Iterator[dict[str, np.ndarray]]:
    """Yield {"x","y","z", *fields} chunks. x/y/z are float64 (LAS scale/offset applied)."""
    path = Path(path)
    ext = _ext(path)
    if ext in (".las", ".laz"):
        yield from _las_chunks(path, fields, chunk)
    elif ext == ".ply":
        yield from _ply_chunks(path, fields, chunk)
    elif ext == ".pcd":
        yield from _pcd_chunks(path, fields, chunk)
    else:
        raise CloudFormatError(f"Unsupported file type {ext!r}")


# ──────────────────────────────────────
# LAS / LAZ
# ──────────────────────────────────────

def _las_chunks(path: Path, fields, chunk):
    import laspy
    with laspy.open(str(path)) as reader:
        for pts in reader.chunk_iterator(chunk):
            out = {
                "x": np.asarray(pts.x, dtype=np.float64),
                "y": np.asarray(pts.y, dtype=np.float64),
                "z": np.asarray(pts.z, dtype=np.float64),
            }
            for f in fields:
                out[f] = np.asarray(pts[f])
            yield out


# ──────────────────────────────────────
# Structured binary helpers (PLY / PCD)
# ──────────────────────────────────────

def _structured_chunks(path: Path, dtype: np.dtype, offset: int, n: int, fields, chunk):
    mm = np.memmap(str(path), dtype=dtype, mode="r", offset=offset, shape=(n,))
    try:
        for s in range(0, n, chunk):
            block = mm[s:s + chunk]
            out = {k: np.asarray(block[k], dtype=np.float64) for k in ("x", "y", "z")}
            for f in fields:
                out[f] = np.asarray(block[f])
            yield out
    finally:
        del mm


def _columns_chunks(columns: dict[str, np.ndarray], n: int, fields, chunk):
    for s in range(0, n, chunk):
        out = {k: np.asarray(columns[k][s:s + chunk], dtype=np.float64) for k in ("x", "y", "z")}
        for f in fields:
            out[f] = np.asarray(columns[f][s:s + chunk])
        yield out


def _check_fields(available, fields, path):
    missing = [f for f in ("x", "y", "z", *fields) if f not in available]
    if missing:
        raise CloudFormatError(f"{path.name}: missing field(s) {missing}; has {list(available)}")


# ──────────────────────────────────────
# PLY
# ──────────────────────────────────────

_PLY_TYPES = {
    "char": "i1", "int8": "i1", "uchar": "u1", "uint8": "u1",
    "short": "i2", "int16": "i2", "ushort": "u2", "uint16": "u2",
    "int": "i4", "int32": "i4", "uint": "u4", "uint32": "u4",
    "float": "f4", "float32": "f4", "double": "f8", "float64": "f8",
}


@dataclass
class _PlyHeader:
    fmt: str                  # ascii / binary_little_endian / binary_big_endian
    n_points: int
    names: list[str]
    types: list[str]          # numpy kind codes without byte order
    data_offset: int          # byte offset of the vertex block
    skip_lines: int           # ascii: lines before the vertex block (after the header)


def _ply_header(path: Path) -> _PlyHeader:
    with open(path, "rb") as f:
        if f.readline().strip() != b"ply":
            raise CloudFormatError(f"{path.name}: not a PLY file")
        fmt = None
        elements: list[tuple[str, int, list[tuple[str, str | None]]]] = []
        while True:
            line = f.readline()
            if not line:
                raise CloudFormatError(f"{path.name}: PLY header has no end_header")
            parts = line.decode("ascii", "replace").split()
            if not parts or parts[0] in ("comment", "obj_info"):
                continue
            if parts[0] == "format":
                fmt = parts[1]
            elif parts[0] == "element":
                elements.append((parts[1], int(parts[2]), []))
            elif parts[0] == "property":
                if not elements:
                    raise CloudFormatError(f"{path.name}: property before any element")
                if parts[1] == "list":
                    elements[-1][2].append((parts[-1], None))
                else:
                    t = _PLY_TYPES.get(parts[1])
                    if t is None:
                        raise CloudFormatError(f"{path.name}: unknown PLY type {parts[1]!r}")
                    elements[-1][2].append((parts[2], t))
            elif parts[0] == "end_header":
                break
        header_len = f.tell()

    if fmt not in ("ascii", "binary_little_endian", "binary_big_endian"):
        raise CloudFormatError(f"{path.name}: unsupported PLY format {fmt!r}")
    offset = header_len
    skip = 0
    for name, count, props in elements:
        if name == "vertex":
            if any(t is None for _, t in props):
                raise CloudFormatError(f"{path.name}: list properties on vertices are not supported")
            return _PlyHeader(fmt, count, [p for p, _ in props], [t for _, t in props], offset, skip)
        if fmt == "ascii":
            skip += count
            continue
        if any(t is None for _, t in props):
            raise CloudFormatError(
                f"{path.name}: element {name!r} with list properties comes before the vertices")
        offset += count * sum(np.dtype(t).itemsize for _, t in props)
    raise CloudFormatError(f"{path.name}: no vertex element")


def _ply_chunks(path: Path, fields, chunk):
    h = _ply_header(path)
    _check_fields(h.names, fields, path)
    if h.fmt == "ascii":
        data = np.loadtxt(str(path), skiprows=_ply_header_lines(path) + h.skip_lines,
                          max_rows=h.n_points, ndmin=2)
        cols = {name: data[:, i].astype(t) for i, (name, t) in enumerate(zip(h.names, h.types))}
        yield from _columns_chunks(cols, h.n_points, fields, chunk)
        return
    order = "<" if h.fmt == "binary_little_endian" else ">"
    dtype = np.dtype([(n, order + t) for n, t in zip(h.names, h.types)])
    yield from _structured_chunks(path, dtype, h.data_offset, h.n_points, fields, chunk)


def _ply_header_lines(path: Path) -> int:
    with open(path, "rb") as f:
        for i, line in enumerate(f, 1):
            if line.strip() == b"end_header":
                return i
    raise CloudFormatError(f"{path.name}: PLY header has no end_header")


# ──────────────────────────────────────
# PCD
# ──────────────────────────────────────

@dataclass
class _PcdHeader:
    data: str                 # ascii / binary / binary_compressed
    n_points: int
    names: list[str]          # one per FIELD (COUNT>1 keeps only the first element)
    raw_names: list[str]      # unique names for every column incl. COUNT>1 / padding
    raw_types: list[str]      # numpy kind codes, one per raw column
    data_offset: int


def _pcd_header(path: Path) -> _PcdHeader:
    meta: dict[str, list[str]] = {}
    with open(path, "rb") as f:
        while True:
            line = f.readline()
            if not line:
                raise CloudFormatError(f"{path.name}: PCD header has no DATA line")
            text = line.decode("ascii", "replace").strip()
            if not text or text.startswith("#"):
                continue
            key, *vals = text.split()
            meta[key.upper()] = vals
            if key.upper() == "DATA":
                break
        offset = f.tell()

    try:
        names = meta["FIELDS"]
        sizes = [int(v) for v in meta["SIZE"]]
        types = meta["TYPE"]
        counts = [int(v) for v in meta.get("COUNT", ["1"] * len(names))]
        n = int(meta["POINTS"][0]) if "POINTS" in meta else \
            int(meta["WIDTH"][0]) * int(meta.get("HEIGHT", ["1"])[0])
        data = meta["DATA"][0].lower()
    except (KeyError, IndexError, ValueError) as e:
        raise CloudFormatError(f"{path.name}: incomplete PCD header ({e})")

    raw_names, raw_types, clean = [], [], []
    for i, (name, size, typ, cnt) in enumerate(zip(names, sizes, types, counts)):
        kind = {"F": "f", "I": "i", "U": "u"}.get(typ.upper())
        if kind is None:
            raise CloudFormatError(f"{path.name}: unknown PCD type {typ!r}")
        code = f"{kind}{size}"
        base = name if name != "_" else f"_pad{i}"
        for k in range(cnt):
            raw_names.append(base if k == 0 else f"{base}__{k}")
            raw_types.append(code)
        if name != "_":
            clean.append(name)
    if data not in ("ascii", "binary", "binary_compressed"):
        raise CloudFormatError(f"{path.name}: unsupported PCD DATA {data!r}")
    return _PcdHeader(data, n, clean, raw_names, raw_types, offset)


def _pcd_chunks(path: Path, fields, chunk):
    h = _pcd_header(path)
    _check_fields(h.names, fields, path)
    if h.data == "binary":
        dtype = np.dtype([(n, "<" + t) for n, t in zip(h.raw_names, h.raw_types)])
        yield from _structured_chunks(path, dtype, h.data_offset, h.n_points, fields, chunk)
        return
    if h.data == "ascii":
        with open(path, "rb") as f:
            f.seek(h.data_offset)
            data = np.loadtxt(f, max_rows=h.n_points, ndmin=2)
        cols = {name: data[:, i].astype(t)
                for i, (name, t) in enumerate(zip(h.raw_names, h.raw_types))}
        yield from _columns_chunks(cols, h.n_points, fields, chunk)
        return
    # binary_compressed: uint32 compressed size, uint32 raw size, LZF blob holding the
    # fields one after another (column-major: all x, then all y, ...).
    with open(path, "rb") as f:
        f.seek(h.data_offset)
        comp_size, raw_size = np.frombuffer(f.read(8), dtype="<u4")
        raw = lzf_decompress(f.read(int(comp_size)), int(raw_size))
    cols = {}
    pos = 0
    for name, t in zip(h.raw_names, h.raw_types):
        dt = np.dtype("<" + t)
        nbytes = dt.itemsize * h.n_points
        cols[name] = np.frombuffer(raw, dtype=dt, count=h.n_points, offset=pos)
        pos += nbytes
    yield from _columns_chunks(cols, h.n_points, fields, chunk)


def has_negative(path: str | Path, field: str, chunk: int = 4 * DEFAULT_CHUNK) -> bool:
    """Whether any value of `field` is negative (decides if instance id 0 is a real tree).

    PLY / PCD binary read only the one column through a memmap, so this is fast even for
    tens of millions of points; LAS decodes chunks.
    """
    path = Path(path)
    if _ext(path) == ".ply":
        h = _ply_header(path)
        if h.fmt != "ascii" and field in h.names:
            order = "<" if h.fmt == "binary_little_endian" else ">"
            dtype = np.dtype([(n, order + t) for n, t in zip(h.names, h.types)])
            mm = np.memmap(str(path), dtype=dtype, mode="r", offset=h.data_offset, shape=(h.n_points,))
            try:
                return any(bool((mm[field][s:s + chunk] < 0).any()) for s in range(0, h.n_points, chunk))
            finally:
                del mm
    for block in read_chunks(path, [field], chunk):
        if (np.asarray(block[field]) < 0).any():
            return True
    return False


def lzf_decompress(data: bytes, out_size: int) -> bytes:
    """Decompress an LZF block (the format PCL uses for binary_compressed).

    Pure python: fine for tens of MB, slow (~10 s / 100 MB) for very large clouds.
    Literal runs are copied by slicing; back-references overlap byte by byte only
    when they must.
    """
    src = memoryview(data)
    out = bytearray(out_size)
    ip = op = 0
    n_in = len(src)
    while ip < n_in:
        ctrl = src[ip]
        ip += 1
        if ctrl < 32:                       # literal run of ctrl+1 bytes
            ln = ctrl + 1
            out[op:op + ln] = src[ip:ip + ln]
            ip += ln
            op += ln
            continue
        ln = ctrl >> 5                      # back-reference
        ref = op - ((ctrl & 0x1F) << 8) - 1
        if ln == 7:
            ln += src[ip]
            ip += 1
        ref -= src[ip]
        ip += 1
        ln += 2
        if ref < 0:
            raise CloudFormatError("corrupt LZF data")
        if ref + ln <= op:                  # no overlap: one slice copy
            out[op:op + ln] = out[ref:ref + ln]
            op += ln
        else:
            for _ in range(ln):
                out[op] = out[ref]
                op += 1
                ref += 1
    if op != out_size:
        raise CloudFormatError(f"LZF size mismatch ({op} != {out_size})")
    return bytes(out)
