from __future__ import annotations

import math
import re

from pyproj import Transformer
from shapely import affinity
from shapely.geometry import Point, mapping, shape
from shapely.ops import transform

from app.engine.result import EngineResult
from app.engine import zones
from app.models.stage2 import KvkSection, KvkItem, SamplingPlan

R_KM = 6371.0088


def haversine_km(lat1: float, lng1: float, lat2: float, lng2: float) -> float:
    p1, p2 = math.radians(lat1), math.radians(lat2)
    dp = math.radians(lat2 - lat1)
    dl = math.radians(lng2 - lng1)
    a = math.sin(dp / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dl / 2) ** 2
    return R_KM * 2 * math.atan2(math.sqrt(a), math.sqrt(1 - a))


def nearest(req, session, data, clock) -> EngineResult:
    plot = session["plot"]
    state = plot["state_code"]
    states = [state] + list(data.neighbours.get(state, []))
    pool = []
    seen = set()
    for candidate_state in states:
        for row in data.kvk.get(candidate_state, []):
            if row["kvk_id"] not in seen:
                seen.add(row["kvk_id"])
                pool.append(row)
    ranked = []
    for row in pool:
        distance = haversine_km(plot["centroid"]["lat"], plot["centroid"]["lng"], row["lat"], row["lng"])
        ranked.append((distance, row["kvk_id"], row))
    ranked.sort(key=lambda x: (round(x[0], 1), x[1]))

    items = []
    in_state_count = sum(1 for row in pool if row.get("state_code") == state)
    for distance, _kvk_id, row in ranked[:3]:
        phone = row.get("phone")
        items.append(KvkItem(
            kvk_id=row["kvk_id"],
            name=row["name"],
            host_institution=row.get("host_institution"),
            district=row["district"],
            distance_km=round(distance, 1),
            phone=phone,
            soil_testing_lab=row["soil_testing_lab"],
            coord_precision=row["coord_precision"],
            tel_uri="tel:" + "".join(re.findall(r"\d", phone)) if phone else None,
            geo_uri=f"geo:{row['lat']},{row['lng']}",
        ))

    flags = []
    if items and items[0].distance_km > 100:
        flags.append("KVK_ALL_FAR")
    if in_state_count < 3:
        flags.append("KVK_NONE_IN_STATE_SHARD")
    if any(row.phone is None for row in items):
        flags.append("KVK_PHONE_MISSING")
    if any(row.coord_precision == "district_hq" for row in items):
        flags.append("KVK_COORD_APPROXIMATE")

    selected = req.kvk_selected_id
    if selected is None:
        selected = session.get("kvk", {}).get("kvk_selected_id")
    kvk = KvkSection(nearest=items, kvk_selected_id=selected, flags=flags)

    composite_samples = math.ceil(plot["area_ha"] / 2.5)
    points_per_composite = 8 if plot["area_ha"] <= 1.0 else 10
    strips = zones.split_equal_area(plot["polygon"], composite_samples, plot["area_m2"], pin_lnglat=(plot["pin"]["lng"], plot["pin"]["lat"]))

    features = []
    for strip in strips:
        composite_id = f"C{strip.zone_index}"
        geom = strip.geom_lnglat
        gc = geom.centroid
        crs = f"+proj=aeqd +lat_0={gc.y} +lon_0={gc.x} +x_0=0 +y_0=0 +datum=WGS84 +units=m +no_defs"
        fwd = Transformer.from_crs("EPSG:4326", crs, always_xy=True)
        inv = Transformer.from_crs(crs, "EPSG:4326", always_xy=True)
        geom_metric = transform(fwd.transform, geom)
        bounds = geom_metric.bounds
        minx, miny, maxx, maxy = bounds
        if maxx - minx >= maxy - miny:
            axis_min, axis_max = minx, maxx
            cross_center = (miny + maxy) / 2
            width = maxy - miny
            vertical = False
        else:
            axis_min, axis_max = miny, maxy
            cross_center = (minx + maxx) / 2
            width = maxx - minx
            vertical = True
        for k in range(points_per_composite):
            t = (k + 0.5) / points_per_composite
            axis_value = axis_min + t * (axis_max - axis_min)
            offset = 0.35 * width
            cross_value = cross_center - offset if k % 2 == 0 else cross_center + offset
            if vertical:
                point_metric = Point(cross_value, axis_value)
            else:
                point_metric = Point(axis_value, cross_value)
            point = point_metric
            if not geom_metric.contains(point) and not geom_metric.touches(point):
                rep = geom_metric.representative_point()
                inside = rep
                outside = point
                for _ in range(20):
                    midpoint = Point(
                        (inside.x + outside.x) / 2,
                        (inside.y + outside.y) / 2,
                    )
                    if geom_metric.contains(midpoint) or geom_metric.touches(midpoint):
                        inside = midpoint
                    else:
                        outside = midpoint
                point = inside

            lonlat = transform(inv.transform, point)
            lng, lat = float(lonlat.x), float(lonlat.y)
            features.append({
                "type": "Feature",
                "geometry": {"type": "Point", "coordinates": [lng, lat]},
                "properties": {"composite_id": composite_id, "sequence": k + 1},
            })

    plan = SamplingPlan(
        composite_samples=composite_samples,
        points_per_composite=points_per_composite,
        depth_cm=15,
        points={"type": "FeatureCollection", "features": features},
    )
    return EngineResult({"kvk": kvk.dump(), "soil": {"sampling_plan": plan.dump()}})
