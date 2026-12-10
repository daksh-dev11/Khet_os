from __future__ import annotations

import math
from dataclasses import dataclass
from decimal import Decimal, ROUND_HALF_UP

from pyproj import Transformer
from shapely import affinity
from shapely.geometry import LineString, Point, Polygon, mapping, shape
from shapely.ops import split, transform, unary_union

AREA_TOL = 0.005
BISECT_ITERS = (48, 96)


class SplitterError(Exception):
    pass


@dataclass(frozen=True)
class Strip:
    zone_index: int
    geom_lnglat: object
    area_m2: float
    axis_extent_m: float


def half_up(value: float, places: int = 2) -> float:
    quantum = Decimal(1).scaleb(-places)
    return float(Decimal(str(value)).quantize(quantum, rounding=ROUND_HALF_UP))


def _long_axis_deg(poly: Polygon) -> float:
    rect = poly.minimum_rotated_rectangle
    xs, ys = rect.exterior.coords.xy
    edges = [(xs[i + 1] - xs[i], ys[i + 1] - ys[i]) for i in range(len(xs) - 1)]
    dx, dy = max(edges, key=lambda e: math.hypot(*e))
    return math.degrees(math.atan2(dy, dx))


def _split_at(poly, x: float):
    minx, miny, maxx, maxy = poly.bounds
    if x <= minx:
        return None, poly
    if x >= maxx:
        return poly, None
    parts = list(split(poly, LineString([(x, miny - 1.0), (x, maxy + 1.0)])).geoms)
    left = [p for p in parts if p.representative_point().x < x]
    right = [p for p in parts if p.representative_point().x >= x]
    return (unary_union(left) if left else None), (unary_union(right) if right else None)


def _find_cut(poly, target_m2: float, iters: int) -> float:
    lo, hi = poly.bounds[0], poly.bounds[2]
    for _ in range(iters):
        mid = (lo + hi) / 2
        left, _ = _split_at(poly, mid)
        if (left.area if left is not None else 0.0) < target_m2:
            lo = mid
        else:
            hi = mid
    return (lo + hi) / 2


def split_equal_area(
    polygon_geojson: dict,
    n: int,
    geodesic_area_m2: float,
    pin_lnglat: tuple[float, float] | None = None,
    clip_fraction: float = 1.0,
) -> list[Strip]:
    if n < 1:
        raise SplitterError("PLAN_SPLITTER_UNEVEN")
    clip_fraction = min(1.0, max(0.0, clip_fraction))
    poly_ll = shape(polygon_geojson)
    if not poly_ll.is_valid or poly_ll.is_empty:
        raise SplitterError("PLAN_SPLITTER_UNEVEN")
    c = poly_ll.centroid
    crs = f"+proj=aeqd +lat_0={c.y} +lon_0={c.x} +x_0=0 +y_0=0 +datum=WGS84 +units=m +no_defs"
    fwd = Transformer.from_crs("EPSG:4326", crs, always_xy=True)
    inv = Transformer.from_crs(crs, "EPSG:4326", always_xy=True)
    metric = transform(fwd.transform, poly_ll)
    angle = _long_axis_deg(metric)
    flat = affinity.rotate(metric, -angle, origin=(0, 0))
    total_projected = flat.area
    if total_projected <= 0:
        raise SplitterError("PLAN_SPLITTER_UNEVEN")

    slab = flat
    if clip_fraction < 1.0:
        target = flat.area * clip_fraction
        px = None
        if pin_lnglat is not None:
            px = affinity.rotate(Point(*fwd.transform(*pin_lnglat)), -angle, origin=(0, 0)).x
        candidates = []
        cut_left = _find_cut(flat, target, 96)
        left, _ = _split_at(flat, cut_left)
        if left is not None:
            candidates.append(left)
        cut_right = _find_cut(flat, flat.area - target, 96)
        _, right = _split_at(flat, cut_right)
        if right is not None:
            candidates.append(right)
        if candidates:
            if px is not None:
                slab = min(candidates, key=lambda g: abs(g.centroid.x - px))
            else:
                slab = candidates[0]

    if n == 1:
        pieces = [slab]
    else:
        pieces = None
        slab_target = slab.area / n
        for iters in BISECT_ITERS:
            remaining, out = slab, []
            for _ in range(n - 1):
                cut = _find_cut(remaining, slab_target, iters)
                left, right = _split_at(remaining, cut)
                if left is None or right is None:
                    out = []
                    break
                out.append(left)
                remaining = right
            if out:
                out.append(remaining)
                if all(p is not None for p in out) and max(abs(p.area - slab_target) / slab_target for p in out) <= AREA_TOL:
                    pieces = out
                    break
        if pieces is None:
            raise SplitterError("PLAN_SPLITTER_UNEVEN")

    pieces.sort(key=lambda p: p.centroid.x)
    if pin_lnglat is not None:
        px = affinity.rotate(Point(*fwd.transform(*pin_lnglat)), -angle, origin=(0, 0)).x
        if abs(px - pieces[-1].centroid.x) < abs(px - pieces[0].centroid.x):
            pieces.reverse()

    scale = geodesic_area_m2 * clip_fraction / slab.area
    strips: list[Strip] = []
    for i, piece in enumerate(pieces, start=1):
        minx, _, maxx, _ = piece.bounds
        if n == 1 and clip_fraction == 1.0:
            back = poly_ll
        else:
            back = transform(inv.transform, affinity.rotate(piece, angle, origin=(0, 0)))
        strips.append(Strip(i, back, piece.area * scale, maxx - minx))
    return strips


def _round_coords(value, dp: int):
    if isinstance(value, float):
        return round(value, dp)
    return [_round_coords(v, dp) for v in value]


def to_geojson(strip: Strip, dp: int = 6) -> dict:
    geom = mapping(strip.geom_lnglat)
    return {"type": geom["type"], "coordinates": _round_coords(geom["coordinates"], dp)}


def build_strips(session: dict) -> list[Strip]:
    plot = session["plot"]
    hyd = session["hydraulics"]
    planned = hyd.get("planned_area_ha")
    planned = plot["area_ha"] if planned is None else planned
    clip = 1.0 if planned >= half_up(plot["area_ha"], 2) else planned / plot["area_ha"]
    return split_equal_area(
        plot["polygon"],
        hyd["zone_count"],
        plot["area_m2"],
        (plot["pin"]["lng"], plot["pin"]["lat"]),
        clip_fraction=clip,
    )
