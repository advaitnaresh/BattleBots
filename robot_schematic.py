"""Procedural, illustrative CAD-grade combat-robot schematics.

Geometry is explanatory rather than measured data. Each robot family (and
mechanical sub-variant) is assembled from beveled armor plates, spoked or
toothed weapons, treaded tires with alloy hubs, internal drive electronics, and
articulated actuation linkages.
"""
from __future__ import annotations

import base64
from dataclasses import dataclass, field
from functools import lru_cache
import math
import re
import struct
from typing import Any
import unicodedata
import plotly.graph_objects as go


# ---------------------------------------------------------------------------
# Metadata & dataset mappings
# ---------------------------------------------------------------------------

FAMILY_ORDER = [
    'Vertical spinner',
    'Horizontal spinner',
    'Flipper',
    'Hammer saw',
    'Control / crusher',
    'Hammer',
    'Mixed / modular',
    'Puncher',
    'Full-body spinner',
]

MODEL_INFO: dict[str, tuple[str, str]] = {
    'Vertical spinner': (
        'Vertical spinner',
        'A vertical disc, drum, or beater rotates around a horizontal axle to launch opponents upward using the arena floor as a reaction brace.',
    ),
    'Horizontal spinner': (
        'Horizontal spinner',
        'A bar, disc, or drum spins around a vertical shaft to deliver wide-arc horizontal impacts that deflect or tear at exposed armor.',
    ),
    'Flipper': (
        'Flipper',
        'A hinged wedge spatula driven by high-pressure pneumatics or springs slides beneath opponents and launches them into the air.',
    ),
    'Hammer saw': (
        'Hammer saw',
        'An articulated overhead boom swings a high-RPM carbide circular saw downward over front dustpan forks to strike vulnerable top armor.',
    ),
    'Control / crusher': (
        'Control / crusher',
        'Low front forks capture and control opponents while a hydraulic beak clamps down or lifting arms elevate and drive them into hazards.',
    ),
    'Hammer': (
        'Hammer',
        'A heavily sloped perimeter-armor chassis carries a fast-swinging overhead sledgehammer aimed at top decks and internal components.',
    ),
    'Mixed / modular': (
        'Mixed / modular',
        'Hybrid or modular architectures combine active lifting arms with compact spinners or switch weapon configurations between matchups.',
    ),
    'Puncher': (
        'Puncher',
        'A spinning flywheel drum rides on linear guide rails, spooling up safely inside the armor pocket before sliding forward to punch.',
    ),
    'Full-body spinner': (
        'Full-body spinner',
        'A domed outer shell studded with perimeter teeth rotates around a stationary self-righting mast while wheels stay tucked underneath.',
    ),
    'Other / unclassified': (
        'Other / unclassified',
        'Unconventional geometries—such as oversized-wheel thwackbots—use chassis momentum and large wheel clearances to swing overhead blades.',
    ),
}

VARIANT_OPTIONS: dict[str, list[dict[str, str]]] = {
    'Vertical spinner': [
        {'id': 'disc', 'label': 'Vertical disc / 4WD bar', 'examples': 'Witch Doctor, End Game, Bite Force, Cobalt', 'summary': 'Large-diameter disc or compact vertical bar mounted on a 4WD chassis concentrates energy into upward bites while front wedgelets win ground clearance.'},
        {'id': 'drum', 'label': 'Drum spinner', 'examples': 'Minotaur, Copperhead, HyperShock', 'summary': 'Compact wide steel cylinder with staggered tooth cleats delivers rapid multi-hit uppercuts with low rotational inertia and a tight wheelbase.'},
        {'id': 'eggbeater', 'label': 'Eggbeater', 'examples': 'Riptide, Black Dragon, Glitch', 'summary': 'Open-frame dual-rail rotor combines a drum’s wide engagement zone with high tip speed and open air-gap clearance for deep tooth bite.'},
        {'id': 'bar', 'label': 'Tall vertical bar', 'examples': 'HUGE, Monsoon', 'summary': 'High-reach vertical bar (or oversized wheels flanking a slim central pod) strikes downward onto top armor and avoids low wedges.'},
    ],
    'Horizontal spinner': [
        {'id': 'bar', 'label': 'Horizontal bar', 'examples': 'Tombstone, Bloodsport, Icewave, HiJinx', 'summary': 'Long tapered steel bar mounted on a rigid central spindle maximizes tip reach and stored angular momentum across a wide strike arc.'},
        {'id': 'disc', 'label': 'Undercutter disc', 'examples': 'Valkyrie, Rotator', 'summary': 'Low-slung toothed disc spins just millimeters off the arena floor to shear under opposing wedges and attack exposed tires.'},
        {'id': 'drum', 'label': 'Horizontal drum', 'examples': 'Malice', 'summary': 'Thick, compact horizontal billet rotor trades raw reach for extreme torsional stiffness and shock survivability on impact.'},
    ],
    'Flipper': [
        {'id': 'wedge', 'label': 'Wedge launcher', 'examples': 'Hydra, Bronco, Blip, Lucky', 'summary': 'Flush-fitting hinged front spatula driven by pneumatic rams or coil springs channels energy straight underneath an opponent’s chassis.'},
    ],
    'Hammer saw': [
        {'id': 'overhead', 'label': 'Articulated saw arm', 'examples': 'SawBlaze, Skorpios, Horizon', 'summary': 'Wide three-prong dustpan forks corral opponents against the front wedge while an overhead truss boom brings a spinning carbide saw down on top.'},
    ],
    'Control / crusher': [
        {'id': 'crusher', 'label': 'Hydraulic crusher', 'examples': 'Quantum, Kraken, Petunia', 'summary': 'Twin low bite forks brace the target beneath an arched piercing beak actuated by an oversized rear hydraulic cylinder.'},
        {'id': 'lifter', 'label': 'Lifter / grappler', 'examples': 'Claw Viper, Gruff, Overhaul, Big Dill', 'summary': 'High-traction 4WD wedge chassis pairs front lifting forks with an upper clamp arm to pin, lift, and slam opponents into arena hazards.'},
    ],
    'Hammer': [
        {'id': 'overhead', 'label': 'Overhead hammer', 'examples': 'Beta, Shatter, Blacksmith, Chomp', 'summary': 'Full-perimeter pyramidal wedge armor deflects spinners while a high-speed dorsal hammer delivers concentrated downward blows.'},
    ],
    'Mixed / modular': [
        {'id': 'lifter_spinner', 'label': 'Lifter + vertical disc', 'examples': 'Whiplash, Ribbot, Bombshell', 'summary': 'Articulated front lifting arms carry an active vertical disc at the tip, allowing the driver to either lift opponents or cut at varied heights.'},
        {'id': 'combo', 'label': 'Dual-weapon combo', 'examples': 'Fusion', 'summary': 'Reversible dual-ended layout mounts a horizontal undercutter on one face and a vertical drum on the opposite end.'},
    ],
    'Puncher': [
        {'id': 'puncher', 'label': 'Sliding puncher', 'examples': 'Tantrum', 'summary': 'A heavy spinning flywheel drum stays protected behind armored forks and punches forward along linear rails only on contact.'},
    ],
    'Full-body spinner': [
        {'id': 'shell', 'label': 'Spinning shell', 'examples': 'Captain Shrederator, Gigabyte', 'summary': 'An outer domed steel shell with perimeter tooth bars spins around a stationary central self-righting mast and enclosed drivetrain.'},
    ],
    'Other / unclassified': [
        {'id': 'thwackbot', 'label': 'Oversized thwackbot', 'examples': 'Starchild', 'summary': 'Tall spoked wheels surround a narrow hub body and long overhead thwack blade that whips over the chassis during turns and snaps.'},
    ],
}

ROBOT_ARCHETYPES: dict[str, tuple[str, str]] = {
    'Witch Doctor': ('Vertical spinner', 'disc'),
    'Cobalt': ('Vertical spinner', 'disc'),
    'HyperShock': ('Vertical spinner', 'disc'),
    'Emulsifier': ('Vertical spinner', 'disc'),
    'Free Shipping': ('Vertical spinner', 'disc'),
    'Jackpot': ('Vertical spinner', 'disc'),
    'Lock-Jaw': ('Vertical spinner', 'disc'),
    'MaDCaTter': ('Vertical spinner', 'disc'),
    'RIPeroni': ('Vertical spinner', 'disc'),
    'Bite Force': ('Vertical spinner', 'disc'),
    'End Game': ('Vertical spinner', 'disc'),
    'Death Roll': ('Vertical spinner', 'disc'),
    'Uppercut': ('Vertical spinner', 'disc'),
    'Deep Six': ('Vertical spinner', 'disc'),
    'Yeti': ('Vertical spinner', 'drum'),
    'Minotaur': ('Vertical spinner', 'drum'),
    'Copperhead': ('Vertical spinner', 'drum'),
    'Ominous': ('Vertical spinner', 'drum'),
    'Shreddit Bro': ('Vertical spinner', 'drum'),
    'Switchback': ('Vertical spinner', 'drum'),
    'Riptide': ('Vertical spinner', 'eggbeater'),
    'Black Dragon': ('Vertical spinner', 'eggbeater'),
    'Glitch': ('Vertical spinner', 'eggbeater'),
    'Manta': ('Vertical spinner', 'eggbeater'),
    'Magnitude': ('Vertical spinner', 'eggbeater'),
    'HUGE': ('Vertical spinner', 'bar'),
    'Huge': ('Vertical spinner', 'bar'),
    'Monsoon': ('Vertical spinner', 'bar'),
    'Tombstone': ('Horizontal spinner', 'bar'),
    'Icewave': ('Horizontal spinner', 'bar'),
    'Bloodsport': ('Horizontal spinner', 'bar'),
    'HiJinx': ('Horizontal spinner', 'bar'),
    'Triton': ('Horizontal spinner', 'bar'),
    'Perfect Phoenix': ('Horizontal spinner', 'bar'),
    'Blade': ('Horizontal spinner', 'bar'),
    'Valkyrie': ('Horizontal spinner', 'disc'),
    'Rotator': ('Horizontal spinner', 'disc'),
    'Texas Twister': ('Horizontal spinner', 'disc'),
    'Retrograde': ('Horizontal spinner', 'disc'),
    'Calypso': ('Horizontal spinner', 'disc'),
    "The Disk O' Inferno": ('Horizontal spinner', 'disc'),
    'Malice': ('Horizontal spinner', 'drum'),
    'Hydra': ('Flipper', 'wedge'),
    'Bronco': ('Flipper', 'wedge'),
    'Blip': ('Flipper', 'wedge'),
    'Lucky': ('Flipper', 'wedge'),
    'SubZero': ('Flipper', 'wedge'),
    'Banshee': ('Flipper', 'wedge'),
    'Mammoth': ('Flipper', 'wedge'),
    'SawBlaze': ('Hammer saw', 'overhead'),
    'Skorpios': ('Hammer saw', 'overhead'),
    'Horizon': ('Hammer saw', 'overhead'),
    'Quantum': ('Control / crusher', 'crusher'),
    'Kraken': ('Control / crusher', 'crusher'),
    'Petunia': ('Control / crusher', 'crusher'),
    'Photon Storm': ('Control / crusher', 'crusher'),
    'Claw Viper': ('Control / crusher', 'lifter'),
    'Big Dill': ('Control / crusher', 'lifter'),
    'Gruff': ('Control / crusher', 'lifter'),
    'Overhaul': ('Control / crusher', 'lifter'),
    'DUCK!': ('Control / crusher', 'lifter'),
    'Complete Control': ('Control / crusher', 'lifter'),
    'Beta': ('Hammer', 'overhead'),
    'Shatter': ('Hammer', 'overhead'),
    'Blacksmith': ('Hammer', 'overhead'),
    'Chomp': ('Hammer', 'overhead'),
    'Whiplash': ('Mixed / modular', 'lifter_spinner'),
    'Ribbot': ('Mixed / modular', 'lifter_spinner'),
    'Bombshell': ('Mixed / modular', 'lifter_spinner'),
    'Fusion': ('Mixed / modular', 'combo'),
    'Tantrum': ('Puncher', 'puncher'),
    'Captain Shrederator': ('Full-body spinner', 'shell'),
    'Gigabyte': ('Full-body spinner', 'shell'),
    'Shellshock': ('Full-body spinner', 'shell'),
    'Starchild': ('Other / unclassified', 'thwackbot'),
}


def _robot_key(name: str | None) -> str:
    if not name:
        return ''
    normed = unicodedata.normalize('NFKD', str(name)).encode('ascii', 'ignore').decode().lower()
    return re.sub(r'[^a-z0-9]', '', normed)


_ROBOT_ARCHETYPES_BY_KEY: dict[str, tuple[str, str]] = {
    _robot_key(name): val for name, val in ROBOT_ARCHETYPES.items()
}


# ---------------------------------------------------------------------------
# Vector & polygon utilities
# ---------------------------------------------------------------------------

Vec3 = tuple[float, float, float]
Vec2 = tuple[float, float]


def _sub(a: Vec3, b: Vec3) -> Vec3:
    return (a[0] - b[0], a[1] - b[1], a[2] - b[2])


def _add(a: Vec3, b: Vec3) -> Vec3:
    return (a[0] + b[0], a[1] + b[1], a[2] + b[2])


def _scale(a: Vec3, s: float) -> Vec3:
    return (a[0] * s, a[1] * s, a[2] * s)


def _cross(a: Vec3, b: Vec3) -> Vec3:
    return (
        a[1] * b[2] - a[2] * b[1],
        a[2] * b[0] - a[0] * b[2],
        a[0] * b[1] - a[1] * b[0],
    )


def _dot(a: Vec3, b: Vec3) -> float:
    return a[0] * b[0] + a[1] * b[1] + a[2] * b[2]


def _norm(a: Vec3) -> Vec3:
    mag = math.sqrt(a[0] * a[0] + a[1] * a[1] + a[2] * a[2])
    if mag < 1e-12:
        return (0.0, 0.0, 1.0)
    return (a[0] / mag, a[1] / mag, a[2] / mag)


def _signed_area_2d(pts: list[Vec2]) -> float:
    area = 0.0
    n = len(pts)
    for i in range(n):
        x1, y1 = pts[i]
        x2, y2 = pts[(i + 1) % n]
        area += x1 * y2 - x2 * y1
    return 0.5 * area


def _point_in_tri_2d(p: Vec2, a: Vec2, b: Vec2, c: Vec2) -> bool:
    def s(p1: Vec2, p2: Vec2, p3: Vec2) -> float:
        return (p1[0] - p3[0]) * (p2[1] - p3[1]) - (p2[0] - p3[0]) * (p1[1] - p3[1])
    d1 = s(p, a, b)
    d2 = s(p, b, c)
    d3 = s(p, c, a)
    has_neg = (d1 < -1e-9) or (d2 < -1e-9) or (d3 < -1e-9)
    has_pos = (d1 > 1e-9) or (d2 > 1e-9) or (d3 > 1e-9)
    return not (has_neg and has_pos)


def _triangulate_2d(pts_in: list[Vec2]) -> tuple[list[Vec2], list[tuple[int, int, int]]]:
    """Return CCW polygon points and ear-clipped triangle index tuples."""
    pts = list(pts_in)
    if _signed_area_2d(pts) < 0:
        pts.reverse()
    n = len(pts)
    if n < 3:
        return pts, []
    if n == 3:
        return pts, [(0, 1, 2)]

    remaining = list(range(n))
    tris: list[tuple[int, int, int]] = []
    guard = 0
    max_guard = n * n * 2
    idx = 0
    while len(remaining) > 3 and guard < max_guard:
        guard += 1
        m = len(remaining)
        i_prev = remaining[(idx - 1) % m]
        i_curr = remaining[idx % m]
        i_next = remaining[(idx + 1) % m]
        a, b, c = pts[i_prev], pts[i_curr], pts[i_next]
        cross = (b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0])
        if cross > 1e-9:
            is_ear = True
            for k in remaining:
                if k in (i_prev, i_curr, i_next):
                    continue
                if _point_in_tri_2d(pts[k], a, b, c):
                    is_ear = False
                    break
            if is_ear:
                tris.append((i_prev, i_curr, i_next))
                remaining.pop(idx % m)
                idx = idx % len(remaining)
                continue
        idx = (idx + 1) % m
    if len(remaining) == 3:
        tris.append((remaining[0], remaining[1], remaining[2]))
    return pts, tris


def _inset_polygon_2d(pts_ccw: list[Vec2], dist: float) -> list[Vec2]:
    """Compute a miter-clamped inward offset of a CCW 2D polygon."""
    if dist <= 1e-6 or len(pts_ccw) < 3:
        return list(pts_ccw)
    n = len(pts_ccw)
    normals: list[Vec2] = []
    for i in range(n):
        x1, y1 = pts_ccw[i]
        x2, y2 = pts_ccw[(i + 1) % n]
        dx, dy = x2 - x1, y2 - y1
        length = math.hypot(dx, dy)
        if length < 1e-9:
            normals.append((0.0, 0.0))
        else:
            normals.append((-dy / length, dx / length))

    out: list[Vec2] = []
    for i in range(n):
        n1 = normals[(i - 1) % n]
        n2 = normals[i]
        bis_x = n1[0] + n2[0]
        bis_y = n1[1] + n2[1]
        denom = 1.0 + n1[0] * n2[0] + n1[1] * n2[1]
        bis_len = math.hypot(bis_x, bis_y)
        if bis_len < 1e-6 or denom < 0.2:
            # Clamp extreme acute corners so chamfer never overshoots.
            scale = min(2.0 * dist, dist * 1.414)
            nx, ny = _norm_2d((n1[0] + n2[0], n1[1] + n2[1]))
            out.append((pts_ccw[i][0] + nx * scale, pts_ccw[i][1] + ny * scale))
        else:
            offset_mag = min(dist / max(denom * 0.5 + 0.5, 0.35), 2.2 * dist)
            # Exact line intersection projection along bisector:
            # dot(miter_vec, n1) == dist => miter_len = dist / dot(unit_bis, n1)
            ubx, uby = bis_x / bis_len, bis_y / bis_len
            proj = ubx * n1[0] + uby * n1[1]
            step = min(dist / max(proj, 0.42), 2.3 * dist)
            out.append((pts_ccw[i][0] + ubx * step, pts_ccw[i][1] + uby * step))

    if _signed_area_2d(out) <= 1e-6:
        # Fallback: shrink gently toward centroid if polygon is ultra-thin.
        cx = sum(p[0] for p in pts_ccw) / n
        cy = sum(p[1] for p in pts_ccw) / n
        return [(cx + (p[0] - cx) * 0.85, cy + (p[1] - cy) * 0.85) for p in pts_ccw]
    return out


def _norm_2d(v: Vec2) -> Vec2:
    m = math.hypot(v[0], v[1])
    return (v[0] / m, v[1] / m) if m > 1e-9 else (0.0, 1.0)


def _map_2d_to_3d(u: float, v: float, t: float, axis: str) -> Vec3:
    if axis == 'z':
        return (u, v, t)
    if axis == 'y':
        # Profile in (x=u, z=v) extruded along y=t (swap handedness carefully)
        return (u, t, v)
    return (t, u, v)


# ---------------------------------------------------------------------------
# Mesh accumulator with dihedral CAD crease extraction
# ---------------------------------------------------------------------------

class MeshBuilder:
    """Builds clean triangulated meshes with crisp flat/smooth normals and CAD edges."""

    def __init__(self) -> None:
        self.positions: list[float] = []
        self.normals: list[float] = []
        self.indices: list[int] = []
        self._edge_map: dict[tuple[tuple[int, int, int], tuple[int, int, int]], list[tuple[Vec3, Vec3, Vec3]]] = {}

    def _quant(self, p: Vec3) -> tuple[int, int, int]:
        return (round(p[0] * 5000), round(p[1] * 5000), round(p[2] * 5000))

    def _record_edge(self, a: Vec3, b: Vec3, nrm: Vec3) -> None:
        qa, qb = self._quant(a), self._quant(b)
        if qa == qb:
            return
        key = (qa, qb) if qa < qb else (qb, qa)
        self._edge_map.setdefault(key, []).append((a, b, nrm))

    def add_vert(self, p: Vec3, n: Vec3) -> int:
        idx = len(self.positions) // 3
        self.positions.extend((p[0], p[1], p[2]))
        self.normals.extend((n[0], n[1], n[2]))
        return idx

    def add_tri_flat(self, p0: Vec3, p1: Vec3, p2: Vec3) -> None:
        nrm = _norm(_cross(_sub(p1, p0), _sub(p2, p0)))
        i0 = self.add_vert(p0, nrm)
        i1 = self.add_vert(p1, nrm)
        i2 = self.add_vert(p2, nrm)
        self.indices.extend((i0, i1, i2))
        self._record_edge(p0, p1, nrm)
        self._record_edge(p1, p2, nrm)
        self._record_edge(p2, p0, nrm)

    def add_quad_flat(self, p0: Vec3, p1: Vec3, p2: Vec3, p3: Vec3) -> None:
        nrm = _norm(_cross(_sub(p1, p0), _sub(p2, p0)))
        i0 = self.add_vert(p0, nrm)
        i1 = self.add_vert(p1, nrm)
        i2 = self.add_vert(p2, nrm)
        i3 = self.add_vert(p3, nrm)
        self.indices.extend((i0, i1, i2, i0, i2, i3))
        self._record_edge(p0, p1, nrm)
        self._record_edge(p1, p2, nrm)
        self._record_edge(p2, p3, nrm)
        self._record_edge(p3, p0, nrm)

    def add_tri_smooth(self, p0: Vec3, n0: Vec3, p1: Vec3, n1: Vec3, p2: Vec3, n2: Vec3) -> None:
        face_n = _norm(_cross(_sub(p1, p0), _sub(p2, p0)))
        i0 = self.add_vert(p0, _norm(n0))
        i1 = self.add_vert(p1, _norm(n1))
        i2 = self.add_vert(p2, _norm(n2))
        self.indices.extend((i0, i1, i2))
        self._record_edge(p0, p1, face_n)
        self._record_edge(p1, p2, face_n)
        self._record_edge(p2, p0, face_n)

    def add_extruded_profile(
        self,
        pts_2d: list[Vec2],
        t0: float,
        t1: float,
        axis: str = 'z',
        bevel: float = 0.0,
    ) -> None:
        """Extrude a 2D polygon along `axis` from `t0` to `t1` with optional 45-deg chamfers."""
        if t1 < t0:
            t0, t1 = t1, t0
        span = t1 - t0
        bevel = min(bevel, span * 0.36) if bevel > 0 else 0.0
        ccw, tris = _triangulate_2d(pts_2d)
        if not tris:
            return
        n = len(ccw)

        def to3(uv: Vec2, t: float) -> Vec3:
            return _map_2d_to_3d(uv[0], uv[1], t, axis)

        def add_cap(poly: list[Vec2], t_val: float, flip: bool) -> None:
            for a, b, c in tris:
                pa, pb, pc = to3(poly[a], t_val), to3(poly[b], t_val), to3(poly[c], t_val)
                # Ensure normal faces outward along extrusion axis
                tri_n = _cross(_sub(pb, pa), _sub(pc, pa))
                axis_dir = (0.0, 0.0, 1.0) if axis == 'z' else (0.0, 1.0, 0.0) if axis == 'y' else (1.0, 0.0, 0.0)
                want_pos = not flip
                is_pos = _dot(tri_n, axis_dir) >= 0
                if want_pos == is_pos:
                    self.add_tri_flat(pa, pb, pc)
                else:
                    self.add_tri_flat(pa, pc, pb)

        def add_ring(poly_a: list[Vec2], ta: float, poly_b: list[Vec2], tb: float) -> None:
            for i in range(n):
                j = (i + 1) % n
                p00 = to3(poly_a[i], ta)
                p10 = to3(poly_a[j], ta)
                p11 = to3(poly_b[j], tb)
                p01 = to3(poly_b[i], tb)
                if axis == 'y':
                    self.add_quad_flat(p00, p01, p11, p10)
                else:
                    self.add_quad_flat(p00, p10, p11, p01)

        if bevel > 1e-5:
            inset = _inset_polygon_2d(ccw, bevel)
            add_cap(inset, t0, flip=True)
            add_ring(inset, t0, ccw, t0 + bevel)
            add_ring(ccw, t0 + bevel, ccw, t1 - bevel)
            add_ring(ccw, t1 - bevel, inset, t1)
            add_cap(inset, t1, flip=False)
        else:
            add_cap(ccw, t0, flip=True)
            add_ring(ccw, t0, ccw, t1)
            add_cap(ccw, t1, flip=False)

    def add_box(self, center: Vec3, size: Vec3, bevel: float = 0.012) -> None:
        cx, cy, cz = center
        hx, hy, hz = size[0] * 0.5, size[1] * 0.5, size[2] * 0.5
        b = min(bevel, hx * 0.4, hy * 0.4, hz * 0.4) if bevel > 0 else 0.0
        if b > 1e-4:
            # Use beveled octagon-like corners on Z-extrusion for full 3-axis chamfer feel
            pts = [
                (cx - hx + b, cy - hy),
                (cx + hx - b, cy - hy),
                (cx + hx, cy - hy + b),
                (cx + hx, cy + hy - b),
                (cx + hx - b, cy + hy),
                (cx - hx + b, cy + hy),
                (cx - hx, cy + hy - b),
                (cx - hx, cy - hy + b),
            ]
            self.add_extruded_profile(pts, cz - hz, cz + hz, axis='z', bevel=b)
        else:
            pts = [(cx - hx, cy - hy), (cx + hx, cy - hy), (cx + hx, cy + hy), (cx - hx, cy + hy)]
            self.add_extruded_profile(pts, cz - hz, cz + hz, axis='z', bevel=0.0)

    def add_cylinder_oriented(
        self,
        p0: Vec3,
        p1: Vec3,
        r0: float,
        r1: float | None = None,
        segments: int = 24,
        bevel: float = 0.0,
        cap0: bool = True,
        cap1: bool = True,
    ) -> None:
        """Build an arbitrary-axis smooth cylinder/frustum from p0 to p1."""
        r1 = r0 if r1 is None else r1
        axis_v = _sub(p1, p0)
        length = math.sqrt(_dot(axis_v, axis_v))
        if length < 1e-8:
            return
        ez = _scale(axis_v, 1.0 / length)
        ref = (0.0, 0.0, 1.0) if abs(ez[2]) < 0.9 else (1.0, 0.0, 0.0)
        ex = _norm(_cross(ref, ez))
        ey = _norm(_cross(ez, ex))

        def ring_pts(t_dist: float, rad: float) -> tuple[list[Vec3], list[Vec3]]:
            c = _add(p0, _scale(ez, t_dist))
            pts: list[Vec3] = []
            dirs: list[Vec3] = []
            for i in range(segments):
                ang = 2.0 * math.pi * i / segments
                ca, sa = math.cos(ang), math.sin(ang)
                radial = (ex[0] * ca + ey[0] * sa, ex[1] * ca + ey[1] * sa, ex[2] * ca + ey[2] * sa)
                pts.append(_add(c, _scale(radial, rad)))
                dirs.append(radial)
            return pts, dirs

        b = min(bevel, length * 0.25, r0 * 0.28, r1 * 0.28) if bevel > 0 else 0.0
        if b > 1e-4:
            rings = [
                ring_pts(0.0, max(r0 - b, 0.002)),
                ring_pts(b, r0),
                ring_pts(length - b, r1),
                ring_pts(length, max(r1 - b, 0.002)),
            ]
        else:
            rings = [ring_pts(0.0, r0), ring_pts(length, r1)]

        for k in range(len(rings) - 1):
            pts_a, dirs_a = rings[k]
            pts_b, dirs_b = rings[k + 1]
            # Blend normal smoothly on main barrel, crisp bevel angle on chamfer bands
            for i in range(segments):
                j = (i + 1) % segments
                p00, p10 = pts_a[i], pts_a[j]
                p11, p01 = pts_b[j], pts_b[i]
                if len(rings) == 4 and k in (0, 2):
                    self.add_quad_flat(p00, p10, p11, p01)
                else:
                    n00, n10 = dirs_a[i], dirs_a[j]
                    n11, n01 = dirs_b[j], dirs_b[i]
                    self.add_tri_smooth(p00, n00, p10, n10, p11, n11)
                    self.add_tri_smooth(p00, n00, p11, n11, p01, n01)

        if cap0:
            pts0, _ = rings[0]
            c0 = p0
            for i in range(segments):
                j = (i + 1) % segments
                self.add_tri_flat(c0, pts0[j], pts0[i])
        if cap1:
            pts1, _ = rings[-1]
            c1 = p1
            for i in range(segments):
                j = (i + 1) % segments
                self.add_tri_flat(c1, pts1[i], pts1[j])

    def add_cylinder_axis(
        self,
        center: Vec3,
        radius: float,
        width: float,
        axis: str = 'y',
        segments: int = 28,
        bevel: float = 0.0,
    ) -> None:
        hx, hy, hz = (
            (width * 0.5, 0.0, 0.0) if axis == 'x' else
            (0.0, width * 0.5, 0.0) if axis == 'y' else
            (0.0, 0.0, width * 0.5)
        )
        p0 = (center[0] - hx, center[1] - hy, center[2] - hz)
        p1 = (center[0] + hx, center[1] + hy, center[2] + hz)
        self.add_cylinder_oriented(p0, p1, radius, radius, segments=segments, bevel=bevel)

    def add_annulus(
        self,
        center: Vec3,
        r_inner: float,
        r_outer: float,
        width: float,
        axis: str = 'y',
        segments: int = 36,
        bevel: float = 0.0,
        tooth_profile: list[float] | None = None,
    ) -> None:
        """Build a watertight hollow ring/disc (optionally with variable outer tooth radii)."""
        hx, hy, hz = (
            (width * 0.5, 0.0, 0.0) if axis == 'x' else
            (0.0, width * 0.5, 0.0) if axis == 'y' else
            (0.0, 0.0, width * 0.5)
        )
        cx, cy, cz = center
        t0, t1 = (-width * 0.5, width * 0.5)
        b = min(bevel, width * 0.28, (r_outer - r_inner) * 0.25) if bevel > 0 else 0.0

        def ring_pt(rad: float, ang: float, t: float) -> Vec3:
            u = rad * math.cos(ang)
            v = rad * math.sin(ang)
            if axis == 'y':
                return (cx + u, cy + t, cz + v)
            if axis == 'x':
                return (cx + t, cy + u, cz + v)
            return (cx + u, cy + v, cz + t)

        def outer_r(i: int) -> float:
            if tooth_profile is not None:
                return tooth_profile[i % len(tooth_profile)]
            return r_outer

        n = len(tooth_profile) if tooth_profile is not None else segments
        for i in range(n):
            j = (i + 1) % n
            ai = 2.0 * math.pi * i / n
            aj = 2.0 * math.pi * j / n
            ro_i, ro_j = outer_r(i), outer_r(j)
            ri_b = r_inner + b * 0.5
            ro_ib = max(ro_i - b * 0.5, r_inner + 0.01)
            ro_jb = max(ro_j - b * 0.5, r_inner + 0.01)

            # Front & back flat annular faces
            if b > 1e-4:
                self.add_quad_flat(ring_pt(ri_b, ai, t1), ring_pt(ro_ib, ai, t1), ring_pt(ro_jb, aj, t1), ring_pt(ri_b, aj, t1))
                self.add_quad_flat(ring_pt(ri_b, aj, t0), ring_pt(ro_jb, aj, t0), ring_pt(ro_ib, ai, t0), ring_pt(ri_b, ai, t0))
                # Outer chamfers & outer rim
                self.add_quad_flat(ring_pt(ro_ib, ai, t1), ring_pt(ro_i, ai, t1 - b), ring_pt(ro_j, aj, t1 - b), ring_pt(ro_jb, aj, t1))
                self.add_quad_flat(ring_pt(ro_i, ai, t1 - b), ring_pt(ro_i, ai, t0 + b), ring_pt(ro_j, aj, t0 + b), ring_pt(ro_j, aj, t1 - b))
                self.add_quad_flat(ring_pt(ro_i, ai, t0 + b), ring_pt(ro_ib, ai, t0), ring_pt(ro_jb, aj, t0), ring_pt(ro_j, aj, t0 + b))
                # Inner chamfers & inner bore
                self.add_quad_flat(ring_pt(r_inner, ai, t1 - b), ring_pt(ri_b, ai, t1), ring_pt(ri_b, aj, t1), ring_pt(r_inner, aj, t1 - b))
                self.add_quad_flat(ring_pt(r_inner, ai, t0 + b), ring_pt(r_inner, ai, t1 - b), ring_pt(r_inner, aj, t1 - b), ring_pt(r_inner, aj, t0 + b))
                self.add_quad_flat(ring_pt(ri_b, ai, t0), ring_pt(r_inner, ai, t0 + b), ring_pt(r_inner, aj, t0 + b), ring_pt(ri_b, aj, t0))
            else:
                self.add_quad_flat(ring_pt(r_inner, ai, t1), ring_pt(ro_i, ai, t1), ring_pt(ro_j, aj, t1), ring_pt(r_inner, aj, t1))
                self.add_quad_flat(ring_pt(r_inner, aj, t0), ring_pt(ro_j, aj, t0), ring_pt(ro_i, ai, t0), ring_pt(r_inner, ai, t0))
                self.add_quad_flat(ring_pt(ro_i, ai, t1), ring_pt(ro_i, ai, t0), ring_pt(ro_j, aj, t0), ring_pt(ro_j, aj, t1))
                self.add_quad_flat(ring_pt(r_inner, ai, t0), ring_pt(r_inner, ai, t1), ring_pt(r_inner, aj, t1), ring_pt(r_inner, aj, t0))

    def add_coil_spring(
        self,
        p0: Vec3,
        p1: Vec3,
        coil_radius: float = 0.06,
        wire_radius: float = 0.015,
        coils: float = 6.0,
        steps_per_coil: int = 10,
        tube_sides: int = 6,
    ) -> None:
        """Build a 3D helical tube spring connecting p0 and p1."""
        axis_v = _sub(p1, p0)
        length = math.sqrt(_dot(axis_v, axis_v))
        if length < 1e-5:
            return
        ez = _scale(axis_v, 1.0 / length)
        ref = (0.0, 0.0, 1.0) if abs(ez[2]) < 0.9 else (1.0, 0.0, 0.0)
        ex = _norm(_cross(ref, ez))
        ey = _norm(_cross(ez, ex))

        total_steps = max(int(coils * steps_per_coil), 24)
        spine: list[Vec3] = []
        for s in range(total_steps + 1):
            frac = s / total_steps
            ang = 2.0 * math.pi * coils * frac
            # Taper end loops slightly into end axis
            rad = coil_radius * min(1.0, frac * 8.0, (1.0 - frac) * 8.0)
            c = _add(p0, _scale(ez, frac * length))
            off = _add(_scale(ex, rad * math.cos(ang)), _scale(ey, rad * math.sin(ang)))
            spine.append(_add(c, off))

        rings: list[tuple[list[Vec3], list[Vec3]]] = []
        for s in range(len(spine)):
            tang = _norm(_sub(spine[min(s + 1, len(spine) - 1)], spine[max(s - 1, 0)]))
            r_ref = ez if abs(_dot(tang, ez)) < 0.9 else ex
            b1 = _norm(_cross(tang, r_ref))
            b2 = _norm(_cross(tang, b1))
            pts: list[Vec3] = []
            dirs: list[Vec3] = []
            for k in range(tube_sides):
                ang = 2.0 * math.pi * k / tube_sides
                d = _add(_scale(b1, math.cos(ang)), _scale(b2, math.sin(ang)))
                pts.append(_add(spine[s], _scale(d, wire_radius)))
                dirs.append(d)
            rings.append((pts, dirs))

        for s in range(len(rings) - 1):
            pts_a, dirs_a = rings[s]
            pts_b, dirs_b = rings[s + 1]
            for k in range(tube_sides):
                k2 = (k + 1) % tube_sides
                self.add_tri_smooth(pts_a[k], dirs_a[k], pts_a[k2], dirs_a[k2], pts_b[k2], dirs_b[k2])
                self.add_tri_smooth(pts_a[k], dirs_a[k], pts_b[k2], dirs_b[k2], pts_b[k], dirs_b[k])

    def add_oriented_bar(self, p0: Vec3, p1: Vec3, width: float, thickness: float, bevel: float = 0.008) -> None:
        """Build a chamfered rectangular strut from p0 to p1."""
        axis_v = _sub(p1, p0)
        length = math.sqrt(_dot(axis_v, axis_v))
        if length < 1e-6:
            return
        ex = _scale(axis_v, 1.0 / length)
        ref = (0.0, 1.0, 0.0) if abs(ex[1]) < 0.9 else (0.0, 0.0, 1.0)
        ez = _norm(_cross(ex, ref))
        ey = _norm(_cross(ez, ex))

        hw, ht = width * 0.5, thickness * 0.5
        b = min(bevel, hw * 0.35, ht * 0.35)
        cross_pts = [
            (-hw + b, -ht), (hw - b, -ht),
            (hw, -ht + b), (hw, ht - b),
            (hw - b, ht), (-hw + b, ht),
            (-hw, ht - b), (-hw, -ht + b),
        ]
        m = len(cross_pts)

        def to_world(x_along: float, y_loc: float, z_loc: float) -> Vec3:
            p = _add(p0, _scale(ex, x_along))
            p = _add(p, _scale(ey, y_loc))
            return _add(p, _scale(ez, z_loc))

        ring0 = [to_world(0.0, u, v) for u, v in cross_pts]
        ring1 = [to_world(length, u, v) for u, v in cross_pts]
        for i in range(m):
            j = (i + 1) % m
            self.add_quad_flat(ring0[i], ring1[i], ring1[j], ring0[j])
        for i in range(1, m - 1):
            self.add_tri_flat(ring0[0], ring0[i + 1], ring0[i])
            self.add_tri_flat(ring1[0], ring1[i], ring1[i + 1])

    def bounds(self) -> tuple[Vec3, Vec3]:
        if not self.positions:
            return ((0.0, 0.0, 0.0), (0.0, 0.0, 0.0))
        xs = self.positions[0::3]
        ys = self.positions[1::3]
        zs = self.positions[2::3]
        return ((min(xs), min(ys), min(zs)), (max(xs), max(ys), max(zs)))

    def sharp_edges(self, cos_threshold: float = 0.848) -> list[float]:
        """Return flattened [x0,y0,z0, x1,y1,z1, ...] for sharp crease & boundary edges."""
        lines: list[float] = []
        for entries in self._edge_map.values():
            if len(entries) == 1:
                a, b, _ = entries[0]
                lines.extend((*a, *b))
            else:
                n0 = entries[0][2]
                sharp = any(_dot(n0, e[2]) < cos_threshold for e in entries[1:])
                if sharp:
                    a, b, _ = entries[0]
                    lines.extend((*a, *b))
        return lines

    def pack_binary(self) -> dict[str, Any]:
        pos = self.positions
        nrm = self.normals
        idx = self.indices
        edg = self.sharp_edges()
        bmin, bmax = self.bounds()
        return {
            'pos': base64.b64encode(struct.pack(f'<{len(pos)}f', *pos)).decode('ascii'),
            'nrm': base64.b64encode(struct.pack(f'<{len(nrm)}f', *nrm)).decode('ascii'),
            'idx': base64.b64encode(struct.pack(f'<{len(idx)}H', *idx)).decode('ascii'),
            'edg': base64.b64encode(struct.pack(f'<{len(edg)}f', *edg)).decode('ascii'),
            'vCount': len(pos) // 3,
            'iCount': len(idx),
            'eCount': len(edg) // 3,
            'bounds': [list(bmin), list(bmax)],
        }


# ---------------------------------------------------------------------------
# Part specification & high-level mechanical assembly helpers
# ---------------------------------------------------------------------------

@dataclass
class Part:
    id: str
    name: str
    role: str  # 'weapon' | 'armor' | 'drivetrain' | 'internal' | 'ground_game'
    description: str
    color: str
    metalness: float = 0.78
    roughness: float = 0.34
    mesh: MeshBuilder = field(default_factory=MeshBuilder)
    explode: Vec3 = (0.0, 0.0, 0.0)
    pivot: Vec3 = (0.0, 0.0, 0.0)
    parent: str | None = None
    anim: dict[str, Any] | None = None
    anchor: Vec3 | None = None
    show_label: bool = False

    def to_dict(self) -> dict[str, Any]:
        bmin, bmax = self.mesh.bounds()
        anchor = self.anchor or (
            0.5 * (bmin[0] + bmax[0]),
            0.5 * (bmin[1] + bmax[1]),
            0.5 * (bmin[2] + bmax[2]),
        )
        return {
            'id': self.id,
            'name': self.name,
            'role': self.role,
            'description': self.description,
            'color': self.color,
            'metalness': self.metalness,
            'roughness': self.roughness,
            'explode': list(self.explode),
            'pivot': list(self.pivot),
            'parent': self.parent,
            'anim': self.anim,
            'anchor': list(anchor),
            'showLabel': self.show_label,
            'mesh': self.mesh.pack_binary(),
        }


class RobotAssembly:
    """Collects mechanical parts & dynamic linkages for a combat robot schematic."""

    def __init__(self, family: str, variant: str, title: str, subtitle: str) -> None:
        self.family = family
        self.variant = variant
        self.title = title
        self.subtitle = subtitle
        self.parts: dict[str, Part] = {}
        self.links: list[dict[str, Any]] = []

    def part(
        self,
        pid: str,
        name: str,
        role: str,
        description: str,
        color: str,
        metalness: float = 0.78,
        roughness: float = 0.35,
        explode: Vec3 = (0.0, 0.0, 0.0),
        pivot: Vec3 = (0.0, 0.0, 0.0),
        parent: str | None = None,
        anim: dict[str, Any] | None = None,
        anchor: Vec3 | None = None,
        show_label: bool = False,
    ) -> Part:
        if pid not in self.parts:
            self.parts[pid] = Part(
                id=pid,
                name=name,
                role=role,
                description=description,
                color=color,
                metalness=metalness,
                roughness=roughness,
                explode=explode,
                pivot=pivot,
                parent=parent,
                anim=anim,
                anchor=anchor,
                show_label=show_label,
            )
        return self.parts[pid]

    def add_link(
        self,
        lid: str,
        from_part: str | None,
        from_pt: Vec3,
        to_part: str | None,
        to_pt: Vec3,
        radius: float = 0.028,
        color: str = '#cbd5e1',
        kind: str = 'rod',
        coils: float = 6.0,
        explode: Vec3 = (0.0, 0.0, 0.0),
    ) -> None:
        """Register a dynamic actuator rod or spring stretched between two transformed points."""
        length = math.sqrt(_dot(_sub(to_pt, from_pt), _sub(to_pt, from_pt)))
        mb = MeshBuilder()
        if kind == 'spring':
            mb.add_coil_spring((0.0, 0.0, 0.0), (0.0, 0.0, 1.0), coil_radius=radius, wire_radius=radius * 0.25, coils=coils)
        else:
            mb.add_cylinder_oriented((0.0, 0.0, 0.0), (0.0, 0.0, 1.0), radius, radius, segments=16, bevel=0.04)
        self.links.append({
            'id': lid,
            'fromPart': from_part,
            'fromPt': list(from_pt),
            'toPart': to_part,
            'toPt': list(to_pt),
            'restLength': max(length, 1e-4),
            'color': color,
            'metalness': 0.85,
            'roughness': 0.25,
            'explode': list(explode),
            'mesh': mb.pack_binary(),
        })


# Shared steel / accent palette matching the BattleBox dark arena theme
STEEL_DARK = '#344152'
STEEL_MID = '#5d6d81'
STEEL_LIGHT = '#8fa0b3'
TITANIUM = '#aebdcb'
TIRE_RUBBER = '#1b2129'
RIM_ALLOY = '#546478'
HUB_STEEL = '#cfd9e3'
ORANGE = '#ff9d32'
ORANGE_DARK = '#d67818'
BLUE = '#58a9dc'
COPPER = '#d97736'


def _add_treaded_wheels(
    asm: RobotAssembly,
    positions: list[tuple[float, float, float]],
    radius: float = 0.25,
    width: float = 0.20,
    treads: int = 14,
    spoked: bool = False,
    accent: str = ORANGE,
) -> None:
    """Add detailed treaded tires, recessed alloy rims, and bolted steel hubs."""
    tire = asm.part(
        'tires',
        'Vulcanized drive tires',
        'drivetrain',
        'High-grip treaded rubber tires transfer motor torque into pushing power and rapid recovery after big impacts.',
        TIRE_RUBBER,
        metalness=0.06,
        roughness=0.88,
        explode=(0.0, 0.0, -0.04),
        show_label=True,
    )
    rim = asm.part(
        'wheel_rims',
        'CNC alloy wheel hubs',
        'drivetrain',
        'Recessed machined hubs and spoke rings resist side-impacts and anchor drive shafts with steel lug fasteners.',
        RIM_ALLOY,
        metalness=0.84,
        roughness=0.28,
        explode=(0.0, 0.0, -0.04),
    )
    hub = asm.part(
        'wheel_bolts',
        'Axle caps & lug bolts',
        'drivetrain',
        'Hardened steel drive shafts and hex bolt circles transmit high-torque brushless drive power directly to each wheel.',
        HUB_STEEL,
        metalness=0.92,
        roughness=0.20,
        explode=(0.0, 0.0, -0.04),
    )

    for wx, wy, wz in positions:
        sign_y = 1.0 if wy >= 0 else -1.0
        if spoked:
            # Giant spoked wheel (HUGE / Starchild style), outermost lugs reach exact `radius`
            carcass_r = radius * 0.94
            tire.mesh.add_annulus((wx, wy, wz), radius * 0.80, carcass_r, width, axis='y', segments=32, bevel=0.02)
            for k in range(treads):
                ang = 2.0 * math.pi * k / treads
                p0 = (wx + (carcass_r - 0.002) * math.cos(ang), wy, wz + (carcass_r - 0.002) * math.sin(ang))
                p1 = (wx + radius * math.cos(ang), wy, wz + radius * math.sin(ang))
                tire.mesh.add_oriented_bar(p0, p1, width * 0.88, 0.055, bevel=0.008)
            rim.mesh.add_annulus((wx, wy, wz), radius * 0.68, radius * 0.80, width * 0.75, axis='y', segments=28, bevel=0.01)
            rim.mesh.add_cylinder_axis((wx, wy, wz), radius * 0.22, width * 0.95, axis='y', segments=18, bevel=0.01)
            for s in range(6):
                ang = 2.0 * math.pi * s / 6
                p_in = (wx + radius * 0.16 * math.cos(ang), wy, wz + radius * 0.16 * math.sin(ang))
                p_out = (wx + radius * 0.72 * math.cos(ang), wy, wz + radius * 0.72 * math.sin(ang))
                rim.mesh.add_oriented_bar(p_in, p_out, width * 0.44, 0.055, bevel=0.008)
            hub.mesh.add_cylinder_axis((wx, wy, wz), radius * 0.11, width * 1.15, axis='y', segments=14, bevel=0.008)
        else:
            # Solid combat tire with radial treads touching z = wz - radius cleanly
            lug_len = min(0.028, radius * 0.12)
            carcass_r = radius - lug_len
            tire.mesh.add_annulus((wx, wy, wz), radius * 0.54, carcass_r, width, axis='y', segments=24, bevel=0.022)
            lug_w = width * 0.84
            lug_thick = 2.0 * math.pi * radius / (treads * 2.3)
            for k in range(treads):
                ang = 2.0 * math.pi * k / treads
                p_in = (wx + (carcass_r - 0.002) * math.cos(ang), wy, wz + (carcass_r - 0.002) * math.sin(ang))
                p_out = (wx + radius * math.cos(ang), wy, wz + radius * math.sin(ang))
                tire.mesh.add_oriented_bar(p_in, p_out, lug_w, lug_thick, bevel=0.005)

            rim.mesh.add_cylinder_axis((wx, wy, wz), radius * 0.55, width * 0.72, axis='y', segments=20, bevel=0.01)
            rim.mesh.add_annulus((wx, wy + sign_y * width * 0.36, wz), radius * 0.46, radius * 0.56, width * 0.14, axis='y', segments=20, bevel=0.006)
            hub.mesh.add_cylinder_axis((wx, wy, wz), radius * 0.20, width * 0.94, axis='y', segments=14, bevel=0.008)
            bolt_y = wy + sign_y * (width * 0.40)
            for b in range(6):
                ang = 2.0 * math.pi * b / 6
                bx = wx + radius * 0.34 * math.cos(ang)
                bz = wz + radius * 0.34 * math.sin(ang)
                hub.mesh.add_cylinder_axis((bx, bolt_y, bz), radius * 0.052, 0.036, axis='y', segments=6)

        if positions:
            wx0, wy0, wz0 = positions[0]
            tire.anchor = (wx0, wy0, wz0)


def _add_internal_bay(asm: RobotAssembly, center_x: float = -0.25, z_floor: float = 0.14, scale: float = 1.0) -> None:
    """Populate the internal electronics & brushless drive bay (revealed in Exploded View)."""
    motors = asm.part(
        'internals_drive',
        'Brushless drive & ESC bay',
        'internal',
        'Dual brushless drive motors, finned speed-controller heatsinks, and high-discharge LiPo packs power wheel torque and weapon spin-up.',
        '#4b596a',
        metalness=0.82,
        roughness=0.32,
        explode=(0.0, 0.0, 0.22),
        show_label=False,
    )
    wiring = asm.part(
        'internals_wiring',
        'Power harness & LiPo cells',
        'internal',
        'Shock-mounted LiPo battery packs and heavy-gauge silicone power leads sustain peak amperage surges under stall loads.',
        COPPER,
        metalness=0.35,
        roughness=0.45,
        explode=(0.0, 0.0, 0.26),
    )

    # Dual cylindrical brushless drive motors
    for sy in (-0.30 * scale, 0.30 * scale):
        motors.mesh.add_cylinder_axis((center_x - 0.18 * scale, sy, z_floor + 0.11 * scale), 0.105 * scale, 0.28 * scale, axis='y', segments=18, bevel=0.015)
        wiring.mesh.add_cylinder_axis((center_x - 0.18 * scale, sy * 0.48, z_floor + 0.11 * scale), 0.092 * scale, 0.05 * scale, axis='y', segments=16, bevel=0.008)

    # Central finned ESC heatsink block + battery pack
    motors.mesh.add_box((center_x + 0.12 * scale, 0.0, z_floor + 0.10 * scale), (0.32 * scale, 0.42 * scale, 0.13 * scale), bevel=0.015)
    for fin in range(-2, 3):
        motors.mesh.add_box((center_x + 0.12 * scale, fin * 0.07 * scale, z_floor + 0.18 * scale), (0.28 * scale, 0.025 * scale, 0.03 * scale), bevel=0.004)
    wiring.mesh.add_box((center_x - 0.38 * scale, 0.0, z_floor + 0.09 * scale), (0.26 * scale, 0.48 * scale, 0.12 * scale), bevel=0.012)
    # Silicone lead rails running forward
    for sy in (-0.12 * scale, 0.12 * scale):
        wiring.mesh.add_box((center_x + 0.26 * scale, sy, z_floor + 0.11 * scale), (0.34 * scale, 0.032 * scale, 0.032 * scale), bevel=0.006)
    motors.anchor = (center_x + 0.10 * scale, 0.0, z_floor + 0.16 * scale)


def _add_armored_chassis(
    asm: RobotAssembly,
    x_rear: float = -0.95,
    x_front: float = 0.62,
    y_half: float = 0.72,
    z_bot: float = 0.08,
    z_top: float = 0.40,
    pocket_y: float = 0.0,
    pocket_x: float = 0.15,
    accent: str = ORANGE,
    top_plate_explode_z: float = 0.56,
) -> None:
    """Build a multi-piece beveled steel combat chassis with removable top armor plate & side skirts."""
    chassis = asm.part(
        'chassis_frame',
        'Armored billet chassis',
        'armor',
        'Sloped welded steel and aluminum frame rails absorb kinetic shock while keeping wheel pods shielded and center of mass low.',
        STEEL_MID,
        metalness=0.82,
        roughness=0.34,
        explode=(0.0, 0.0, -0.02),
        show_label=True,
    )
    skirts = asm.part(
        'armor_skirts',
        'Sloped side & cheek armor',
        'armor',
        'Angled outer armor plates deflect horizontal bars and turn glancing impacts away from drive wheels and bearings.',
        STEEL_DARK,
        metalness=0.72,
        roughness=0.42,
        explode=(0.0, 0.0, 0.10),
    )
    top = asm.part(
        'top_armor',
        'Top deck armor plate',
        'armor',
        'Removable bolted top armor shields internal electronics from overhead hammer saws while providing structural stiffness.',
        STEEL_LIGHT,
        metalness=0.84,
        roughness=0.30,
        explode=(0.0, 0.0, top_plate_explode_z),
    )
    trim = asm.part(
        'chassis_trim',
        'Reinforcement rails & fasteners',
        'armor',
        'Hardened wear strips and recessed hex fasteners tie the outer wedge panels into the inner bulkhead.',
        accent,
        metalness=0.58,
        roughness=0.36,
        explode=(0.0, 0.0, top_plate_explode_z + 0.04),
    )

    # Belly pan
    length = x_front - x_rear
    cx = 0.5 * (x_rear + x_front)
    chassis.mesh.add_box((cx - 0.08, 0.0, z_bot + 0.03), (length * 0.88, y_half * 1.65, 0.06), bevel=0.01)

    # Inner frame walls flanking internal electronics bay
    for sy in (-1.0, 1.0):
        chassis.mesh.add_box((cx - 0.10, sy * (y_half * 0.56), 0.5 * (z_bot + z_top)), (length * 0.82, 0.09, z_top - z_bot - 0.04), bevel=0.01)

    # Sloped rear & side wedge cheeks
    if pocket_y > 0.05:
        # Twin front cheek wedges flanking an open weapon pocket!
        for sy in (-1.0, 1.0):
            w_inner = pocket_y
            w_outer = y_half * 0.86
            y0, y1 = (w_inner, w_outer) if sy > 0 else (-w_outer, -w_inner)
            profile = [
                (x_rear + 0.14, z_bot + 0.02),
                (x_front + 0.22, z_bot - 0.02),
                (x_front + 0.25, z_bot + 0.06),
                (x_front - 0.08, z_top - 0.03),
                (x_rear + 0.06, z_top - 0.03),
                (x_rear, z_bot + 0.12),
            ]
            skirts.mesh.add_extruded_profile(profile, y0, y1, axis='y', bevel=0.018)
            # Accent stripe along cheek bevel
            trim.mesh.add_box((0.5 * (x_front + x_rear + 0.12), sy * 0.5 * (w_inner + w_outer), z_top - 0.035), (length * 0.42, 0.05, 0.035), bevel=0.006)
    else:
        # Full-width sloped wedge hull
        profile = [
            (x_rear + 0.12, z_bot + 0.02),
            (x_front + 0.24, z_bot - 0.02),
            (x_front + 0.27, z_bot + 0.06),
            (x_front - 0.12, z_top - 0.02),
            (x_rear + 0.08, z_top - 0.02),
            (x_rear, z_bot + 0.12),
        ]
        skirts.mesh.add_extruded_profile(profile, -y_half * 0.82, y_half * 0.82, axis='y', bevel=0.02)

    # Outer protective side armor rails between front and rear wheels
    for sy in (-1.0, 1.0):
        side_prof = [
            (x_rear + 0.34, z_bot + 0.03),
            (x_front - 0.26, z_bot + 0.03),
            (x_front - 0.32, z_top - 0.06),
            (x_rear + 0.40, z_top - 0.06),
        ]
        y_in = sy * (y_half * 0.82)
        y_out = sy * (y_half * 1.02)
        skirts.mesh.add_extruded_profile(side_prof, min(y_in, y_out), max(y_in, y_out), axis='y', bevel=0.015)

    # Top deck armor plate with perimeter bolts & vents
    deck_x0 = x_rear + 0.14
    deck_x1 = (x_front - pocket_x - 0.04) if pocket_y > 0.05 else (x_front - 0.14)
    deck_w = y_half * 1.48
    top_pts = [
        (deck_x0 + 0.08, -deck_w * 0.48),
        (deck_x1 - 0.06, -deck_w * 0.44),
        (deck_x1, -deck_w * 0.34),
        (deck_x1, deck_w * 0.34),
        (deck_x1 - 0.06, deck_w * 0.44),
        (deck_x0 + 0.08, deck_w * 0.48),
        (deck_x0, deck_w * 0.36),
        (deck_x0, -deck_w * 0.36),
    ]
    top.mesh.add_extruded_profile(top_pts, z_top - 0.03, z_top + 0.035, axis='z', bevel=0.015)

    # Recessed bolt studs & ventilation louvers on top plate
    for bx in (deck_x0 + 0.12, 0.5 * (deck_x0 + deck_x1), deck_x1 - 0.10):
        for sy in (-1.0, 1.0):
            trim.mesh.add_cylinder_axis((bx, sy * deck_w * 0.36, z_top + 0.042), 0.022, 0.018, axis='z', segments=6)

    chassis.anchor = (cx - 0.25, -y_half * 0.72, z_top - 0.04)


def _add_wedgelet_forks(
    asm: RobotAssembly,
    x_root: float,
    y_positions: list[float],
    length: float = 0.42,
    width: float = 0.09,
    z_root: float = 0.15,
    z_tip: float = 0.022,
    accent: str = ORANGE,
) -> None:
    """Add ground-scraping tapered front wedgelets/forks."""
    forks = asm.part(
        'wedgelet_forks',
        'Front ground-game forks',
        'ground_game',
        'Low-clearance hinged steel wedgelets scrape the arena floor to get underneath opponent wedges and feed them into the weapon.',
        TITANIUM,
        metalness=0.88,
        roughness=0.26,
        explode=(0.28, 0.0, -0.02),
        show_label=True,
    )
    for y in y_positions:
        prof = [
            (x_root - 0.06, z_root - 0.08),
            (x_root + length, z_tip),
            (x_root + length, z_tip + 0.024),
            (x_root + 0.04, z_root + 0.03),
            (x_root - 0.06, z_root + 0.03),
        ]
        forks.mesh.add_extruded_profile(prof, y - width * 0.5, y + width * 0.5, axis='y', bevel=0.008)
        forks.mesh.add_cylinder_axis((x_root, y, z_root - 0.02), 0.028, width * 1.15, axis='y', segments=12)
    if y_positions:
        forks.anchor = (x_root + length * 0.65, y_positions[-1], z_tip + 0.03)


def _add_bearing_uprights(
    asm: RobotAssembly,
    x_axle: float,
    z_axle: float,
    y_positions: list[float],
    x_base_front: float,
    x_base_rear: float,
    z_base: float = 0.12,
    thickness: float = 0.075,
) -> None:
    """Add machined A-frame gusseted bearing uprights supporting a horizontal weapon shaft."""
    towers = asm.part(
        'bearing_towers',
        'Weapon bearing bulkheads',
        'armor',
        'Thick machined A-frame uprights support the weapon shaft against violent radial shock loads on impact.',
        STEEL_LIGHT,
        metalness=0.86,
        roughness=0.28,
        explode=(0.12, 0.0, 0.18),
    )
    caps = asm.part(
        'bearing_caps',
        'Weapon axle & pillow blocks',
        'weapon',
        'Heavy steel dead-shafts and sealed bearings keep the high-RPM weapon aligned even when bent by counter-hits.',
        HUB_STEEL,
        metalness=0.92,
        roughness=0.22,
        explode=(0.24, 0.0, 0.14),
    )
    for y in y_positions:
        prof = [
            (x_base_rear, z_base),
            (x_base_front, z_base),
            (x_axle + 0.09, z_axle - 0.03),
            (x_axle + 0.07, z_axle + 0.09),
            (x_axle - 0.07, z_axle + 0.09),
            (x_base_rear, z_base + 0.14),
        ]
        towers.mesh.add_extruded_profile(prof, y - thickness * 0.5, y + thickness * 0.5, axis='y', bevel=0.012)
        caps.mesh.add_cylinder_axis((x_axle, y, z_axle), 0.085, thickness * 1.25, axis='y', segments=18, bevel=0.01)

    if len(y_positions) >= 2:
        y_min, y_max = min(y_positions), max(y_positions)
        caps.mesh.add_cylinder_axis((x_axle, 0.5 * (y_min + y_max), z_axle), 0.052, (y_max - y_min) + thickness * 1.4, axis='y', segments=18, bevel=0.008)


def _add_belt_drive(
    asm: RobotAssembly,
    x_motor: float,
    z_motor: float,
    r_motor: float,
    x_weapon: float,
    z_weapon: float,
    r_weapon: float,
    y_plane: float,
    parent: str | None = None,
    explode: Vec3 = (0.08, 0.0, 0.14),
) -> None:
    """Add timing belt & pulleys driving a weapon shaft from an internal brushless motor."""
    belt = asm.part(
        'weapon_belt',
        'Timing belt & pulleys',
        'internal',
        'High-tensile belts and stepped pulleys step down brushless motor RPM into massive weapon torque while slipping safely on dead-stops.',
        '#20262f',
        metalness=0.15,
        roughness=0.78,
        explode=explode,
        parent=parent,
    )
    dx, dz = x_weapon - x_motor, z_weapon - z_motor
    dist = math.hypot(dx, dz)
    if dist < 1e-4:
        return
    ux, uz = dx / dist, dz / dist
    nx, nz = -uz, ux
    # Upper and lower belt runs
    belt.mesh.add_oriented_bar(
        (x_motor + nx * r_motor, y_plane, z_motor + nz * r_motor),
        (x_weapon + nx * r_weapon, y_plane, z_weapon + nz * r_weapon),
        0.045,
        0.022,
        bevel=0.004,
    )
    belt.mesh.add_oriented_bar(
        (x_motor - nx * r_motor, y_plane, z_motor - nz * r_motor),
        (x_weapon - nx * r_weapon, y_plane, z_weapon - nz * r_weapon),
        0.045,
        0.022,
        bevel=0.004,
    )
    belt.mesh.add_cylinder_axis((x_motor, y_plane, z_motor), r_motor, 0.05, axis='y', segments=16, bevel=0.006)
    belt.mesh.add_cylinder_axis((x_weapon, y_plane, z_weapon), r_weapon, 0.05, axis='y', segments=20, bevel=0.006)


# ---------------------------------------------------------------------------
# Specific robot schematic builders
# ---------------------------------------------------------------------------

def _build_vertical_disc(asm: RobotAssembly) -> None:
    _add_treaded_wheels(asm, [(-0.62, -0.78, 0.24), (-0.62, 0.78, 0.24), (0.38, -0.78, 0.24), (0.38, 0.78, 0.24)], radius=0.24, width=0.21)
    _add_armored_chassis(asm, x_rear=-0.95, x_front=0.68, y_half=0.72, z_bot=0.08, z_top=0.41, pocket_y=0.21, pocket_x=0.35)
    _add_internal_bay(asm, center_x=-0.34, z_floor=0.12)
    _add_wedgelet_forks(asm, x_root=0.78, y_positions=[-0.40, 0.40], length=0.36, width=0.095, z_root=0.14)
    _add_bearing_uprights(asm, x_axle=0.66, z_axle=0.56, y_positions=[-0.21, 0.21], x_base_front=0.76, x_base_rear=0.24, z_base=0.16)
    _add_belt_drive(asm, 0.14, 0.30, 0.075, 0.66, 0.56, 0.14, y_plane=-0.13)

    # Weapon motor
    wmot = asm.part('weapon_motor', 'Brushless weapon motor', 'internal', 'Dedicated outrunner motor drives the weapon hub via twin ribbed timing belts.', STEEL_DARK, metalness=0.78, roughness=0.32, explode=(0.0, 0.0, 0.22))
    wmot.mesh.add_cylinder_axis((0.14, 0.0, 0.30), 0.11, 0.22, axis='y', segments=18, bevel=0.015)

    # Spinning vertical spoked disc + hardened orange impact tooth
    cx, cy, cz = 0.66, 0.0, 0.56
    disc = asm.part(
        'weapon_disc',
        'AR500 vertical spinner disc',
        'weapon',
        'Spoked hardened-steel disc spins upward to catch opponent armor and convert rotational energy into a skyward launch.',
        TITANIUM,
        metalness=0.90,
        roughness=0.24,
        explode=(0.36, 0.0, 0.12),
        pivot=(cx, cy, cz),
        anim={'type': 'spin', 'axis': [0, 1, 0], 'speed': 13.5},
        anchor=(cx + 0.18, cy, cz + 0.42),
        show_label=True,
    )
    teeth_part = asm.part(
        'weapon_teeth',
        'Hardened single-tooth strike edge',
        'weapon',
        'An asymmetric hooked tooth concentrates impact into deep structural bite rather than skipping off the surface.',
        ORANGE,
        metalness=0.66,
        roughness=0.28,
        explode=(0.36, 0.0, 0.12),
        pivot=(cx, cy, cz),
        parent='weapon_disc',
    )
    # Build cammed spiral outer profile around 48 segments
    n_seg = 48
    radii: list[float] = []
    for i in range(n_seg):
        frac = (i % (n_seg // 2)) / (n_seg // 2)
        radii.append(0.36 + 0.10 * frac)
    disc.mesh.add_annulus((cx, cy, cz), r_inner=0.28, r_outer=0.43, width=0.095, axis='y', segments=n_seg, bevel=0.016, tooth_profile=radii)
    disc.mesh.add_cylinder_axis((cx, cy, cz), 0.14, 0.135, axis='y', segments=22, bevel=0.014)
    # 4 tapered CNC spokes
    for s in range(4):
        ang = 2.0 * math.pi * s / 4 + 0.35
        p0 = (cx + 0.11 * math.cos(ang), cy, cz + 0.11 * math.sin(ang))
        p1 = (cx + 0.31 * math.cos(ang), cy, cz + 0.31 * math.sin(ang))
        disc.mesh.add_oriented_bar(p0, p1, 0.072, 0.072, bevel=0.01)
    # Two dramatic hooked orange strike teeth on opposite edges (radius <= 0.50 -> clears floor)
    for s_ang in (0.0, math.pi):
        c_a, s_a = math.cos(s_ang), math.sin(s_ang)
        t_prof_local = [
            (0.32, -0.05),
            (0.49, -0.01),
            (0.51, 0.07),
            (0.44, 0.11),
            (0.33, 0.05),
        ]
        # Rotate tooth profile by s_ang around disc center
        t_prof = [(cx + u * c_a - v * s_a, cz + u * s_a + v * c_a) for u, v in t_prof_local]
        teeth_part.mesh.add_extruded_profile(t_prof, -0.056, 0.056, axis='y', bevel=0.012)


def _build_vertical_drum(asm: RobotAssembly) -> None:
    _add_treaded_wheels(asm, [(-0.56, -0.82, 0.24), (-0.56, 0.82, 0.24), (0.34, -0.82, 0.24), (0.34, 0.82, 0.24)], radius=0.24, width=0.22)
    _add_armored_chassis(asm, x_rear=-0.88, x_front=0.64, y_half=0.76, z_bot=0.08, z_top=0.39, pocket_y=0.45, pocket_x=0.38)
    _add_internal_bay(asm, center_x=-0.34, z_floor=0.12)
    _add_wedgelet_forks(asm, x_root=0.70, y_positions=[-0.58, 0.58], length=0.34, width=0.10, z_root=0.14)
    _add_bearing_uprights(asm, x_axle=0.66, z_axle=0.38, y_positions=[-0.44, 0.44], x_base_front=0.74, x_base_rear=0.24, z_base=0.12, thickness=0.085)
    _add_belt_drive(asm, 0.10, 0.24, 0.07, 0.66, 0.38, 0.13, y_plane=-0.34)
    _add_belt_drive(asm, 0.10, 0.24, 0.07, 0.66, 0.38, 0.13, y_plane=0.34)

    cx, cy, cz = 0.66, 0.0, 0.38
    drum = asm.part(
        'weapon_drum',
        'Machined billet drum rotor',
        'weapon',
        'Compact high-RPM drum concentrates mass close to the axle for fast spin-up and rapid consecutive uppercuts.',
        TITANIUM,
        metalness=0.90,
        roughness=0.24,
        explode=(0.38, 0.0, 0.08),
        pivot=(cx, cy, cz),
        anim={'type': 'spin', 'axis': [0, 1, 0], 'speed': 16.0},
        anchor=(cx + 0.12, 0.0, cz + 0.28),
        show_label=True,
    )
    cleats = asm.part(
        'drum_cleats',
        'Staggered tool-steel tooth bars',
        'weapon',
        'Bolted staggered impact cleats bite across a wide front swath without sacrificing drum structural stiffness.',
        ORANGE,
        metalness=0.68,
        roughness=0.28,
        explode=(0.38, 0.0, 0.08),
        pivot=(cx, cy, cz),
        parent='weapon_drum',
    )
    drum.mesh.add_cylinder_axis((cx, cy, cz), 0.24, 0.72, axis='y', segments=28, bevel=0.025)
    drum.mesh.add_cylinder_axis((cx, cy, cz), 0.14, 0.80, axis='y', segments=20, bevel=0.014)
    # 4 staggered machined tooth cleats around circumference
    for k, (ang, y0, y1) in enumerate([(0.0, -0.32, -0.02), (math.pi * 0.5, 0.02, 0.32), (math.pi, -0.32, -0.02), (math.pi * 1.5, 0.02, 0.32)]):
        ca, sa = math.cos(ang), math.sin(ang)
        local_prof = [(0.19, -0.05), (0.32, -0.03), (0.33, 0.05), (0.20, 0.06)]
        prof = [(cx + u * ca - v * sa, cz + u * sa + v * ca) for u, v in local_prof]
        cleats.mesh.add_extruded_profile(prof, y0, y1, axis='y', bevel=0.012)


def _build_vertical_eggbeater(asm: RobotAssembly) -> None:
    _add_treaded_wheels(asm, [(-0.56, -0.82, 0.24), (-0.56, 0.82, 0.24), (0.32, -0.82, 0.24), (0.32, 0.82, 0.24)], radius=0.24, width=0.21)
    _add_armored_chassis(asm, x_rear=-0.88, x_front=0.62, y_half=0.76, z_bot=0.08, z_top=0.39, pocket_y=0.44, pocket_x=0.38)
    _add_internal_bay(asm, center_x=-0.34, z_floor=0.12)
    _add_wedgelet_forks(asm, x_root=0.70, y_positions=[-0.58, -0.22, 0.22, 0.58], length=0.35, width=0.075, z_root=0.13)
    _add_bearing_uprights(asm, x_axle=0.66, z_axle=0.43, y_positions=[-0.44, 0.44], x_base_front=0.74, x_base_rear=0.24, z_base=0.12, thickness=0.08)
    _add_belt_drive(asm, 0.12, 0.25, 0.07, 0.66, 0.43, 0.13, y_plane=-0.34)

    cx, cy, cz = 0.66, 0.0, 0.43
    frame = asm.part(
        'eggbeater_frame',
        'Open-frame eggbeater rotor',
        'weapon',
        'Twin machined endplates connected by heavy crossbars maximize air-gap bite so teeth catch deep under flat edges.',
        TITANIUM,
        metalness=0.90,
        roughness=0.24,
        explode=(0.38, 0.0, 0.10),
        pivot=(cx, cy, cz),
        anim={'type': 'spin', 'axis': [0, 1, 0], 'speed': 15.0},
        anchor=(cx + 0.10, 0.0, cz + 0.34),
        show_label=True,
    )
    bars = asm.part(
        'eggbeater_teeth',
        'Impact strike bars',
        'weapon',
        'Offset hardened steel strike bars sweep a rectangular impact envelope across the entire front pocket.',
        ORANGE,
        metalness=0.68,
        roughness=0.28,
        explode=(0.38, 0.0, 0.10),
        pivot=(cx, cy, cz),
        parent='eggbeater_frame',
    )
    # Twin diamond/oval beater end-plates
    plate_prof = [(-0.34, -0.09), (0.0, -0.15), (0.34, -0.09), (0.34, 0.09), (0.0, 0.15), (-0.34, 0.09)]
    for sy in (-0.30, 0.30):
        frame.mesh.add_extruded_profile([(cx + u, cz + v) for u, v in plate_prof], sy - 0.035, sy + 0.035, axis='y', bevel=0.01)
    frame.mesh.add_cylinder_axis((cx, cy, cz), 0.11, 0.74, axis='y', segments=20, bevel=0.01)
    # Cross beater bars & protruding orange teeth
    for sx in (-0.28, 0.28):
        bars.mesh.add_box((cx + sx, 0.0, cz), (0.11, 0.64, 0.13), bevel=0.015)
        for ty in (-0.18, 0.0, 0.18):
            bars.mesh.add_box((cx + sx * 1.18, ty, cz + (0.05 if sx > 0 else -0.05)), (0.09, 0.09, 0.07), bevel=0.01)


def _build_vertical_bar_tall(asm: RobotAssembly) -> None:
    # Oversized spoked wheels flanking a compact elevated chassis pod + huge vertical bar!
    _add_treaded_wheels(asm, [(0.0, -0.78, 0.62), (0.0, 0.78, 0.62)], radius=0.62, width=0.14, treads=24, spoked=True)
    pod = asm.part(
        'chassis_pod',
        'Elevated central hub chassis',
        'armor',
        'A narrow high-clearance chassis suspended between oversized wheels keeps electronics safely above standard horizontal spinners.',
        STEEL_MID,
        metalness=0.80,
        roughness=0.35,
        explode=(0.0, 0.0, 0.25),
        show_label=True,
    )
    pod.mesh.add_box((-0.18, 0.0, 0.62), (0.98, 0.56, 0.32), bevel=0.025)
    # Twin rear stabilizing tail skids
    skids = asm.part(
        'stabilizer_skids',
        'Rear UHMW stabilizing skids',
        'ground_game',
        'Flexing rear tails prevent the tall 2WD body from flipping backwards under sudden acceleration or weapon recoil.',
        STEEL_DARK,
        metalness=0.45,
        roughness=0.55,
        explode=(-0.22, 0.0, -0.04),
    )
    for sy in (-0.30, 0.30):
        skids.mesh.add_oriented_bar((-0.45, sy, 0.50), (-0.98, sy * 1.2, 0.05), 0.08, 0.06, bevel=0.01)
        skids.mesh.add_cylinder_axis((-0.98, sy * 1.2, 0.05), 0.05, 0.09, axis='y', segments=14)
    # Weapon uprights
    _add_bearing_uprights(asm, x_axle=0.48, z_axle=0.62, y_positions=[-0.22, 0.22], x_base_front=0.44, x_base_rear=-0.10, z_base=0.48, thickness=0.07)
    _add_internal_bay(asm, center_x=-0.20, z_floor=0.48, scale=0.72)

    cx, cy, cz = 0.48, 0.0, 0.62
    bar = asm.part(
        'tall_bar',
        'High-reach vertical bar',
        'weapon',
        'A long vertical spinning blade clears low wedges entirely and reaches downward to shred exposed top armor.',
        TITANIUM,
        metalness=0.90,
        roughness=0.22,
        explode=(0.38, 0.0, 0.05),
        pivot=(cx, cy, cz),
        anim={'type': 'spin', 'axis': [0, 1, 0], 'speed': 13.0},
        anchor=(cx + 0.06, 0.0, cz + 0.52),
        show_label=True,
    )
    tips = asm.part(
        'tall_bar_tips',
        'Hardened bar impact tips',
        'weapon',
        'Weighted impact tips concentrate inertia at maximum radius for massive overhead downward strikes.',
        ORANGE,
        metalness=0.65,
        roughness=0.28,
        explode=(0.38, 0.0, 0.05),
        pivot=(cx, cy, cz),
        parent='tall_bar',
    )
    bar_prof = [(-0.08, -0.52), (0.08, -0.52), (0.12, -0.10), (0.12, 0.10), (0.08, 0.52), (-0.08, 0.52), (-0.12, 0.10), (-0.12, -0.10)]
    bar.mesh.add_extruded_profile([(cx + u, cz + v) for u, v in bar_prof], -0.045, 0.045, axis='y', bevel=0.012)
    bar.mesh.add_cylinder_axis((cx, cy, cz), 0.14, 0.12, axis='y', segments=20, bevel=0.01)
    for sz in (-0.50, 0.50):
        tips.mesh.add_box((cx + (0.03 if sz > 0 else -0.03), 0.0, cz + sz), (0.15, 0.105, 0.15), bevel=0.014)


def _build_horizontal_bar(asm: RobotAssembly) -> None:
    _add_treaded_wheels(asm, [(-0.62, -0.76, 0.22), (-0.62, 0.76, 0.22), (0.28, -0.76, 0.22), (0.28, 0.76, 0.22)], radius=0.22, width=0.20)
    _add_armored_chassis(asm, x_rear=-0.94, x_front=0.66, y_half=0.72, z_bot=0.07, z_top=0.34, pocket_y=0.0, top_plate_explode_z=0.35)
    _add_internal_bay(asm, center_x=-0.36, z_floor=0.10, scale=0.88)

    cx, cy, cz = 0.26, 0.0, 0.44
    turret = asm.part(
        'spindle_turret',
        'Vertical weapon spindle & hub',
        'armor',
        'A stepped billet spindle housing braces the horizontal blade against upward and sideways bending forces.',
        STEEL_LIGHT,
        metalness=0.88,
        roughness=0.26,
        explode=(0.0, 0.0, 0.22),
    )
    turret.mesh.add_cylinder_axis((cx, cy, 0.32), 0.22, 0.14, axis='z', segments=24, bevel=0.018)
    turret.mesh.add_cylinder_axis((cx, cy, 0.54), 0.13, 0.10, axis='z', segments=20, bevel=0.012)

    bar = asm.part(
        'horizontal_bar',
        'Tapered horizontal weapon bar',
        'weapon',
        'A long balanced bar rotates in the horizontal plane to deliver wide-arc impacts that tear away wedges and wheels.',
        TITANIUM,
        metalness=0.90,
        roughness=0.22,
        explode=(0.0, 0.0, 0.50),
        pivot=(cx, cy, cz),
        anim={'type': 'spin', 'axis': [0, 0, 1], 'speed': 13.0},
        anchor=(cx + 0.78, 0.0, cz + 0.04),
        show_label=True,
    )
    tips = asm.part(
        'bar_tips',
        'Hardened impact bar tips',
        'weapon',
        'Stepped outer impact lugs maximize tip inertia and maintain crisp biting edges after repeated high-energy collisions.',
        ORANGE,
        metalness=0.66,
        roughness=0.28,
        explode=(0.0, 0.0, 0.50),
        pivot=(cx, cy, cz),
        parent='horizontal_bar',
    )
    # Tapered 2D top-down bar profile
    prof = [
        (-0.96, -0.075), (-0.22, -0.14), (0.22, -0.14), (0.96, -0.075),
        (0.96, 0.075), (0.22, 0.14), (-0.22, 0.14), (-0.96, 0.075),
    ]
    bar.mesh.add_extruded_profile([(cx + u, cy + v) for u, v in prof], cz - 0.045, cz + 0.045, axis='z', bevel=0.015)
    bar.mesh.add_cylinder_axis((cx, cy, cz), 0.18, 0.13, axis='z', segments=22, bevel=0.015)
    for sx, sy_off in ((-0.90, -0.035), (0.90, 0.035)):
        tips.mesh.add_box((cx + sx, cy + sy_off, cz), (0.20, 0.15, 0.115), bevel=0.014)


def _build_horizontal_undercutter(asm: RobotAssembly) -> None:
    # Low rear body with recessed undercutter disc spinning right above floor
    _add_treaded_wheels(asm, [(-0.68, -0.76, 0.22), (-0.68, 0.76, 0.22), (0.10, -0.76, 0.22), (0.10, 0.76, 0.22)], radius=0.22, width=0.20)
    _add_armored_chassis(asm, x_rear=-0.98, x_front=0.38, y_half=0.72, z_bot=0.09, z_top=0.36, pocket_y=0.0, top_plate_explode_z=0.52)
    _add_internal_bay(asm, center_x=-0.42, z_floor=0.12, scale=0.85)

    # Cantilevered upper spine arm reaching forward over the low disc
    arm = asm.part(
        'overhang_arm',
        'Cantilevered spindle arm',
        'armor',
        'A rigid top mounting arm holds the disc axle from above so the blade can spin close to the arena floor.',
        STEEL_LIGHT,
        metalness=0.86,
        roughness=0.28,
        explode=(0.0, 0.0, 0.34),
    )
    arm_prof = [(0.12, 0.26), (0.56, 0.20), (0.56, 0.34), (0.12, 0.40)]
    arm.mesh.add_extruded_profile(arm_prof, -0.14, 0.14, axis='y', bevel=0.015)
    arm.mesh.add_cylinder_axis((0.48, 0.0, 0.24), 0.14, 0.18, axis='z', segments=20, bevel=0.012)

    cx, cy, cz = 0.48, 0.0, 0.12
    disc = asm.part(
        'undercutter_disc',
        'Low-clearance undercutter disc',
        'weapon',
        'Spinning just millimeters above the floor, an undercutter sneaks beneath sloped wedges to strike ground-game forks and wheels.',
        TITANIUM,
        metalness=0.90,
        roughness=0.22,
        explode=(0.30, 0.0, -0.03),
        pivot=(cx, cy, cz),
        anim={'type': 'spin', 'axis': [0, 0, 1], 'speed': 14.0},
        anchor=(cx + 0.50, 0.0, cz + 0.04),
        show_label=True,
    )
    teeth = asm.part(
        'undercutter_teeth',
        'Perimeter cutting teeth',
        'weapon',
        'Triple swept perimeter teeth bite upward under opposing chassis skirts and shear mounting bolts.',
        ORANGE,
        metalness=0.68,
        roughness=0.28,
        explode=(0.30, 0.0, -0.03),
        pivot=(cx, cy, cz),
        parent='undercutter_disc',
    )
    n_seg = 48
    radii = [0.49 + 0.09 * ((i % 16) / 16) for i in range(n_seg)]
    disc.mesh.add_annulus((cx, cy, cz), r_inner=0.34, r_outer=0.55, width=0.075, axis='z', segments=n_seg, bevel=0.014, tooth_profile=radii)
    disc.mesh.add_cylinder_axis((cx, cy, cz), 0.15, 0.10, axis='z', segments=20, bevel=0.01)
    for k in range(3):
        ang = 2.0 * math.pi * k / 3
        disc.mesh.add_oriented_bar((cx + 0.12 * math.cos(ang), cy + 0.12 * math.sin(ang), cz), (cx + 0.40 * math.cos(ang), cy + 0.40 * math.sin(ang), cz), 0.08, 0.06, bevel=0.008)
        teeth.mesh.add_box((cx + 0.59 * math.cos(ang), cy + 0.59 * math.sin(ang), cz), (0.14, 0.12, 0.095), bevel=0.012)


def _build_horizontal_drum(asm: RobotAssembly) -> None:
    _add_treaded_wheels(asm, [(-0.62, -0.76, 0.22), (-0.62, 0.76, 0.22), (0.20, -0.76, 0.22), (0.20, 0.76, 0.22)], radius=0.22, width=0.20)
    _add_armored_chassis(asm, x_rear=-0.94, x_front=0.45, y_half=0.74, z_bot=0.08, z_top=0.38, pocket_y=0.0, top_plate_explode_z=0.48)
    _add_internal_bay(asm, center_x=-0.38, z_floor=0.12, scale=0.88)

    cx, cy, cz = 0.52, 0.0, 0.26
    mount = asm.part('drum_mount', 'Cantilever weapon yoke', 'armor', 'Twin upper and lower bulkhead plates brace the horizontal drum spindle.', STEEL_LIGHT, metalness=0.86, roughness=0.28, explode=(0.08, 0.0, 0.20))
    for sz in (0.12, 0.40):
        mount.mesh.add_box((0.36, 0.0, sz), (0.48, 0.34, 0.065), bevel=0.012)
    drum = asm.part(
        'horiz_drum',
        'Horizontal billet drum',
        'weapon',
        'Compact thick horizontal drum packs rotational inertia into a short radius that resists warping on impact.',
        TITANIUM,
        metalness=0.90,
        roughness=0.24,
        explode=(0.32, 0.0, 0.08),
        pivot=(cx, cy, cz),
        anim={'type': 'spin', 'axis': [0, 0, 1], 'speed': 15.0},
        anchor=(cx + 0.38, 0.0, cz + 0.10),
        show_label=True,
    )
    teeth = asm.part(
        'horiz_drum_teeth',
        'Hardened drum teeth',
        'weapon',
        'Dual opposing tool-steel cleats deliver concentrated horizontal shock without overextending the shaft.',
        ORANGE,
        metalness=0.66,
        roughness=0.28,
        explode=(0.32, 0.0, 0.08),
        pivot=(cx, cy, cz),
        parent='horiz_drum',
    )
    drum.mesh.add_cylinder_axis((cx, cy, cz), 0.42, 0.16, axis='z', segments=28, bevel=0.02)
    for k in range(2):
        ang = math.pi * k
        teeth.mesh.add_box((cx + 0.42 * math.cos(ang), cy + 0.42 * math.sin(ang), cz), (0.14, 0.13, 0.18), bevel=0.014)


def _build_flipper(asm: RobotAssembly) -> None:
    _add_treaded_wheels(asm, [(-0.64, -0.82, 0.24), (-0.64, 0.82, 0.24), (0.24, -0.82, 0.24), (0.24, 0.82, 0.24)], radius=0.24, width=0.21)
    _add_armored_chassis(asm, x_rear=-0.96, x_front=0.72, y_half=0.76, z_bot=0.06, z_top=0.38, pocket_y=0.40, pocket_x=0.45, top_plate_explode_z=0.58)
    _add_internal_bay(asm, center_x=-0.46, z_floor=0.11, scale=0.88)

    # Full-width front wedge apron
    apron = asm.part(
        'front_apron',
        'Ground-scraping wedge apron',
        'ground_game',
        'Low-angle front armor slides flush against the BattleBox floor to guide opponents onto the flipper tongue.',
        STEEL_LIGHT,
        metalness=0.85,
        roughness=0.28,
        explode=(0.24, 0.0, -0.02),
        show_label=True,
    )
    for sy in (-1.0, 1.0):
        y0, y1 = (0.36, 0.72) if sy > 0 else (-0.72, -0.36)
        prof = [(0.62, 0.04), (1.10, 0.02), (1.10, 0.05), (0.62, 0.22)]
        apron.mesh.add_extruded_profile(prof, y0, y1, axis='y', bevel=0.01)
    apron.anchor = (0.95, 0.54, 0.06)

    # Hinged flipper spatula arm + pneumatic cylinders/spring linkage!
    piv = (-0.28, 0.0, 0.34)
    arm = asm.part(
        'flipper_arm',
        'Hinged flipper spatula',
        'weapon',
        'Pivoting steel launcher arm snaps rapidly upward, transferring pneumatic or spring energy beneath the opponent’s center of gravity.',
        TITANIUM,
        metalness=0.88,
        roughness=0.26,
        explode=(0.16, 0.0, 0.44),
        pivot=piv,
        anim={'type': 'oscillate_rot', 'axis': [0, -1, 0], 'min_deg': 0.0, 'max_deg': 48.0, 'freq': 0.85, 'curve': 'snap'},
        anchor=(0.74, 0.0, 0.24),
        show_label=True,
    )
    lip = asm.part(
        'flipper_lip',
        'Hardened spatula leading edge',
        'weapon',
        'Thin hardened leading lip slips cleanly under opposing wedges without snagging on floor seams.',
        ORANGE,
        metalness=0.65,
        roughness=0.28,
        explode=(0.16, 0.0, 0.44),
        pivot=piv,
        parent='flipper_arm',
    )
    # Tapered arm ribs + flat spatula paddle
    arm_prof = [(-0.34, 0.28), (0.34, 0.16), (0.86, 0.045), (0.86, 0.095), (0.34, 0.26), (-0.26, 0.39)]
    for sy in (-0.26, 0.26):
        arm.mesh.add_extruded_profile(arm_prof, sy - 0.04, sy + 0.04, axis='y', bevel=0.008)
    # Main tapered flipper paddle plate
    paddle_prof = [(0.26, 0.19), (1.08, 0.025), (1.10, 0.06), (0.28, 0.27)]
    arm.mesh.add_extruded_profile(paddle_prof, -0.34, 0.34, axis='y', bevel=0.01)
    lip.mesh.add_extruded_profile([(0.88, 0.025), (1.12, 0.022), (1.12, 0.052), (0.88, 0.085)], -0.35, 0.35, axis='y', bevel=0.008)
    arm.mesh.add_cylinder_axis(piv, 0.065, 0.68, axis='y', segments=16, bevel=0.008)

    # Dynamic telescopic actuator rods + central heavy coil spring!
    asm.add_link('flipper_spring', None, (-0.02, 0.0, 0.14), 'flipper_arm', (0.48, 0.0, 0.20), radius=0.085, color=HUB_STEEL, kind='spring', coils=6.5, explode=(0.08, 0.0, 0.18))
    for sy in (-0.18, 0.18):
        asm.add_link(f'flipper_ram_{sy}', None, (-0.12, sy, 0.16), 'flipper_arm', (0.42, sy, 0.22), radius=0.036, color=ORANGE, kind='rod', explode=(0.08, 0.0, 0.18))


def _build_hammer_saw(asm: RobotAssembly) -> None:
    _add_treaded_wheels(asm, [(-0.56, -0.80, 0.24), (-0.56, 0.80, 0.24), (0.32, -0.80, 0.24), (0.32, 0.80, 0.24)], radius=0.24, width=0.21)
    _add_armored_chassis(asm, x_rear=-0.92, x_front=0.62, y_half=0.74, z_bot=0.08, z_top=0.40, pocket_y=0.0, top_plate_explode_z=0.52)
    _add_internal_bay(asm, center_x=-0.32, z_floor=0.12, scale=0.88)

    # Signature 3-prong dustpan forks + sloped side rails
    _add_wedgelet_forks(asm, x_root=0.62, y_positions=[-0.58, 0.0, 0.58], length=0.58, width=0.11, z_root=0.16, z_tip=0.02)
    # Rear turret uprights
    _add_bearing_uprights(asm, x_axle=-0.38, z_axle=0.54, y_positions=[-0.19, 0.19], x_base_front=-0.05, x_base_rear=-0.68, z_base=0.32, thickness=0.07)

    piv = (-0.38, 0.0, 0.54)
    boom = asm.part(
        'saw_boom',
        'Articulated overhead boom arm',
        'weapon',
        'Parallel truss-cutout arms swing downward once an opponent is corralled on the dustpan forks.',
        STEEL_LIGHT,
        metalness=0.86,
        roughness=0.28,
        explode=(0.0, 0.0, 0.44),
        pivot=piv,
        anim={'type': 'oscillate_rot', 'axis': [0, 1, 0], 'min_deg': -4.0, 'max_deg': 34.0, 'freq': 0.72, 'curve': 'smooth'},
        anchor=(0.15, 0.0, 0.88),
        show_label=True,
    )
    # Boom starts angled upward (~40 deg up) and swings forward/down toward the dustpan!
    arm_prof = [(-0.44, 0.48), (0.48, 0.98), (0.54, 0.88), (-0.34, 0.40)]
    for sy in (-0.12, 0.12):
        boom.mesh.add_extruded_profile(arm_prof, sy - 0.032, sy + 0.032, axis='y', bevel=0.008)
    boom.mesh.add_cylinder_axis((0.49, 0.0, 0.93), 0.08, 0.30, axis='y', segments=16, bevel=0.008)

    # Spinning saw blade mounted as child of boom arm!
    saw_piv = (0.49, 0.0, 0.93)
    saw = asm.part(
        'saw_blade',
        'Carbide circular hammer saw',
        'weapon',
        'High-RPM toothed disc cuts downward into vulnerable top armor, batteries, and drive belts.',
        TITANIUM,
        metalness=0.92,
        roughness=0.22,
        explode=(0.18, 0.0, 0.52),
        pivot=saw_piv,
        parent='saw_boom',
        anim={'type': 'spin', 'axis': [0, 1, 0], 'speed': 15.0},
        anchor=(0.49, 0.0, 1.24),
        show_label=True,
    )
    saw_teeth = asm.part(
        'saw_teeth',
        'Hardened carbide saw teeth',
        'weapon',
        'Multi-tooth outer ring maintains rapid cutting bite during overhead strikes.',
        ORANGE,
        metalness=0.65,
        roughness=0.28,
        explode=(0.18, 0.0, 0.52),
        pivot=saw_piv,
        parent='saw_blade',
    )
    n_seg = 48
    radii = [0.30 + (0.06 if i % 4 == 0 else 0.0) for i in range(n_seg)]
    saw.mesh.add_annulus(saw_piv, r_inner=0.18, r_outer=0.33, width=0.055, axis='y', segments=n_seg, bevel=0.01, tooth_profile=radii)
    saw.mesh.add_cylinder_axis(saw_piv, 0.10, 0.09, axis='y', segments=18, bevel=0.008)
    for k in range(4):
        ang = 2.0 * math.pi * k / 4
        saw.mesh.add_oriented_bar((saw_piv[0] + 0.08 * math.cos(ang), 0.0, saw_piv[2] + 0.08 * math.sin(ang)), (saw_piv[0] + 0.22 * math.cos(ang), 0.0, saw_piv[2] + 0.22 * math.sin(ang)), 0.05, 0.05)
    for k in range(8):
        ang = 2.0 * math.pi * k / 8
        saw_teeth.mesh.add_box((saw_piv[0] + 0.34 * math.cos(ang), 0.0, saw_piv[2] + 0.34 * math.sin(ang)), (0.075, 0.065, 0.065), bevel=0.008)

    # Boom actuator clevis mount on top deck + dynamic hydraulic link
    clevis = asm.part('saw_clevis', 'Actuator deck bracket', 'armor', 'Reinforced deck clevis anchors the boom hydraulic cylinder.', STEEL_LIGHT, metalness=0.86, roughness=0.28, explode=(0.0, 0.0, 0.52))
    clevis.mesh.add_box((-0.02, 0.0, 0.45), (0.14, 0.16, 0.08), bevel=0.01)
    asm.add_link('saw_actuator', None, (-0.02, 0.0, 0.46), 'saw_boom', (0.08, 0.0, 0.72), radius=0.042, color=ORANGE, kind='rod', explode=(0.0, 0.0, 0.52))


def _build_crusher(asm: RobotAssembly) -> None:
    _add_treaded_wheels(asm, [(-0.58, -0.80, 0.24), (-0.58, 0.80, 0.24), (0.30, -0.80, 0.24), (0.30, 0.80, 0.24)], radius=0.24, width=0.21)
    _add_armored_chassis(asm, x_rear=-0.92, x_front=0.60, y_half=0.74, z_bot=0.08, z_top=0.40, pocket_y=0.0, top_plate_explode_z=0.44)
    _add_internal_bay(asm, center_x=-0.34, z_floor=0.12, scale=0.88)
    _add_wedgelet_forks(asm, x_root=0.60, y_positions=[-0.38, 0.38], length=0.52, width=0.12, z_root=0.15, z_tip=0.02)
    _add_bearing_uprights(asm, x_axle=-0.16, z_axle=0.50, y_positions=[-0.16, 0.16], x_base_front=0.15, x_base_rear=-0.46, z_base=0.34, thickness=0.075)

    piv = (-0.16, 0.0, 0.50)
    jaw = asm.part(
        'crusher_jaw',
        'Hydraulic piercing jaw',
        'weapon',
        'A sculpted overhead beak powered by a high-pressure hydraulic ram pins opponents onto the lower forks and pierces top armor.',
        TITANIUM,
        metalness=0.90,
        roughness=0.24,
        explode=(0.14, 0.0, 0.42),
        pivot=piv,
        anim={'type': 'oscillate_rot', 'axis': [0, 1, 0], 'min_deg': -14.0, 'max_deg': 11.0, 'freq': 0.55, 'curve': 'smooth'},
        anchor=(0.45, 0.0, 0.78),
        show_label=True,
    )
    tooth = asm.part(
        'crusher_tooth',
        'Hardened piercing beak tip',
        'weapon',
        'A replaceable tool-steel spike focuses multi-ton hydraulic clamping force onto a single point.',
        ORANGE,
        metalness=0.68,
        roughness=0.26,
        explode=(0.14, 0.0, 0.42),
        pivot=piv,
        parent='crusher_jaw',
    )
    jaw_prof = [
        (-0.56, 0.38), (-0.18, 0.44), (0.35, 0.86), (0.86, 0.82), (0.98, 0.55),
        (0.84, 0.52), (0.72, 0.68), (0.32, 0.70), (-0.12, 0.58), (-0.54, 0.50),
    ]
    jaw.mesh.add_extruded_profile(jaw_prof, -0.095, 0.095, axis='y', bevel=0.015)
    tooth.mesh.add_extruded_profile([(0.82, 0.54), (0.97, 0.55), (0.91, 0.30), (0.83, 0.45)], -0.055, 0.055, axis='y', bevel=0.01)
    asm.add_link('crusher_ram', None, (-0.58, 0.0, 0.24), 'crusher_jaw', (-0.52, 0.0, 0.45), radius=0.075, color=ORANGE, kind='rod', explode=(-0.10, 0.0, 0.16))


def _build_lifter(asm: RobotAssembly) -> None:
    _add_treaded_wheels(asm, [(-0.58, -0.82, 0.25), (-0.58, 0.82, 0.25), (0.32, -0.82, 0.25), (0.32, 0.82, 0.25)], radius=0.25, width=0.23)
    _add_armored_chassis(asm, x_rear=-0.92, x_front=0.64, y_half=0.76, z_bot=0.08, z_top=0.39, pocket_y=0.0, top_plate_explode_z=0.45)
    _add_internal_bay(asm, center_x=-0.34, z_floor=0.12, scale=0.88)

    piv_lift = (-0.08, 0.0, 0.26)
    lifter = asm.part(
        'lifter_forks',
        'Articulated lifting forks',
        'weapon',
        'Dual front lifting forks slide under opponents and elevate them off their tires to dictate arena positioning.',
        ORANGE,
        metalness=0.68,
        roughness=0.28,
        explode=(0.30, 0.0, 0.05),
        pivot=piv_lift,
        anim={'type': 'oscillate_rot', 'axis': [0, -1, 0], 'min_deg': 0.0, 'max_deg': 28.0, 'freq': 0.65, 'curve': 'smooth'},
        anchor=(0.86, 0.32, 0.14),
        show_label=True,
    )
    for sy in (-0.34, 0.34):
        f_prof = [(-0.10, 0.20), (0.64, 0.14), (1.16, 0.025), (1.16, 0.06), (0.64, 0.22), (-0.06, 0.30)]
        lifter.mesh.add_extruded_profile(f_prof, sy - 0.055, sy + 0.055, axis='y', bevel=0.01)
    lifter.mesh.add_cylinder_axis((0.64, 0.0, 0.18), 0.04, 0.72, axis='y', segments=14)

    piv_clamp = (-0.28, 0.0, 0.48)
    clamp = asm.part(
        'clamp_arm',
        'Upper grappling clamp jaw',
        'weapon',
        'An articulated upper arm clamps down over the lifting forks to lock an opponent in place during slams.',
        TITANIUM,
        metalness=0.86,
        roughness=0.28,
        explode=(0.12, 0.0, 0.42),
        pivot=piv_clamp,
        anim={'type': 'oscillate_rot', 'axis': [0, 1, 0], 'min_deg': -10.0, 'max_deg': 18.0, 'freq': 0.65, 'curve': 'smooth'},
        anchor=(0.48, 0.0, 0.68),
        show_label=True,
    )
    clamp_prof = [(-0.32, 0.44), (0.48, 0.74), (0.86, 0.56), (0.80, 0.48), (0.46, 0.64), (-0.24, 0.52)]
    clamp.mesh.add_extruded_profile(clamp_prof, -0.10, 0.10, axis='y', bevel=0.012)
    asm.add_link('clamp_ram', None, (-0.02, 0.0, 0.36), 'clamp_arm', (0.18, 0.0, 0.58), radius=0.04, color=BLUE, kind='rod', explode=(0.05, 0.0, 0.20))


def _build_hammer(asm: RobotAssembly) -> None:
    # Wheels recessed inside full-perimeter pyramidal armor skirt
    _add_treaded_wheels(asm, [(-0.36, -0.46, 0.17), (-0.36, 0.46, 0.17), (0.30, -0.46, 0.17), (0.30, 0.46, 0.17)], radius=0.17, width=0.14)
    asm.parts['tires'].show_label = False
    _add_armored_chassis(asm, x_rear=-0.56, x_front=0.48, y_half=0.52, z_bot=0.08, z_top=0.44, pocket_y=0.0, top_plate_explode_z=0.52)
    _add_internal_bay(asm, center_x=-0.08, z_floor=0.12, scale=0.72)

    skirt = asm.part(
        'pyramid_skirt',
        'Full-perimeter sloped wedge armor',
        'armor',
        'Steeply angled perimeter armor shields all four wheels underneath and deflects horizontal spinner energy upward.',
        STEEL_DARK,
        metalness=0.76,
        roughness=0.38,
        explode=(0.0, 0.0, 0.06),
        anchor=(0.68, -0.55, 0.18),
        show_label=True,
    )
    # Four sloped pyramidal armor plates meeting cleanly around perimeter (covering wheels up to y=+-0.86)
    bot_x0, bot_x1, bot_y = -0.96, 0.98, 0.88
    top_x0, top_x1, top_y = -0.56, 0.48, 0.54
    z_lo, z_hi = 0.028, 0.42
    thick = 0.045
    # Helper to build a thick sloped trapezoidal armor plate from outer bottom edge to inner top edge
    def add_sloped_plate(b0: Vec2, b1: Vec2, t0: Vec2, t1: Vec2) -> None:
        # Outer face at z_lo..z_hi, inner face offset inward by thick
        p_b0 = (b0[0], b0[1], z_lo)
        p_b1 = (b1[0], b1[1], z_lo)
        p_t1 = (t1[0], t1[1], z_hi)
        p_t0 = (t0[0], t0[1], z_hi)
        # Compute inward horizontal offset toward center (0,0)
        def inset_pt(p: Vec3) -> Vec3:
            ix = p[0] * 0.90
            iy = p[1] * 0.90
            return (ix, iy, max(z_lo + 0.02, p[2] - thick))
        q_b0, q_b1, q_t1, q_t0 = inset_pt(p_b0), inset_pt(p_b1), inset_pt(p_t1), inset_pt(p_t0)
        skirt.mesh.add_quad_flat(p_b0, p_b1, p_t1, p_t0)
        skirt.mesh.add_quad_flat(q_b1, q_b0, q_t0, q_t1)
        skirt.mesh.add_quad_flat(p_b0, q_b0, q_b1, p_b1)
        skirt.mesh.add_quad_flat(p_t1, q_t1, q_t0, p_t0)
        skirt.mesh.add_quad_flat(p_b1, q_b1, q_t1, p_t1)
        skirt.mesh.add_quad_flat(p_t0, q_t0, q_b0, p_b0)

    add_sloped_plate((bot_x1, -bot_y), (bot_x1, bot_y), (top_x1, -top_y), (top_x1, top_y))  # front
    add_sloped_plate((bot_x0, bot_y), (bot_x0, -bot_y), (top_x0, top_y), (top_x0, -top_y))  # rear
    add_sloped_plate((bot_x1, bot_y), (bot_x0, bot_y), (top_x1, top_y), (top_x0, top_y))    # left
    add_sloped_plate((bot_x0, -bot_y), (bot_x1, -bot_y), (top_x0, -top_y), (top_x1, -top_y)) # right

    # Dorsal turret yoke
    _add_bearing_uprights(asm, x_axle=-0.18, z_axle=0.52, y_positions=[-0.16, 0.16], x_base_front=0.08, x_base_rear=-0.42, z_base=0.38, thickness=0.065)

    piv = (-0.18, 0.0, 0.52)
    hammer = asm.part(
        'hammer_arm',
        'Overhead kinetic hammer',
        'weapon',
        'High-speed pneumatic or electric drive whips a dense sledgehammer head in a 160-degree overhead arc to crack top decks.',
        TITANIUM,
        metalness=0.88,
        roughness=0.24,
        explode=(0.0, 0.0, 0.56),
        pivot=piv,
        anim={'type': 'oscillate_rot', 'axis': [0, 1, 0], 'min_deg': -45.0, 'max_deg': 82.0, 'freq': 0.82, 'curve': 'snap'},
        anchor=(-0.22, 0.0, 1.24),
        show_label=True,
    )
    head = asm.part(
        'hammer_head',
        'Hardened beveled hammer head',
        'weapon',
        'Concentrated tool-steel head with sharp strike faces delivers shock straight into opponent internals.',
        ORANGE,
        metalness=0.68,
        roughness=0.28,
        explode=(0.0, 0.0, 0.56),
        pivot=piv,
        parent='hammer_arm',
    )
    hammer.mesh.add_cylinder_axis(piv, 0.09, 0.28, axis='y', segments=18, bevel=0.01)
    hammer.mesh.add_oriented_bar(piv, (-0.18, 0.0, 1.28), 0.08, 0.11, bevel=0.01)
    h_prof = [(-0.34, 1.18), (0.20, 1.16), (0.30, 1.26), (0.20, 1.38), (-0.30, 1.36), (-0.38, 1.27)]
    head.mesh.add_extruded_profile(h_prof, -0.11, 0.11, axis='y', bevel=0.022)


def _build_full_body_spinner(asm: RobotAssembly) -> None:
    # Concealed wheels tucked under spinning conical steel shell
    _add_treaded_wheels(asm, [(-0.36, -0.44, 0.15), (-0.36, 0.44, 0.15), (0.36, -0.44, 0.15), (0.36, 0.44, 0.15)], radius=0.15, width=0.14)
    asm.parts['tires'].show_label = False
    core = asm.part(
        'inner_core',
        'Stationary drive core & mast',
        'internal',
        'Drive wheels and electronics remain stationary inside while the outer shell spins at extreme speed; the top pole self-rights when inverted.',
        STEEL_DARK,
        metalness=0.78,
        roughness=0.35,
        explode=(0.0, 0.0, -0.04),
    )
    core.mesh.add_cylinder_axis((0.0, 0.0, 0.14), 0.56, 0.14, axis='z', segments=28, bevel=0.015)
    _add_internal_bay(asm, center_x=0.0, z_floor=0.12, scale=0.72)

    mast = asm.part(
        'self_righting_mast',
        'Stationary self-righting pole',
        'armor',
        'A rigid top mast stays stationary relative to the inner core, rocking the spinning shell back onto its wheels if flipped.',
        BLUE,
        metalness=0.76,
        roughness=0.30,
        explode=(0.0, 0.0, 0.64),
        anchor=(0.0, 0.0, 0.88),
        show_label=True,
    )
    mast.mesh.add_cylinder_oriented((0.0, 0.0, 0.22), (0.0, 0.0, 0.88), 0.065, 0.042, segments=16, bevel=0.008)
    mast.mesh.add_cylinder_oriented((-0.02, 0.0, 0.84), (0.14, 0.0, 0.96), 0.042, 0.032, segments=14, bevel=0.006)

    shell = asm.part(
        'fbs_shell',
        'Conical full-body steel shell',
        'weapon',
        'The entire armored outer dome rotates around the central shaft, converting the whole perimeter into an armor-deflecting weapon.',
        TITANIUM,
        metalness=0.90,
        roughness=0.24,
        explode=(0.0, 0.0, 0.34),
        pivot=(0.0, 0.0, 0.22),
        anim={'type': 'spin', 'axis': [0, 0, 1], 'speed': 13.0},
        anchor=(0.74, 0.0, 0.18),
        show_label=True,
    )
    teeth = asm.part(
        'fbs_teeth',
        'Perimeter shell teeth',
        'weapon',
        'Heavy hardened tooth blocks bolted around the lower rim engage opponents at full perimeter tip speed.',
        ORANGE,
        metalness=0.68,
        roughness=0.28,
        explode=(0.0, 0.0, 0.34),
        pivot=(0.0, 0.0, 0.22),
        parent='fbs_shell',
        anchor=(-0.86, 0.0, 0.12),
        show_label=True,
    )
    # Conical tiered shell
    shell.mesh.add_cylinder_oriented((0.0, 0.0, 0.06), (0.0, 0.0, 0.24), 0.84, 0.72, segments=36, bevel=0.015, cap0=False)
    shell.mesh.add_cylinder_oriented((0.0, 0.0, 0.24), (0.0, 0.0, 0.40), 0.72, 0.26, segments=36, bevel=0.015, cap0=False)
    shell.mesh.add_cylinder_axis((0.0, 0.0, 0.42), 0.22, 0.08, axis='z', segments=24, bevel=0.012)
    for k in range(4):
        ang = 2.0 * math.pi * k / 4
        ca, sa = math.cos(ang), math.sin(ang)
        teeth.mesh.add_oriented_bar((0.72 * ca, 0.72 * sa, 0.12), (0.93 * ca, 0.93 * sa, 0.11), 0.16, 0.11, bevel=0.014)


def _build_mixed_lifter_spinner(asm: RobotAssembly) -> None:
    _add_treaded_wheels(asm, [(-0.58, -0.80, 0.24), (-0.58, 0.80, 0.24), (0.32, -0.80, 0.24), (0.32, 0.80, 0.24)], radius=0.24, width=0.21)
    _add_armored_chassis(asm, x_rear=-0.92, x_front=0.62, y_half=0.74, z_bot=0.08, z_top=0.38, pocket_y=0.0, top_plate_explode_z=0.54)
    _add_internal_bay(asm, center_x=-0.34, z_floor=0.12, scale=0.88)
    _add_wedgelet_forks(asm, x_root=0.62, y_positions=[-0.48, 0.48], length=0.38, width=0.095, z_root=0.14)

    piv = (-0.22, 0.0, 0.42)
    arm = asm.part(
        'combo_lifter_arm',
        'Articulated lifting arm',
        'weapon',
        'Twin lifting arms carry the spinner forward and elevate to scoop, push, or strike exposed sides above opponent wedges.',
        BLUE,
        metalness=0.78,
        roughness=0.30,
        explode=(0.12, 0.0, 0.36),
        pivot=piv,
        anim={'type': 'oscillate_rot', 'axis': [0, -1, 0], 'min_deg': 0.0, 'max_deg': 32.0, 'freq': 0.72, 'curve': 'smooth'},
        anchor=(0.24, 0.0, 0.48),
        show_label=True,
    )
    arm_prof = [(-0.26, 0.38), (0.84, 0.29), (0.84, 0.41), (-0.22, 0.50)]
    for sy in (-0.16, 0.16):
        arm.mesh.add_extruded_profile(arm_prof, sy - 0.04, sy + 0.04, axis='y', bevel=0.008)
    arm.mesh.add_cylinder_axis((0.82, 0.0, 0.35), 0.06, 0.36, axis='y', segments=16)

    disc_piv = (0.82, 0.0, 0.35)
    disc = asm.part(
        'combo_disc',
        'Arm-mounted vertical disc',
        'weapon',
        'Compact vertical disc mounted at the lifter tip delivers kinetic cuts at any elevation angle.',
        ORANGE,
        metalness=0.72,
        roughness=0.26,
        explode=(0.30, 0.0, 0.36),
        pivot=disc_piv,
        parent='combo_lifter_arm',
        anim={'type': 'spin', 'axis': [0, 1, 0], 'speed': 14.0},
        anchor=(0.94, 0.0, 0.56),
        show_label=True,
    )
    n_seg = 40
    radii = [0.24 + 0.07 * ((i % 20) / 20) for i in range(n_seg)]
    disc.mesh.add_annulus(disc_piv, r_inner=0.12, r_outer=0.28, width=0.08, axis='y', segments=n_seg, bevel=0.012, tooth_profile=radii)
    disc.mesh.add_cylinder_axis(disc_piv, 0.08, 0.12, axis='y', segments=16, bevel=0.008)
    clevis = asm.part('combo_clevis', 'Lifter cylinder bracket', 'armor', 'Deck clevis anchors the front lifting actuator.', STEEL_LIGHT, metalness=0.86, roughness=0.28, explode=(0.0, 0.0, 0.54))
    clevis.mesh.add_box((0.06, 0.0, 0.42), (0.12, 0.14, 0.07), bevel=0.01)
    asm.add_link('combo_ram', None, (0.06, 0.0, 0.43), 'combo_lifter_arm', (0.42, 0.0, 0.34), radius=0.036, color=HUB_STEEL, kind='rod', explode=(0.0, 0.0, 0.54))


def _build_mixed_combo(asm: RobotAssembly) -> None:
    _add_treaded_wheels(asm, [(-0.46, -0.78, 0.23), (-0.46, 0.78, 0.23), (0.46, -0.78, 0.23), (0.46, 0.78, 0.23)], radius=0.23, width=0.20)
    _add_armored_chassis(asm, x_rear=-0.72, x_front=0.72, y_half=0.72, z_bot=0.08, z_top=0.38, pocket_y=0.34, pocket_x=0.32, top_plate_explode_z=0.46)
    _add_internal_bay(asm, center_x=0.0, z_floor=0.12, scale=0.80)

    # Front (+X) horizontal disc under wedge lip + Rear (-X) vertical drum!
    h_piv = (0.74, 0.0, 0.15)
    h_disc = asm.part(
        'combo_horiz_disc',
        'Front horizontal undercutter',
        'weapon',
        'Low front horizontal disc threatens opposing ground wedges and tires.',
        ORANGE,
        metalness=0.72,
        roughness=0.26,
        explode=(0.32, 0.0, -0.02),
        pivot=h_piv,
        anim={'type': 'spin', 'axis': [0, 0, 1], 'speed': 13.5},
        anchor=(0.98, 0.0, 0.16),
        show_label=True,
    )
    h_disc.mesh.add_annulus(h_piv, r_inner=0.14, r_outer=0.42, width=0.07, axis='z', segments=36, bevel=0.01, tooth_profile=[0.35 + 0.06 * ((i % 12) / 12) for i in range(36)])
    h_disc.mesh.add_cylinder_axis(h_piv, 0.12, 0.12, axis='z', segments=18)

    v_piv = (-0.72, 0.0, 0.30)
    v_drum = asm.part(
        'combo_vert_drum',
        'Rear vertical drum spinner',
        'weapon',
        'Driving backward turns the machine into a compact vertical drum spinner for asymmetric matchups.',
        BLUE,
        metalness=0.78,
        roughness=0.26,
        explode=(-0.32, 0.0, 0.10),
        pivot=v_piv,
        anim={'type': 'spin', 'axis': [0, -1, 0], 'speed': 15.0},
        anchor=(-0.74, 0.0, 0.50),
        show_label=True,
    )
    v_drum.mesh.add_cylinder_axis(v_piv, 0.22, 0.56, axis='y', segments=26, bevel=0.018)
    for k in range(2):
        ang = math.pi * k
        v_drum.mesh.add_box((v_piv[0] + 0.22 * math.cos(ang), 0.0, v_piv[2] + 0.22 * math.sin(ang)), (0.09, 0.52, 0.09), bevel=0.01)


def _build_puncher(asm: RobotAssembly) -> None:
    _add_treaded_wheels(asm, [(-0.58, -0.80, 0.23), (-0.58, 0.80, 0.23), (0.30, -0.80, 0.23), (0.30, 0.80, 0.23)], radius=0.23, width=0.21)
    _add_armored_chassis(asm, x_rear=-0.92, x_front=0.66, y_half=0.74, z_bot=0.08, z_top=0.40, pocket_y=0.32, pocket_x=0.42, top_plate_explode_z=0.52)
    _add_internal_bay(asm, center_x=-0.42, z_floor=0.12, scale=0.84)
    _add_wedgelet_forks(asm, x_root=0.72, y_positions=[-0.48, 0.48], length=0.40, width=0.10, z_root=0.14)

    rails = asm.part(
        'linear_rails',
        'Linear punch guide rails',
        'armor',
        'Twin hardened steel tracks guide the spinning puncher forward on impact while keeping it shielded behind front armor.',
        STEEL_LIGHT,
        metalness=0.88,
        roughness=0.25,
        explode=(0.0, 0.0, 0.22),
    )
    for sy in (-0.28, 0.28):
        rails.mesh.add_box((0.28, sy, 0.30), (0.78, 0.06, 0.07), bevel=0.01)

    carriage = asm.part(
        'punch_carriage',
        'Sliding punch carriage',
        'weapon',
        'A reciprocating sled drives the pre-spun flywheel forward into opponents trapped on the front wedge forks.',
        BLUE,
        metalness=0.82,
        roughness=0.28,
        explode=(0.24, 0.0, 0.22),
        anim={'type': 'oscillate_slide', 'dir': [1, 0, 0], 'dist': 0.38, 'freq': 1.05, 'curve': 'punch'},
        anchor=(0.24, -0.26, 0.34),
    )
    for sy in (-0.24, 0.24):
        carriage.mesh.add_box((0.26, sy, 0.30), (0.28, 0.07, 0.14), bevel=0.012)

    drum_piv = (0.30, 0.0, 0.32)
    drum = asm.part(
        'punch_drum',
        'Reciprocating puncher flywheel',
        'weapon',
        'A compact dense spinner stores kinetic energy safely recessed inside the chassis and punches forward on command.',
        ORANGE,
        metalness=0.72,
        roughness=0.26,
        explode=(0.34, 0.0, 0.22),
        pivot=drum_piv,
        parent='punch_carriage',
        anim={'type': 'spin', 'axis': [0, 1, 0], 'speed': 16.5},
        anchor=(0.48, 0.0, 0.54),
        show_label=True,
    )
    drum.mesh.add_cylinder_axis(drum_piv, 0.21, 0.38, axis='y', segments=26, bevel=0.016)
    for k in range(3):
        ang = 2.0 * math.pi * k / 3
        drum.mesh.add_box((drum_piv[0] + 0.21 * math.cos(ang), 0.0, drum_piv[2] + 0.21 * math.sin(ang)), (0.09, 0.34, 0.09), bevel=0.01)


def _build_thwackbot(asm: RobotAssembly) -> None:
    _add_treaded_wheels(asm, [(0.0, -0.74, 0.64), (0.0, 0.74, 0.64)], radius=0.64, width=0.14, treads=24, spoked=True)
    hub_body = asm.part(
        'thwack_hub',
        'Compact central hub pod',
        'armor',
        'A cylindrical electronics pod suspended inside giant spoked wheels leaves no low frame corners for wedge opponents to grab.',
        STEEL_MID,
        metalness=0.80,
        roughness=0.34,
        explode=(0.0, 0.0, 0.16),
        show_label=True,
    )
    hub_body.mesh.add_cylinder_axis((0.0, 0.0, 0.64), 0.24, 1.18, axis='y', segments=24, bevel=0.02)
    _add_internal_bay(asm, center_x=0.0, z_floor=0.46, scale=0.65)

    piv = (0.0, 0.0, 0.64)
    tail = asm.part(
        'thwack_boom',
        'Overhead thwack-spinner boom',
        'weapon',
        'A long articulated tail whips over the top of the oversized wheels as the chassis torques backward and forward.',
        TITANIUM,
        metalness=0.88,
        roughness=0.25,
        explode=(0.0, 0.0, 0.42),
        pivot=piv,
        anim={'type': 'oscillate_rot', 'axis': [0, 1, 0], 'min_deg': -48.0, 'max_deg': 48.0, 'freq': 0.90, 'curve': 'snap'},
        anchor=(0.0, 0.0, 1.32),
        show_label=True,
    )
    blade = asm.part(
        'thwack_blade',
        'Hammer-thwack strike head',
        'weapon',
        'A weighted cutting bar at the boom tip amplifies angular velocity at full reach.',
        ORANGE,
        metalness=0.66,
        roughness=0.28,
        explode=(0.0, 0.0, 0.42),
        pivot=piv,
        parent='thwack_boom',
    )
    tail.mesh.add_oriented_bar((0.0, 0.0, 0.64), (0.0, 0.0, 1.34), 0.12, 0.09, bevel=0.012)
    blade.mesh.add_box((0.0, 0.0, 1.36), (0.28, 0.16, 0.14), bevel=0.016)


def _build_unknown(asm: RobotAssembly) -> None:
    _add_treaded_wheels(asm, [(-0.56, -0.78, 0.22), (-0.56, 0.78, 0.22), (0.34, -0.78, 0.22), (0.34, 0.78, 0.22)], radius=0.22, width=0.20)
    _add_armored_chassis(asm, x_rear=-0.90, x_front=0.62, y_half=0.72, z_bot=0.08, z_top=0.38, pocket_y=0.0, accent=BLUE)
    _add_internal_bay(asm, center_x=-0.30, z_floor=0.12, scale=0.85)
    marker = asm.part(
        'unknown_mount',
        'Unclassified weapon mount',
        'weapon',
        'Official profile details are missing from the retrieved dataset for this category, so no specific weapon silhouette is assumed.',
        BLUE,
        metalness=0.60,
        roughness=0.38,
        explode=(0.0, 0.0, 0.40),
        anchor=(0.25, 0.0, 0.48),
        show_label=True,
    )
    marker.mesh.add_box((0.18, 0.0, 0.45), (0.48, 0.48, 0.10), bevel=0.015)


_BUILDERS = {
    ('Vertical spinner', 'disc'): _build_vertical_disc,
    ('Vertical spinner', 'drum'): _build_vertical_drum,
    ('Vertical spinner', 'eggbeater'): _build_vertical_eggbeater,
    ('Vertical spinner', 'bar'): _build_vertical_bar_tall,
    ('Horizontal spinner', 'bar'): _build_horizontal_bar,
    ('Horizontal spinner', 'disc'): _build_horizontal_undercutter,
    ('Horizontal spinner', 'drum'): _build_horizontal_drum,
    ('Flipper', 'wedge'): _build_flipper,
    ('Hammer saw', 'overhead'): _build_hammer_saw,
    ('Control / crusher', 'crusher'): _build_crusher,
    ('Control / crusher', 'lifter'): _build_lifter,
    ('Hammer', 'overhead'): _build_hammer,
    ('Full-body spinner', 'shell'): _build_full_body_spinner,
    ('Mixed / modular', 'lifter_spinner'): _build_mixed_lifter_spinner,
    ('Mixed / modular', 'combo'): _build_mixed_combo,
    ('Puncher', 'puncher'): _build_puncher,
    ('Other / unclassified', 'thwackbot'): _build_thwackbot,
}


def infer_schematic_variant(
    family: str,
    robot: str | None = None,
    weapon_types: tuple[str, ...] | list[str] | None = None,
) -> str:
    """Infer the closest illustrative 3D schematic sub-variant from recorded types & robot."""
    opts = VARIANT_OPTIONS.get(family, [])
    if not opts:
        return 'unknown'
    valid_ids = {o['id'] for o in opts}
    rkey = _robot_key(robot)
    types_text = ' | '.join(str(t).lower() for t in (weapon_types or ()) if t)

    if family == 'Vertical spinner':
        if 'eggbeater' in types_text or 'egg beater' in types_text:
            return 'eggbeater'
        if rkey in ('huge', 'monsoon'):
            return 'bar'
        if 'drum' in types_text:
            return 'drum'
        if rkey in _ROBOT_ARCHETYPES_BY_KEY and _ROBOT_ARCHETYPES_BY_KEY[rkey][0] == family:
            cand = _ROBOT_ARCHETYPES_BY_KEY[rkey][1]
            if cand in valid_ids:
                return cand
        return 'disc'

    if family == 'Horizontal spinner':
        if 'undercutter' in types_text:
            return 'disc'
        if 'drum' in types_text:
            return 'drum'
        if rkey in _ROBOT_ARCHETYPES_BY_KEY and _ROBOT_ARCHETYPES_BY_KEY[rkey][0] == family:
            cand = _ROBOT_ARCHETYPES_BY_KEY[rkey][1]
            if cand in valid_ids:
                return cand
        if 'disc' in types_text or 'disk' in types_text:
            return 'disc'
        return 'bar'

    if family == 'Control / crusher':
        if ('crusher' in types_text or 'krusher' in types_text or 'piercing' in types_text) and 'lifter' not in types_text:
            return 'crusher'
        if rkey in _ROBOT_ARCHETYPES_BY_KEY and _ROBOT_ARCHETYPES_BY_KEY[rkey][0] == family:
            cand = _ROBOT_ARCHETYPES_BY_KEY[rkey][1]
            if cand in valid_ids:
                return cand
        if 'crusher' in types_text or 'krusher' in types_text or 'piercing' in types_text:
            return 'crusher'
        return 'lifter'

    if family == 'Mixed / modular':
        if 'combo' in types_text or 'bi-weapon' in types_text:
            return 'combo'
        if rkey in _ROBOT_ARCHETYPES_BY_KEY and _ROBOT_ARCHETYPES_BY_KEY[rkey][0] == family:
            cand = _ROBOT_ARCHETYPES_BY_KEY[rkey][1]
            if cand in valid_ids:
                return cand
        return 'lifter_spinner'

    return opts[0]['id']


def resolve_archetype(
    family: str | None,
    variant: str | None = None,
    robot: str | None = None,
    weapon_types: tuple[str, ...] | list[str] | None = None,
) -> tuple[str, str]:
    """Resolve a canonical (family, variant) pair from UI inputs."""
    rkey = _robot_key(robot)
    if not family and rkey in _ROBOT_ARCHETYPES_BY_KEY:
        rf, rv = _ROBOT_ARCHETYPES_BY_KEY[rkey]
        if variant and any(o['id'] == variant for o in VARIANT_OPTIONS.get(rf, [])):
            return rf, variant
        return rf, infer_schematic_variant(rf, robot, weapon_types) if weapon_types else rv
    fam = family if family in VARIANT_OPTIONS or family == 'Unknown' else 'Vertical spinner'
    if fam == 'Unknown':
        return 'Unknown', 'unknown'
    opts = VARIANT_OPTIONS[fam]
    if variant and any(o['id'] == variant for o in opts):
        return fam, variant
    return fam, infer_schematic_variant(fam, robot, weapon_types)


@lru_cache(maxsize=32)
def build_lab_scene(family: str | None = 'Vertical spinner', variant: str | None = None) -> dict[str, Any]:
    """Build and cache a complete 3D CAD schematic scene dict for the WebGL2 Design Lab."""
    fam, var = resolve_archetype(family, variant)
    if fam == 'Unknown':
        title = 'Unknown weapon profile'
        subtitle = 'Missing official profile data'
        desc = 'No specific weapon profile is available for this selection, so no weapon geometry is assumed.'
        examples = ''
    else:
        title = MODEL_INFO[fam][0]
        opt = next(o for o in VARIANT_OPTIONS[fam] if o['id'] == var)
        subtitle = opt['label']
        desc = opt['summary']
        examples = opt['examples']

    asm = RobotAssembly(fam, var, title, subtitle)
    builder = _BUILDERS.get((fam, var), _build_unknown)
    builder(asm)

    return {
        'family': fam,
        'variant': var,
        'title': title,
        'subtitle': subtitle,
        'description': desc,
        'examples': examples,
        'parts': [p.to_dict() for p in asm.parts.values()],
        'links': asm.links,
    }


@lru_cache(maxsize=32)
def get_scene_parts_meta(family: str | None = 'Vertical spinner', variant: str | None = None) -> tuple[dict[str, Any], ...]:
    """Return cached lightweight metadata for all modeled parts of a schematic."""
    scene = build_lab_scene(family, variant)
    return tuple(
        {
            'id': p['id'],
            'name': p['name'],
            'role': p['role'],
            'description': p['description'],
            'color': p['color'],
            'showLabel': bool(p.get('showLabel', False)),
        }
        for p in scene['parts']
    )


def make_robot(family: str | None, variant: str | None = None) -> go.Figure:
    """Return a Plotly 3D fallback figure built from the high-detail schematic meshes."""
    fam, var = resolve_archetype(family, variant)
    asm = RobotAssembly(fam, var, fam, var)
    _BUILDERS.get((fam, var), _build_unknown)(asm)

    fig = go.Figure()
    for p in asm.parts.values():
        pos = p.mesh.positions
        idx = p.mesh.indices
        if not idx:
            continue
        fig.add_trace(
            go.Mesh3d(
                x=pos[0::3],
                y=pos[1::3],
                z=pos[2::3],
                i=idx[0::3],
                j=idx[1::3],
                k=idx[2::3],
                color=p.color,
                flatshading=True,
                lighting=dict(ambient=0.45, diffuse=0.82, specular=0.35, roughness=0.45),
                name=p.name,
                hoverinfo='name',
                showlegend=False,
            )
        )
    fig.update_layout(
        height=420,
        margin=dict(l=0, r=0, t=0, b=0),
        paper_bgcolor='#101723',
        scene=dict(
            bgcolor='#101723',
            xaxis=dict(visible=False, range=[-1.4, 1.4]),
            yaxis=dict(visible=False, range=[-1.3, 1.3]),
            zaxis=dict(visible=False, range=[0, 1.6]),
            aspectmode='data',
            camera=dict(eye=dict(x=1.25, y=-1.35, z=0.85)),
        ),
        uirevision='robot-camera',
    )
    return fig
