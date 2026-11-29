#!/usr/bin/env python3
"""Reconcile modern reference layers only; never import a historical map builder."""
import argparse
import hashlib
import json
from pathlib import Path

from shapely.geometry import GeometryCollection, LineString, MultiLineString, MultiPolygon, mapping, shape
from shapely.ops import unary_union

ROOT = Path(__file__).resolve().parents[1]
NEW_SOURCE = ROOT / 'assets/basemap/中国_省.geojson'
OLD_SOURCE = ROOT / 'app/src/main/assets/basemap/ne_50m_admin_0_countries.geojson'
OLD_PROVINCES = ROOT / 'app/src/main/assets/basemap/ne_50m_admin_1_states_provinces.geojson'
OUTPUTS = [ROOT / 'assets/basemap/modern_reference.geojson',
           ROOT / 'app/src/main/assets/basemap/modern_reference.geojson']
CHINA_CODES = {'CHN', 'TWN', 'HKG', 'MAC'}


def polygon_parts(geometry):
    if geometry.geom_type == 'Polygon':
        return [geometry]
    return [p for g in getattr(geometry, 'geoms', []) for p in polygon_parts(g)]


def line_parts(geometry):
    if geometry.geom_type in ('LineString', 'LinearRing'):
        return [LineString(geometry.coords)] if geometry.length else []
    return [p for g in getattr(geometry, 'geoms', []) for p in line_parts(g)]


def feature(geometry, **properties):
    return {'type': 'Feature', 'properties': properties, 'geometry': mapping(geometry)}


def source_record(path):
    return {'path': str(path.relative_to(ROOT)),
            'sha256': hashlib.sha256(path.read_bytes()).hexdigest()}


def legacy_viewport():
    points = []
    for path, include_china in [(OLD_SOURCE, False), (OLD_PROVINCES, True)]:
        for f in json.loads(path.read_text())['features']:
            props = f['properties']
            is_china = (props.get('adm0_a3') or props.get('ADM0_A3')) == 'CHN'
            if is_china != include_china:
                continue
            geom = f['geometry']
            rings = [geom['coordinates'][0]] if geom['type'] == 'Polygon' else [p[0] for p in geom['coordinates']]
            for ring in rings:
                sampled = ring[::max(1, len(ring) // 80)]
                points.extend(sampled)
                if sampled[-1] != ring[-1]:
                    points.append(ring[-1])
    return [min(p[0] for p in points), min(p[1] for p in points),
            max(p[0] for p in points), max(p[1] for p in points)]


def build():
    new = json.loads(NEW_SOURCE.read_text())
    old = json.loads(OLD_SOURCE.read_text())
    provinces = [f for f in new['features'] if f['geometry']['type'] in ('Polygon', 'MultiPolygon')]
    auxiliary = [shape(f['geometry']) for f in new['features'] if f['geometry']['type'] in ('LineString', 'MultiLineString')]
    expected_codes = {'11','12','13','14','15','21','22','23','31','32','33','34','35','36','37',
                      '41','42','43','44','45','46','50','51','52','53','54','61','62','63','64','65','71','81','82'}
    assert len(provinces) == 34
    assert {f['properties']['gb'][3:5] for f in provinces} == expected_codes
    assert all(shape(f['geometry']).is_valid for f in new['features'])
    china = unary_union([shape(f['geometry']) for f in provinces])
    features = []
    for f in provinces:
        geometry = shape(f['geometry'])
        largest = max(polygon_parts(geometry), key=lambda p: p.area)
        point = largest.representative_point()
        features.append(feature(geometry, kind='province', code=f['properties']['gb'],
                                name=f['properties']['name'], labelPoint=[point.x, point.y]))
    clipped_count = 0
    countries = []
    for f in old['features']:
        props = f['properties']
        if props['ADM0_A3'] in CHINA_CODES:
            continue
        source = shape(f['geometry'])
        assert source.is_valid
        intersects = source.intersection(china).area > 0
        geometry = MultiPolygon(polygon_parts(source.difference(china))) if intersects else source
        if geometry.is_empty:
            continue
        assert geometry.is_valid
        assert geometry.intersection(china).area < 1e-10
        largest = max(polygon_parts(geometry), key=lambda p: p.area)
        point = largest.representative_point()
        countries.append(geometry)
        clipped_count += int(intersects)
        features.append(feature(geometry, kind='country', code=props['ADM0_A3'],
                                name=props.get('NAME_ZH') or props['NAME'],
                                labelPoint=[point.x, point.y], clippedToModernChina=intersects))
    # Noding a shared network retains source vertices and draws each exact edge once.
    country_edges = unary_union([china.boundary] + [g.boundary for g in countries])
    province_edges = unary_union([shape(f['geometry']).boundary for f in provinces]).difference(china.boundary)
    for kind, geometry in [('country-boundaries', country_edges), ('province-boundaries', province_edges),
                           ('auxiliary-boundaries', GeometryCollection(auxiliary))]:
        features.append(feature(MultiLineString(line_parts(geometry)), kind=kind))
    output = {
        'type': 'FeatureCollection', 'schemaVersion': 1,
        'coordinatePolicy': 'Source longitude/latitude retained for small-scale visualization. CGCS2000/EPSG:4490 China and CRS84/WGS84 Natural Earth; no GCJ-02 shift, datum transformation, or survey-accuracy claim.',
        'chinaBoundaryAuthority': 'User-supplied Tianditu China province download; China geometry is never clipped to Natural Earth.',
        'foreignBoundaryPolicy': 'Remove CHN/TWN/HKG/MAC from the foreign reference layer. Subtract new China union from remaining modern country polygons only. Do not infer ownership of old-China-only gaps.',
        'simplification': 'none',
        'viewportBounds': legacy_viewport(),
        'sources': [source_record(NEW_SOURCE), source_record(OLD_SOURCE), source_record(OLD_PROVINCES)],
        'licenseStatus': 'Download provenance recorded; redistribution authorization and final public map review are not established by this generated file.',
        'features': features,
    }
    text = json.dumps(output, ensure_ascii=False, separators=(',', ':')) + '\n'
    return text, {'provinceCount': 34, 'countryCount': len(countries), 'clippedCountryCount': clipped_count,
                  'viewportBounds': output['viewportBounds'], 'bytes': len(text.encode())}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--write', action='store_true', help='Write only the two modern basemap outputs')
    args = parser.parse_args()
    output, report = build()
    if args.write:
        for path in OUTPUTS:
            path.write_text(output)
    else:
        for path in OUTPUTS:
            assert path.read_text() == output, f'Outdated modern basemap: {path}'
    print(json.dumps(report, ensure_ascii=False))


if __name__ == '__main__':
    main()
