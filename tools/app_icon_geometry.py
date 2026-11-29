#!/usr/bin/env python3
"""Project verified modern China geometry, or compute a numeric icon distance field."""
import argparse
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def geometry(output):
    from pyproj import Transformer
    from shapely import transform, minimum_bounding_circle, minimum_bounding_radius
    from shapely.geometry import shape, box
    from shapely.affinity import affine_transform
    from shapely.ops import unary_union

    source = ROOT / 'assets/basemap/中国_省.geojson'
    doc = json.loads(source.read_text())
    provinces = [shape(f['geometry']) for f in doc['features'] if f['geometry']['type'] == 'MultiPolygon']
    auxiliary = [shape(f['geometry']) for f in doc['features'] if f['geometry']['type'] == 'MultiLineString']
    assert len(provinces) == 34 and all(p.is_valid for p in provinces)
    china = unary_union(provinces)
    internal = unary_union([p.boundary for p in provinces]).difference(china.boundary)
    aea = '+proj=aea +lat_1=25 +lat_2=47 +lat_0=35 +lon_0=105 +ellps=GRS80 +units=m +no_defs'
    projection = Transformer.from_crs('EPSG:4490', aea, always_xy=True)
    main_window = box(-180, 17.5, 180, 90)
    south_window = box(-180, -90, 180, 17.5)
    main_china = china.intersection(main_window)
    south_china = china.intersection(south_window)
    assert main_china.union(south_china).symmetric_difference(china).area < 1e-10
    project = lambda g: transform(g, projection.transform, interleaved=False)
    main_projected = project(main_china)
    circle = minimum_bounding_circle(main_projected)
    center = (circle.centroid.x, circle.centroid.y)
    scale = 460 / minimum_bounding_radius(main_projected)
    main_pixel_geometry = affine_transform(main_projected, [scale,0,0,-scale,
        520-center[0]*scale,480+center[1]*scale])
    assert main_pixel_geometry.buffer(2).intersection(box(96,646,144,734)).area < 1e-8, 'Map touches preserved seal'

    def coords(g):
        if g.geom_type in ('LineString', 'LinearRing'):
            yield from g.coords
        elif g.geom_type == 'Polygon':
            yield from g.exterior.coords
            for ring in g.interiors:
                yield from ring.coords
        else:
            for child in g.geoms:
                yield from coords(child)

    def point(x, y):
        return 520 + (x-center[0])*scale, 480 - (y-center[1])*scale

    def path(g, to_pixel=point):
        if g.is_empty:
            return ''
        if g.geom_type in ('LineString', 'LinearRing'):
            return 'M' + 'L'.join(f'{x:.3f},{y:.3f}' for x, y in (to_pixel(*p) for p in g.coords))
        if g.geom_type == 'Polygon':
            return path(g.exterior,to_pixel)+'Z'+''.join(path(r,to_pixel)+'Z' for r in g.interiors)
        return ''.join(path(child,to_pixel) for child in getattr(g, 'geoms', []))

    def display_path(g):
        return path(project(g.intersection(main_window)))

    main_pixels = [point(x,y) for x,y in coords(main_projected)]
    main_bounds = [min(p[0] for p in main_pixels),min(p[1] for p in main_pixels),
                   max(p[0] for p in main_pixels),max(p[1] for p in main_pixels)]

    result = {
        'source': str(source.relative_to(ROOT)),
        'sourceSha256': hashlib.sha256(source.read_bytes()).hexdigest(),
        'projection': aea, 'provinceCount': 34, 'simplification': 'none',
        'fit': {'mode':'large-main-map-without-south-sea-inset',
                'centerMeters': center, 'pixelsPerMeter': scale, 'safeRadiusPixels': 488,
                'mainlandPixelBounds':main_bounds,'mainlandWidthPixels':main_bounds[2]-main_bounds[0]},
        'chinaPath': display_path(china), 'provincePath': display_path(internal),
        'auxiliaryPath': ''.join(display_path(g) for g in auxiliary),
        'southSeaInsetOmitted': True,
        'displayCoverage': 'Icon main map only (north of 17.5 degrees); inset diagram and label omitted at user request. Source and in-app maps unchanged.',
        'sourceAreaDegreesSquared': china.area,
        'hasTaiwan': any(f['properties'].get('gb') == '156710000' for f in doc['features']),
    }
    output.write_text(json.dumps(result, ensure_ascii=False, separators=(',', ':')))


def distance_field(alpha_file, output):
    import numpy as np
    from scipy.ndimage import distance_transform_edt

    alpha = np.fromfile(alpha_file, dtype=np.uint8).reshape(1024, 1024)
    inside = alpha >= 128
    distance = distance_transform_edt(inside) - distance_transform_edt(~inside)
    # 0.5 is the silhouette; the 64px signed range also covers narrow island edges.
    sdf = np.clip(127.5 + distance * (127.5 / 64), 0, 255).astype(np.uint8)
    sdf.tofile(output)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('mode', choices=['geometry', 'sdf'])
    parser.add_argument('output', type=Path)
    parser.add_argument('--alpha', type=Path)
    args = parser.parse_args()
    if args.mode == 'geometry':
        geometry(args.output)
    else:
        assert args.alpha is not None
        distance_field(args.alpha, args.output)
