"""Exact MillBill-equivalent B-Rep Surface-Deviation Evaluator for cut-stock STL meshes.

Evaluates a cut-stock .STL mesh (for example from Mastercam Stock Model or any CAM verifier)
against a target .STEP B-Rep using the same algorithm and sample distribution as MillBill
(`cam_agent/services/verify.py:surface_metric`):
  - Area-weighted points directly on the exact B-Rep faces of the STEP part with exact outward
    unit normals (reusing cached `brep_samples_<sha1>_<n>_0_0.025.*` when present, or generating
    them via headless FreeCAD `sample_brep.py`).
  - Exact normal-probe ladder (`tol/4, tol/2, 3*tol/4, tol, 1.05*tol, 1.5*tol, ... 20 mm`):
      excess e(P) = largest s with inside(P + s' * N) == True  for all s' <= s
      gouge  g(P) = largest s with inside(P - s' * N) == False for all s' <= s
  - Fast, watertight 2D XY-grid accelerated +Z ray-casting `inside(Q)` oracle (Numba JIT
    parallel when available, NumPy fallback otherwise) with deterministic irrational jitter and
    3-ray majority fallback on edge grazing.
  - Per-face and per-feature-group residual breakdown plus actionable `recommended_repairs`.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import math
import os
import shutil
import struct
import subprocess
import tempfile
import time
from pathlib import Path
from typing import Any

import numpy as np

try:
    from numba import njit, prange

    HAS_NUMBA = True
except Exception:  # pragma: no cover - fallback when numba unavailable
    HAS_NUMBA = False

BAND = 1.05
REPO_ROOT = Path(__file__).resolve().parents[1]
DEFAULT_STEP = REPO_ROOT / "parts" / "demo_bracket" / "demo_bracket.step"


# --------------------------------------------------------------------------- STL I/O & mesh checks
def load_stl_triangles(stl_path: str | Path, stl_units: str = "mm") -> np.ndarray:
    """Load binary or ASCII STL into float64 array of shape (T, 3, 3) in millimetres."""
    p = Path(stl_path)
    if not p.is_file():
        raise FileNotFoundError(f"STL file not found: {p}")
    data = p.read_bytes()
    if len(data) < 15:
        raise ValueError(f"STL file too small ({len(data)} bytes): {p}")

    u = (stl_units or "mm").strip().lower()
    if u in ("inch", "in", "inches", "imperial"):
        scale = 25.4
    elif u in ("mm", "metric", "millimeter", "millimeters", "millimetre", "millimetres"):
        scale = 1.0
    else:
        raise ValueError(f"Unsupported stl_units '{stl_units}' (expected 'inch' or 'mm')")

    is_binary = False
    if len(data) >= 84:
        n_tri = struct.unpack_from("<I", data, 80)[0]
        if 84 + 50 * int(n_tri) == len(data):
            is_binary = True

    if is_binary:
        n_tri = struct.unpack_from("<I", data, 80)[0]
        if n_tri == 0:
            raise ValueError(f"Binary STL contains 0 triangles: {p}")
        dt = np.dtype([("normal", "<f4", (3,)), ("verts", "<f4", (3, 3)), ("attr", "<u2")])
        arr = np.frombuffer(data, dtype=dt, count=n_tri, offset=84)
        tris = np.ascontiguousarray(arr["verts"], dtype=np.float64)
    else:
        text = data.decode("utf-8", errors="replace")
        verts: list[tuple[float, float, float]] = []
        for line in text.splitlines():
            s = line.strip()
            if s.startswith("vertex "):
                parts = s.split()
                if len(parts) >= 4:
                    verts.append((float(parts[1]), float(parts[2]), float(parts[3])))
        if len(verts) < 3 or len(verts) % 3 != 0:
            raise ValueError(f"ASCII STL vertex count invalid ({len(verts)}): {p}")
        tris = np.asarray(verts, dtype=np.float64).reshape(-1, 3, 3)

    if not np.isfinite(tris).all():
        raise ValueError(f"STL contains non-finite coordinates: {p}")
    if scale != 1.0:
        tris = tris * scale
    return tris


def write_binary_stl(stl_path: str | Path, tris: np.ndarray, header: str = "eval_stl_vs_step") -> Path:
    """Write float64/float32 (T, 3, 3) triangles to a compact binary STL file."""
    p = Path(stl_path)
    p.parent.mkdir(parents=True, exist_ok=True)
    T = np.asarray(tris, dtype=np.float64)
    if T.ndim != 3 or T.shape[1:] != (3, 3):
        raise ValueError(f"Expected (T, 3, 3) triangles, got {T.shape}")
    cr = np.cross(T[:, 1] - T[:, 0], T[:, 2] - T[:, 0])
    norms = np.linalg.norm(cr, axis=1, keepdims=True)
    normals = np.divide(cr, np.maximum(norms, 1e-12))

    dt = np.dtype([("normal", "<f4", (3,)), ("verts", "<f4", (3, 3)), ("attr", "<u2")])
    buf = np.zeros(len(T), dtype=dt)
    buf["normal"] = normals.astype(np.float32)
    buf["verts"] = T.astype(np.float32)
    buf["attr"] = 0
    hdr = header.encode("ascii", errors="ignore")[:80].ljust(80, b"\x00")
    with p.open("wb") as fh:
        fh.write(hdr)
        fh.write(struct.pack("<I", len(T)))
        fh.write(buf.tobytes())
    return p


def box_triangles(bmin: tuple[float, float, float], bmax: tuple[float, float, float]) -> np.ndarray:
    """Closed outward-oriented 12-triangle mesh for an axis-aligned box [bmin, bmax]."""
    x0, y0, z0 = map(float, bmin)
    x1, y1, z1 = map(float, bmax)
    v = np.array(
        [
            [x0, y0, z0], [x1, y0, z0], [x1, y1, z0], [x0, y1, z0],
            [x0, y0, z1], [x1, y0, z1], [x1, y1, z1], [x0, y1, z1],
        ],
        dtype=np.float64,
    )
    f = np.array(
        [
            [0, 2, 1], [0, 3, 2],
            [4, 5, 6], [4, 6, 7],
            [0, 1, 5], [0, 5, 4],
            [2, 3, 7], [2, 7, 6],
            [0, 4, 7], [0, 7, 3],
            [1, 2, 6], [1, 6, 5],
        ],
        dtype=np.int64,
    )
    return v[f]


def inspect_mesh(tris: np.ndarray) -> dict[str, Any]:
    """Compute mesh bounding box, volume, and watertightness / edge manifoldness summary."""
    pts = tris.reshape(-1, 3)
    bmin = pts.min(axis=0)
    bmax = pts.max(axis=0)
    vol_mm3 = float(np.einsum("ij,ij->i", tris[:, 0], np.cross(tris[:, 1], tris[:, 2])).sum()) / 6.0

    q = np.rint(tris * 10000.0).astype(np.int64)
    flat = np.ascontiguousarray(q.reshape(-1, 3))
    vview = flat.view(np.dtype([("x", np.int64), ("y", np.int64), ("z", np.int64)])).ravel()
    _, inv = np.unique(vview, return_inverse=True)
    faces = inv.reshape(-1, 3)
    e01 = np.sort(faces[:, [0, 1]], axis=1)
    e12 = np.sort(faces[:, [1, 2]], axis=1)
    e20 = np.sort(faces[:, [2, 0]], axis=1)
    edges = np.vstack([e01, e12, e20])
    edges = edges[edges[:, 0] != edges[:, 1]]
    if len(edges) == 0:
        boundary_edges = 0
        non_manifold_edges = 0
    else:
        eview = np.ascontiguousarray(edges).view(np.dtype([("a", np.int64), ("b", np.int64)])).ravel()
        _, counts = np.unique(eview, return_counts=True)
        boundary_edges = int(np.sum(counts == 1))
        non_manifold_edges = int(np.sum(counts > 2))

    return {
        "triangles": int(len(tris)),
        "bbox_min_mm": [round(float(x), 4) for x in bmin],
        "bbox_max_mm": [round(float(x), 4) for x in bmax],
        "size_mm": [round(float(x), 4) for x in (bmax - bmin)],
        "volume_cm3": round(abs(vol_mm3) / 1000.0, 3),
        "signed_volume_cm3": round(vol_mm3 / 1000.0, 3),
        "watertight": bool(len(edges) > 0 and boundary_edges == 0 and non_manifold_edges == 0 and len(tris) >= 4),
        "boundary_edges": boundary_edges,
        "non_manifold_edges": non_manifold_edges,
    }


# --------------------------------------------------------------------------- Fast 2D XY-grid +Z ray-cast oracle
if HAS_NUMBA:

    @njit(cache=True)
    def _ray_hits_z(
        qx: float,
        qy: float,
        qz: float,
        ix: int,
        iy: int,
        nx: int,
        cell_offsets: np.ndarray,
        cell_tris: np.ndarray,
        v0: np.ndarray,
        v1: np.ndarray,
        v2: np.ndarray,
        inv_area2: np.ndarray,
        txmin: np.ndarray,
        txmax: np.ndarray,
        tymin: np.ndarray,
        tymax: np.ndarray,
        tzmax: np.ndarray,
    ) -> int:
        cid = iy * nx + ix
        start = cell_offsets[cid]
        end = cell_offsets[cid + 1]
        hits = 0
        for p in range(start, end):
            t = cell_tris[p]
            if qx < txmin[t] or qx > txmax[t] or qy < tymin[t] or qy > tymax[t] or qz > tzmax[t]:
                continue
            x0, y0 = v0[t, 0], v0[t, 1]
            x1, y1 = v1[t, 0], v1[t, 1]
            x2, y2 = v2[t, 0], v2[t, 1]
            inv_a = inv_area2[t]
            u = ((qx - x0) * (y2 - y0) - (qy - y0) * (x2 - x0)) * inv_a
            if u < -1e-10 or u > 1.0 + 1e-10:
                continue
            v = ((x1 - x0) * (qy - y0) - (y1 - y0) * (qx - x0)) * inv_a
            if v < -1e-10 or v > 1.0 + 1e-10:
                continue
            w = 1.0 - u - v
            if w < -1e-10:
                continue
            if abs(u) < 1e-10 or abs(v) < 1e-10 or abs(w) < 1e-10:
                return -1
            z_hit = w * v0[t, 2] + u * v1[t, 2] + v * v2[t, 2]
            if abs(z_hit - qz) < 1e-10:
                return -1
            if z_hit > qz:
                hits += 1
        return hits & 1

    @njit(parallel=True, cache=True)
    def _query_inside_numba(
        Q: np.ndarray,
        gx0: float,
        gy0: float,
        gz0: float,
        gx1: float,
        gy1: float,
        gz1: float,
        dx: float,
        dy: float,
        nx: int,
        ny: int,
        cell_offsets: np.ndarray,
        cell_tris: np.ndarray,
        v0: np.ndarray,
        v1: np.ndarray,
        v2: np.ndarray,
        inv_area2: np.ndarray,
        txmin: np.ndarray,
        txmax: np.ndarray,
        tymin: np.ndarray,
        tymax: np.ndarray,
        tzmax: np.ndarray,
    ) -> np.ndarray:
        n = Q.shape[0]
        out = np.zeros(n, dtype=np.bool_)
        jx0, jy0 = 1.37213e-7, 1.91831e-7
        jx1, jy1 = -2.13179e-7, 1.49327e-7
        jx2, jy2 = 1.77113e-7, -2.61341e-7
        for i in prange(n):
            x, y, z = Q[i, 0], Q[i, 1], Q[i, 2]
            if x < gx0 or x > gx1 or y < gy0 or y > gy1 or z < gz0 or z > gz1:
                out[i] = False
                continue
            qx, qy = x + jx0, y + jy0
            ix = min(max(int((qx - gx0) / dx), 0), nx - 1)
            iy = min(max(int((qy - gy0) / dy), 0), ny - 1)
            r0 = _ray_hits_z(
                qx, qy, z, ix, iy, nx, cell_offsets, cell_tris, v0, v1, v2, inv_area2, txmin, txmax, tymin, tymax, tzmax
            )
            if r0 >= 0:
                out[i] = r0 == 1
                continue
            votes = 0
            valid = 0
            for k in range(3):
                if k == 0:
                    px, py = x + jx1, y + jy1
                elif k == 1:
                    px, py = x + jx2, y + jy2
                else:
                    px, py = x - 1.1931e-7, y - 2.4173e-7
                ixk = min(max(int((px - gx0) / dx), 0), nx - 1)
                iyk = min(max(int((py - gy0) / dy), 0), ny - 1)
                rk = _ray_hits_z(
                    px, py, z, ixk, iyk, nx, cell_offsets, cell_tris, v0, v1, v2, inv_area2, txmin, txmax, tymin, tymax, tzmax
                )
                if rk >= 0:
                    votes += rk
                    valid += 1
            out[i] = valid > 0 and (votes * 2 > valid)
        return out


class MeshInsideOracle:
    """Exact closed-mesh point-in-solid tester using a 2D XY-grid accelerated +Z ray caster."""

    def __init__(self, tris: np.ndarray, grid_res: int = 128) -> None:
        T = np.ascontiguousarray(tris, dtype=np.float64)
        v0, v1, v2 = T[:, 0, :], T[:, 1, :], T[:, 2, :]
        area2 = (v1[:, 0] - v0[:, 0]) * (v2[:, 1] - v0[:, 1]) - (v1[:, 1] - v0[:, 1]) * (v2[:, 0] - v0[:, 0])
        keep = np.abs(area2) > 1e-14
        self.v0 = np.ascontiguousarray(v0[keep])
        self.v1 = np.ascontiguousarray(v1[keep])
        self.v2 = np.ascontiguousarray(v2[keep])
        self.inv_area2 = np.ascontiguousarray(1.0 / area2[keep])

        pts = T.reshape(-1, 3)
        bmin, bmax = pts.min(axis=0), pts.max(axis=0)
        pad = 1e-4
        self.gx0, self.gy0, self.gz0 = float(bmin[0] - pad), float(bmin[1] - pad), float(bmin[2] - pad)
        self.gx1, self.gy1, self.gz1 = float(bmax[0] + pad), float(bmax[1] + pad), float(bmax[2] + pad)

        span_x = max(self.gx1 - self.gx0, 1e-3)
        span_y = max(self.gy1 - self.gy0, 1e-3)
        aspect = span_x / span_y
        self.nx = max(16, min(256, int(round(grid_res * math.sqrt(aspect)))))
        self.ny = max(16, min(256, int(round(grid_res / math.sqrt(aspect)))))
        self.dx = span_x / self.nx
        self.dy = span_y / self.ny

        xs = np.stack([self.v0[:, 0], self.v1[:, 0], self.v2[:, 0]], axis=1)
        ys = np.stack([self.v0[:, 1], self.v1[:, 1], self.v2[:, 1]], axis=1)
        zs = np.stack([self.v0[:, 2], self.v1[:, 2], self.v2[:, 2]], axis=1)
        self.txmin = np.ascontiguousarray(xs.min(axis=1))
        self.txmax = np.ascontiguousarray(xs.max(axis=1))
        self.tymin = np.ascontiguousarray(ys.min(axis=1))
        self.tymax = np.ascontiguousarray(ys.max(axis=1))
        self.tzmax = np.ascontiguousarray(zs.max(axis=1))

        ix0 = np.clip(np.floor((self.txmin - self.gx0) / self.dx).astype(np.int32), 0, self.nx - 1)
        ix1 = np.clip(np.floor((self.txmax - self.gx0) / self.dx).astype(np.int32), 0, self.nx - 1)
        iy0 = np.clip(np.floor((self.tymin - self.gy0) / self.dy).astype(np.int32), 0, self.ny - 1)
        iy1 = np.clip(np.floor((self.tymax - self.gy0) / self.dy).astype(np.int32), 0, self.ny - 1)

        n_cells = self.nx * self.ny
        counts = np.zeros(n_cells, dtype=np.int32)
        for t in range(len(self.v0)):
            x_a, x_b = int(ix0[t]), int(ix1[t])
            for iy in range(int(iy0[t]), int(iy1[t]) + 1):
                base = iy * self.nx
                counts[base + x_a : base + x_b + 1] += 1

        offsets = np.zeros(n_cells + 1, dtype=np.int32)
        np.cumsum(counts, out=offsets[1:])
        cell_tris = np.empty(int(offsets[-1]), dtype=np.int32)
        cursor = offsets[:-1].copy()
        for t in range(len(self.v0)):
            x_a, x_b = int(ix0[t]), int(ix1[t])
            for iy in range(int(iy0[t]), int(iy1[t]) + 1):
                base = iy * self.nx
                for ix in range(x_a, x_b + 1):
                    cid = base + ix
                    cell_tris[cursor[cid]] = t
                    cursor[cid] += 1

        self.cell_offsets = offsets
        self.cell_tris = cell_tris

    def _ray_hits_z_numpy(self, qx: float, qy: float, qz: float) -> int:
        ix = min(max(int((qx - self.gx0) / self.dx), 0), self.nx - 1)
        iy = min(max(int((qy - self.gy0) / self.dy), 0), self.ny - 1)
        cid = iy * self.nx + ix
        tids = self.cell_tris[self.cell_offsets[cid] : self.cell_offsets[cid + 1]]
        if len(tids) == 0:
            return 0
        m_box = (
            (qx >= self.txmin[tids])
            & (qx <= self.txmax[tids])
            & (qy >= self.tymin[tids])
            & (qy <= self.tymax[tids])
            & (qz <= self.tzmax[tids])
        )
        tids = tids[m_box]
        if len(tids) == 0:
            return 0
        v0, v1, v2 = self.v0[tids], self.v1[tids], self.v2[tids]
        inv_a = self.inv_area2[tids]
        u = ((qx - v0[:, 0]) * (v2[:, 1] - v0[:, 1]) - (qy - v0[:, 1]) * (v2[:, 0] - v0[:, 0])) * inv_a
        v = ((v1[:, 0] - v0[:, 0]) * (qy - v0[:, 1]) - (v1[:, 1] - v0[:, 1]) * (qx - v0[:, 0])) * inv_a
        w = 1.0 - u - v
        cand = (u >= -1e-10) & (u <= 1.0 + 1e-10) & (v >= -1e-10) & (v <= 1.0 + 1e-10) & (w >= -1e-10)
        if not cand.any():
            return 0
        uc, vc, wc = u[cand], v[cand], w[cand]
        if (np.abs(uc) < 1e-10).any() or (np.abs(vc) < 1e-10).any() or (np.abs(wc) < 1e-10).any():
            return -1
        z_hit = wc * v0[cand, 2] + uc * v1[cand, 2] + vc * v2[cand, 2]
        if (np.abs(z_hit - qz) < 1e-10).any():
            return -1
        return int(np.sum(z_hit > qz)) & 1

    def _inside_numpy(self, Q64: np.ndarray) -> np.ndarray:
        out = np.zeros(len(Q64), dtype=np.bool_)
        jx0, jy0 = 1.37213e-7, 1.91831e-7
        fallbacks = ((-2.13179e-7, 1.49327e-7), (1.77113e-7, -2.61341e-7), (-1.1931e-7, -2.4173e-7))
        for i in range(len(Q64)):
            x, y, z = float(Q64[i, 0]), float(Q64[i, 1]), float(Q64[i, 2])
            if x < self.gx0 or x > self.gx1 or y < self.gy0 or y > self.gy1 or z < self.gz0 or z > self.gz1:
                continue
            r0 = self._ray_hits_z_numpy(x + jx0, y + jy0, z)
            if r0 >= 0:
                out[i] = r0 == 1
                continue
            votes = 0
            valid = 0
            for jx, jy in fallbacks:
                rk = self._ray_hits_z_numpy(x + jx, y + jy, z)
                if rk >= 0:
                    votes += rk
                    valid += 1
            out[i] = valid > 0 and (votes * 2 > valid)
        return out

    def inside(self, Q: np.ndarray) -> np.ndarray:
        Q64 = np.ascontiguousarray(Q, dtype=np.float64)
        if len(Q64) == 0:
            return np.zeros(0, dtype=np.bool_)
        if HAS_NUMBA:
            return _query_inside_numba(
                Q64,
                self.gx0, self.gy0, self.gz0, self.gx1, self.gy1, self.gz1,
                self.dx, self.dy, self.nx, self.ny,
                self.cell_offsets, self.cell_tris,
                self.v0, self.v1, self.v2, self.inv_area2,
                self.txmin, self.txmax, self.tymin, self.tymax, self.tzmax,
            )
        return self._inside_numpy(Q64)


# --------------------------------------------------------------------------- MillBill-compatible B-Rep sampler
def _meta_json_for_prefix(pref: Path) -> Path | None:
    exact = Path(f"{pref}.json")
    if exact.is_file():
        return exact
    legacy = pref.with_suffix(".json")
    if legacy.is_file():
        return legacy
    return None


def _find_cached_brep_prefix(
    step_path: Path, n_samples: int, seed: int, deflection: float, cache_dir: Path | None
) -> Path | None:
    if cache_dir is None:
        return None
    h = hashlib.sha1(step_path.read_bytes()).hexdigest()[:12]
    stem = f"brep_samples_{h}_{n_samples}_{seed}_{deflection:g}"
    candidates = [cache_dir / stem]
    if cache_dir.is_dir():
        for pbin in sorted(cache_dir.glob(f"**/{stem}.P.bin"), reverse=True):
            candidates.append(Path(str(pbin)[: -len(".P.bin")]))
    for pref in candidates:
        if (
            _meta_json_for_prefix(pref) is not None
            and Path(f"{pref}.P.bin").is_file()
            and Path(f"{pref}.N.bin").is_file()
            and Path(f"{pref}.w.bin").is_file()
            and Path(f"{pref}.face.bin").is_file()
        ):
            return pref
    return None


def _find_freecad_cmd(explicit: str | Path | None) -> Path | None:
    if explicit:
        p = Path(explicit)
        return p if p.is_file() else None
    env_fc = os.environ.get("FREECADCMD", "").strip()
    if env_fc and Path(env_fc).is_file():
        return Path(env_fc)
    for name in ("freecadcmd", "FreeCADCmd", "freecad-cmd"):
        found = shutil.which(name)
        if found:
            return Path(found)
    return None


def load_or_generate_brep_samples(
    step_path: str | Path,
    n_samples: int = 600000,
    *,
    seed: int = 0,
    deflection: float = 0.025,
    cache_dir: str | Path | None = None,
    freecadcmd: str | Path | None = None,
    millbill_src: str | Path | None = None,
) -> dict[str, Any]:
    """Load exact B-Rep surface samples matching MillBill's `verify.brep_samples`."""
    if type(n_samples) is not int or n_samples <= 0:
        raise ValueError(f"n_samples must be a positive integer (got {n_samples!r})")
    sp = Path(step_path).resolve()
    if not sp.is_file():
        raise FileNotFoundError(f"STEP file not found: {sp}")
    cdir = Path(cache_dir).resolve() if cache_dir is not None else None
    pref = _find_cached_brep_prefix(sp, n_samples, seed, deflection, cdir)

    temp_workdir: Path | None = None
    try:
        if pref is None:
            fc_exe = _find_freecad_cmd(freecadcmd)
            if fc_exe is None:
                raise RuntimeError("FreeCADCmd not found. Pass --freecad-cmd or set FREECADCMD, or pass --cache-dir.")
            mb_src = Path(millbill_src) if millbill_src else (Path(os.environ["MILLBILL_SRC"]) if os.environ.get("MILLBILL_SRC") else None)
            sample_script = (mb_src / "cam_agent" / "services" / "fc_scripts" / "sample_brep.py") if mb_src else None
            if sample_script is None or not sample_script.is_file():
                raise RuntimeError("MillBill sample_brep.py not found. Pass --millbill-src /path/to/millbill/src or set MILLBILL_SRC.")
            if cdir is not None:
                workdir = cdir
                workdir.mkdir(parents=True, exist_ok=True)
            else:
                temp_workdir = Path(tempfile.mkdtemp(prefix="brep_samples_"))
                workdir = temp_workdir
            h = hashlib.sha1(sp.read_bytes()).hexdigest()[:12]
            pref = workdir / f"brep_samples_{h}_{n_samples}_{seed}_{deflection:g}"
            req_path = workdir / "sample_brep.request.json"
            resp_path = workdir / "sample_brep.response.json"
            resp_path.unlink(missing_ok=True)
            req_path.write_text(
                json.dumps(
                    {
                        "path": str(sp),
                        "n": int(n_samples),
                        "seed": int(seed),
                        "deflection": float(deflection),
                        "raw": True,
                        "out": str(pref),
                    }
                ),
                encoding="utf-8",
            )
            env = {k: v for k, v in os.environ.items() if not k.startswith(("PYTHONPATH", "PYTHONHOME", "CONDA", "VIRTUAL_ENV"))}
            env["CAM_FC_REQUEST"] = str(req_path)
            env["CAM_FC_RESPONSE"] = str(resp_path)
            proc = subprocess.run(
                [str(fc_exe), str(sample_script)],
                cwd=str(workdir),
                env=env,
                capture_output=True,
                text=True,
                timeout=600,
            )
            if proc.returncode != 0 or not resp_path.is_file():
                raise RuntimeError(
                    f"FreeCAD sample_brep failed (rc={proc.returncode}): {(proc.stdout + proc.stderr)[-1500:]}"
                )
            info = json.loads(resp_path.read_text(encoding="utf-8"))
            if info.get("error"):
                raise RuntimeError(f"FreeCAD sample_brep error: {info['error']}")
            Path(f"{pref}.json").write_text(
                json.dumps({k: v for k, v in info.items() if not k.startswith("_")}, indent=1),
                encoding="utf-8",
            )

        meta_path = _meta_json_for_prefix(pref)
        if meta_path is None:
            raise FileNotFoundError(f"Missing B-rep sample metadata JSON for {pref}")
        info = json.loads(meta_path.read_text(encoding="utf-8"))
        P = np.fromfile(f"{pref}.P.bin", dtype=np.float64).reshape(-1, 3)
        N = np.fromfile(f"{pref}.N.bin", dtype=np.float64).reshape(-1, 3)
        w = np.fromfile(f"{pref}.w.bin", dtype=np.float64)
        face = np.fromfile(f"{pref}.face.bin", dtype=np.int32)
        if not (len(P) == len(N) == len(w) == len(face)):
            raise ValueError(f"Corrupt B-rep sample cache at {pref}")
        return {"P": P, "N": N, "w": w, "face": face, "info": info, "cache_prefix": str(pref)}
    finally:
        if temp_workdir is not None:
            shutil.rmtree(temp_workdir, ignore_errors=True)


# --------------------------------------------------------------------------- Exact MillBill surface_metric
def _require_positive_finite(value: Any, name: str) -> float:
    if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(float(value)) or float(value) <= 0.0:
        raise ValueError(f"{name} must be a finite number > 0 (got {value!r})")
    return float(value)


def probe_ladder(tol: float, max_probe: float = 20.0) -> np.ndarray:
    tol_f = _require_positive_finite(tol, "tol_mm")
    max_f = _require_positive_finite(max_probe, "max_probe_mm")
    if max_f < tol_f:
        raise ValueError(f"max_probe_mm ({max_f}) must be >= tol_mm ({tol_f})")
    return np.asarray(
        sorted(
            {
                round(x, 6)
                for x in [
                    tol_f / 4, tol_f / 2, 3 * tol_f / 4, tol_f, BAND * tol_f,
                    1.5 * tol_f, 2 * tol_f, 3 * tol_f, 5 * tol_f,
                    0.5, 1.0, 2.0, 3.0, 5.0, 10.0, max_f,
                ]
                if 0 < x <= max_f
            }
        ),
        dtype=np.float64,
    )


def _run_length(inside_fn, P: np.ndarray, N: np.ndarray, sign: float, L: np.ndarray, want: bool) -> np.ndarray:
    run = np.zeros(len(P), dtype=np.float64)
    alive = np.arange(len(P), dtype=np.int64)
    for s in L:
        if len(alive) == 0:
            break
        q = P[alive] + (sign * float(s)) * N[alive]
        alive = alive[inside_fn(q) == want]
        run[alive] = float(s)
    return run


def _classify_face_group(
    pts: np.ndarray,
    norms: np.ndarray,
    part_min: np.ndarray,
    part_max: np.ndarray,
) -> str:
    fmin = pts.min(axis=0)
    fmax = pts.max(axis=0)
    mean_n = norms.mean(axis=0)
    mean_n_len = float(np.linalg.norm(mean_n))
    nz_mean = float(norms[:, 2].mean())
    nz_abs_max = float(np.abs(norms[:, 2]).max())
    eps = 0.25

    if nz_mean > 0.95:
        if fmax[2] >= part_max[2] - eps:
            return "top_face"
        span_x = float(fmax[0] - fmin[0])
        span_y = float(fmax[1] - fmin[1])
        if max(span_x, span_y) <= 12.0 and abs(span_x - span_y) <= 1.0:
            return "blind_hole_floor"
        return "pocket_or_slot_floor"
    if nz_mean < -0.95:
        if fmin[2] <= part_min[2] + eps:
            return "bottom_face"
        return "underside_face"

    if 0.35 < nz_mean < 0.92 and fmax[2] >= part_max[2] - 2.0:
        return "top_chamfer"
    if -0.92 < nz_mean < -0.35:
        return "bottom_chamfer"

    if nz_abs_max < 0.15:
        if mean_n_len < 0.15:
            span_x = float(fmax[0] - fmin[0])
            span_y = float(fmax[1] - fmin[1])
            if abs(span_x - span_y) <= 0.5:
                return "hole_wall"
        touches_outer = (
            abs(fmin[0] - part_min[0]) < eps
            or abs(fmax[0] - part_max[0]) < eps
            or abs(fmin[1] - part_min[1]) < eps
            or abs(fmax[1] - part_max[1]) < eps
        )
        if touches_outer and (fmax[0] - fmin[0] > 10.0 or fmax[1] - fmin[1] > 10.0):
            return "outer_wall"
        return "pocket_or_slot_wall"

    return "other_surface"


def _build_residual_breakdown(
    P: np.ndarray,
    N: np.ndarray,
    w: np.ndarray,
    face: np.ndarray,
    excess: np.ndarray,
    gouge: np.ndarray,
    within: np.ndarray,
    tol_mm: float,
) -> tuple[list[dict[str, Any]], list[dict[str, Any]], list[dict[str, Any]]]:
    part_min = P.min(axis=0)
    part_max = P.max(axis=0)
    unique_faces = np.unique(face)

    per_face: list[dict[str, Any]] = []
    by_group: dict[str, dict[str, Any]] = {}

    for fi in unique_faces:
        m = face == fi
        wf = w[m]
        af = float(wf.sum())
        if af <= 0:
            continue
        pf, nf = P[m], N[m]
        ef, gf, winf = excess[m], gouge[m], within[m]
        grp = _classify_face_group(pf, nf, part_min, part_max)
        fmin, fmax, mn = pf.min(axis=0), pf.max(axis=0), nf.mean(axis=0)
        ex_area = float(wf[ef >= tol_mm - 1e-9].sum())
        gg_area = float(wf[gf >= tol_mm - 1e-9].sum())
        win_area = float(wf[winf].sum())
        ex_cm3 = float((wf * ef).sum()) / 1000.0
        gg_cm3 = float((wf * gf).sum()) / 1000.0

        row = {
            "face_id": int(fi) + 1,
            "group": grp,
            "area_mm2": round(af, 2),
            "within_tol_pct": round(100.0 * win_area / af, 2),
            "excess_area_pct": round(100.0 * ex_area / af, 2),
            "gouge_area_pct": round(100.0 * gg_area / af, 2),
            "max_excess_mm": round(float(ef.max()), 3),
            "max_gouge_mm": round(float(gf.max()), 3),
            "excess_cm3": round(ex_cm3, 4),
            "gouge_cm3": round(gg_cm3, 4),
            "mean_normal": [round(float(x), 4) for x in mn],
            "bbox_min_mm": [round(float(x), 3) for x in fmin],
            "bbox_max_mm": [round(float(x), 3) for x in fmax],
        }
        per_face.append(row)

        g = by_group.setdefault(
            grp,
            {
                "group": grp, "face_ids": [], "area_mm2": 0.0,
                "within_area_mm2": 0.0, "excess_area_mm2": 0.0, "gouge_area_mm2": 0.0,
                "excess_cm3": 0.0, "gouge_cm3": 0.0, "max_excess_mm": 0.0, "max_gouge_mm": 0.0,
            },
        )
        g["face_ids"].append(row["face_id"])
        g["area_mm2"] += af
        g["within_area_mm2"] += win_area
        g["excess_area_mm2"] += ex_area
        g["gouge_area_mm2"] += gg_area
        g["excess_cm3"] += ex_cm3
        g["gouge_cm3"] += gg_cm3
        g["max_excess_mm"] = max(g["max_excess_mm"], float(ef.max()))
        g["max_gouge_mm"] = max(g["max_gouge_mm"], float(gf.max()))

    feature_residuals: list[dict[str, Any]] = []
    for grp, g in by_group.items():
        area = max(g["area_mm2"], 1e-9)
        feature_residuals.append(
            {
                "group": grp,
                "face_count": len(g["face_ids"]),
                "face_ids": g["face_ids"],
                "area_mm2": round(g["area_mm2"], 2),
                "within_tol_pct": round(100.0 * g["within_area_mm2"] / area, 2),
                "excess_area_pct": round(100.0 * g["excess_area_mm2"] / area, 2),
                "gouge_area_pct": round(100.0 * g["gouge_area_mm2"] / area, 2),
                "max_excess_mm": round(g["max_excess_mm"], 3),
                "max_gouge_mm": round(g["max_gouge_mm"], 3),
                "excess_cm3": round(g["excess_cm3"], 4),
                "gouge_cm3": round(g["gouge_cm3"], 4),
            }
        )
    feature_residuals.sort(key=lambda r: -(r["excess_cm3"] + r["gouge_cm3"]))

    recommended_repairs: list[dict[str, Any]] = []
    for grp_row in feature_residuals:
        if grp_row["group"] == "top_chamfer" and grp_row["excess_area_pct"] >= 10.0:
            chamfer_faces = [f for f in per_face if f["group"] == "top_chamfer" and f["excess_area_pct"] >= 10.0]
            widths = [round(f["bbox_max_mm"][2] - f["bbox_min_mm"][2], 3) for f in chamfer_faces]
            est_w = round(float(np.median(widths)), 3) if widths else round(grp_row["max_excess_mm"] * math.sqrt(2.0), 3)
            recommended_repairs.append(
                {
                    "action": "create_chamfer",
                    "feature_group": "top_chamfer",
                    "reason": f"{len(chamfer_faces)} top chamfer face(s) have {grp_row['excess_area_pct']}% uncut excess area (max {grp_row['max_excess_mm']} mm)",
                    "estimated_chamfer_width_mm": est_w,
                    "top_z_mm": round(max(f["bbox_max_mm"][2] for f in chamfer_faces), 3),
                    "affected_faces": [
                        {
                            "face_id": f["face_id"],
                            "bbox_min_mm": f["bbox_min_mm"],
                            "bbox_max_mm": f["bbox_max_mm"],
                            "mean_normal": f["mean_normal"],
                            "excess_area_pct": f["excess_area_pct"],
                        }
                        for f in chamfer_faces
                    ],
                }
            )
        elif grp_row["excess_area_pct"] >= 5.0 and grp_row["group"] != "bottom_face":
            recommended_repairs.append(
                {
                    "action": "inspect_or_re_machine",
                    "feature_group": grp_row["group"],
                    "reason": f"{grp_row['group']} has {grp_row['excess_area_pct']}% excess area (max {grp_row['max_excess_mm']} mm, {grp_row['excess_cm3']} cm3)",
                    "face_ids": grp_row["face_ids"],
                }
            )
        if grp_row["gouge_area_pct"] >= 0.5:
            recommended_repairs.append(
                {
                    "action": "fix_gouge",
                    "feature_group": grp_row["group"],
                    "reason": f"{grp_row['group']} has {grp_row['gouge_area_pct']}% gouged area (max {grp_row['max_gouge_mm']} mm, {grp_row['gouge_cm3']} cm3)",
                    "face_ids": grp_row["face_ids"],
                }
            )

    per_face.sort(key=lambda r: -(r["excess_cm3"] + r["gouge_cm3"]))
    return per_face, feature_residuals, recommended_repairs


def evaluate_stl_against_step(
    stl_path: str | Path,
    step_path: str | Path,
    *,
    stl_units: str = "mm",
    tol_mm: float = 0.1,
    n_samples: int = 600000,
    max_probe_mm: float = 20.0,
    cache_dir: str | Path | None = None,
    freecadcmd: str | Path | None = None,
    millbill_src: str | Path | None = None,
) -> dict[str, Any]:
    """Evaluate a cut-stock STL against a target STEP B-Rep using exact MillBill surface metrics."""
    tol_f = _require_positive_finite(tol_mm, "tol_mm")
    max_probe_f = _require_positive_finite(max_probe_mm, "max_probe_mm")
    if max_probe_f < tol_f:
        raise ValueError(f"max_probe_mm ({max_probe_f}) must be >= tol_mm ({tol_f})")
    if type(n_samples) is not int or n_samples <= 0:
        raise ValueError(f"n_samples must be a positive integer (got {n_samples!r})")

    t0 = time.perf_counter()
    tris = load_stl_triangles(stl_path, stl_units=stl_units)
    mesh_info = inspect_mesh(tris)
    t_mesh = time.perf_counter()

    samples = load_or_generate_brep_samples(
        step_path,
        n_samples=n_samples,
        cache_dir=cache_dir,
        freecadcmd=freecadcmd,
        millbill_src=millbill_src,
    )
    t_samples = time.perf_counter()

    oracle = MeshInsideOracle(tris)
    P, N, w, face = samples["P"], samples["N"], samples["w"], samples["face"]
    L = probe_ladder(tol_f, max_probe_f)
    excess = _run_length(oracle.inside, P, N, 1.0, L, True)
    gouge = _run_length(oracle.inside, P, N, -1.0, L, False)
    within = (excess < tol_f - 1e-9) & (gouge < tol_f - 1e-9)
    within_band = (excess < BAND * tol_f - 1e-9) & (gouge < BAND * tol_f - 1e-9)
    t_metric = time.perf_counter()

    area = float(w.sum())
    pct = lambda m: round(100.0 * float(w[m].sum() / area), 2)

    stats = {
        "surface_within_tol_pct": pct(within),
        "surface_within_band_pct": pct(within_band),
        "band_pct": pct(within_band & ~within),
        "band_factor": BAND,
        "tol_mm": tol_f,
        "samples": int(len(P)),
        "samples_on": (samples.get("info") or {}).get("on", "brep"),
        "surface_mm2": round(area, 1),
        "excess_cm3": round(float((w * excess).sum()) / 1000.0, 3),
        "gouge_cm3": round(float((w * gouge).sum()) / 1000.0, 3),
        "max_excess_mm": round(float(excess.max()), 3),
        "max_gouge_mm": round(float(gouge.max()), 3),
        "excess_area_pct": pct(excess >= tol_f - 1e-9),
        "gouge_area_pct": pct(gouge >= tol_f - 1e-9),
        "probe_cap_mm": max_probe_f,
        "metric": "exact",
    }

    per_face, feature_residuals, recommended_repairs = _build_residual_breakdown(
        P, N, w, face, excess, gouge, within, tol_f
    )
    t_end = time.perf_counter()

    return {
        **stats,
        "stats": stats,
        "stl_path": str(Path(stl_path).name),
        "stl_units": stl_units,
        "step_path": str(Path(step_path).name),
        "mesh": mesh_info,
        "feature_residuals": feature_residuals,
        "per_face": per_face,
        "recommended_repairs": recommended_repairs,
        "numba_enabled": HAS_NUMBA,
        "seconds": {
            "total": round(t_end - t0, 2),
            "load_mesh": round(t_mesh - t0, 2),
            "load_samples": round(t_samples - t_mesh, 2),
            "metric": round(t_metric - t_samples, 2),
            "breakdown": round(t_end - t_metric, 2),
        },
    }


def run_self_test() -> dict[str, Any]:
    """Self-contained positive/negative/edge-graze control test on a closed unit-verified box."""
    tris = box_triangles((0.0, 0.0, 0.0), (10.0, 10.0, 10.0))
    oracle = MeshInsideOracle(tris)
    jx0, jy0 = 1.37213e-7, 1.91831e-7
    q_graze = np.array([[5.0 - jx0, 5.0 - jy0, 5.0], [5.0, 5.0, 5.0], [15.0, 5.0, 5.0]], dtype=np.float64)
    r_numba = [bool(x) for x in oracle.inside(q_graze)]
    r_numpy = [bool(x) for x in oracle._inside_numpy(q_graze)]
    assert r_numba == [True, True, False], r_numba
    assert r_numpy == [True, True, False], r_numpy

    with tempfile.TemporaryDirectory(prefix="eval_stl_selftest_") as td:
        stl_mm = write_binary_stl(Path(td) / "box_mm.stl", tris)
        stl_in = write_binary_stl(Path(td) / "box_in.stl", tris / 25.4)
        m_mm = inspect_mesh(load_stl_triangles(stl_mm, "mm"))
        m_in = inspect_mesh(load_stl_triangles(stl_in, "inch"))
        assert m_mm["watertight"] and m_in["watertight"]
        assert abs(m_mm["volume_cm3"] - 1.0) < 1e-3 and abs(m_in["volume_cm3"] - 1.0) < 1e-3

    return {
        "passed": True,
        "numba_enabled": HAS_NUMBA,
        "edge_graze_numba": r_numba,
        "edge_graze_numpy": r_numpy,
        "mesh_roundtrip_mm_cm3": m_mm["volume_cm3"],
        "mesh_roundtrip_in_cm3": m_in["volume_cm3"],
    }


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--stl", type=Path, help="Path to cut-stock .stl file")
    ap.add_argument("--step", type=Path, default=DEFAULT_STEP, help="Path to target .step B-Rep")
    ap.add_argument("--stl-units", default="mm", choices=("inch", "mm"), help="Units of the STL vertices")
    ap.add_argument("--tol-mm", type=float, default=0.1, help="Surface tolerance in mm (default: 0.1)")
    ap.add_argument("--samples", type=int, default=600000, help="Number of B-rep surface samples (default: 600000)")
    ap.add_argument("--cache-dir", type=Path, default=None, help="Optional B-rep sample cache directory")
    ap.add_argument("--freecad-cmd", type=Path, default=None, help="Optional path to FreeCADCmd executable")
    ap.add_argument("--millbill-src", type=Path, default=None, help="Optional path to millbill/src for sample_brep.py")
    ap.add_argument("--out", type=Path, default=None, help="Optional JSON output file path")
    ap.add_argument("--self-test", action="store_true", help="Run built-in mesh, unit-conversion, and edge-graze self-tests")
    args = ap.parse_args()

    if args.self_test:
        res = run_self_test()
    else:
        if not args.stl:
            ap.error("--stl is required unless --self-test is passed")
        res = evaluate_stl_against_step(
            args.stl,
            args.step,
            stl_units=args.stl_units,
            tol_mm=args.tol_mm,
            n_samples=args.samples,
            cache_dir=args.cache_dir,
            freecadcmd=args.freecad_cmd,
            millbill_src=args.millbill_src,
        )

    text = json.dumps(res, indent=2)
    if args.out is not None:
        args.out.parent.mkdir(parents=True, exist_ok=True)
        args.out.write_text(text + "\n", encoding="utf-8")
    print(text)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
