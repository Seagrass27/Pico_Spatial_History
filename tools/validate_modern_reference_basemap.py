#!/usr/bin/env python3
"""Validate modern-only clipping and byte-preservation of historical assets."""
import argparse
import hashlib
import json
import subprocess
from pathlib import Path

from shapely.geometry import Point, shape
from shapely.ops import unary_union

from build_modern_reference_basemap import CHINA_CODES, NEW_SOURCE, OLD_SOURCE, OUTPUTS, ROOT, build, legacy_viewport

BASELINE = ROOT / 'tools/modern_reference_history_baseline.json'
ASSETS = ROOT / 'app/src/main/assets'
REPOSITORY = 'app/src/main/java/com/example/spatialhistory/data/HistoryRepository.kt'
HOME = 'app/src/main/java/com/example/spatialhistory/content/HomePage.kt'
PROTECTED_FUNCTIONS = {
    REPOSITORY: ['private fun parseTerritoryFrameRefs(', 'private fun parseTerritoryPolityBindings(',
                 'private fun parseTerritoryFrame(', 'private fun extractPolygonRings(',
                 'private fun extractLines(', 'private fun samplePoints('],
    HOME: ['private fun List<MapRegion>.toMapBounds(', 'private fun MapBounds.toViewport(',
           'private fun MapBounds.projectToScreen(', 'private fun MapBounds.focusCamera(',
           'private fun MapRegion.labelPoint(', 'private fun WorldMapRegion.labelPoint(',
           'fun drawWorldRegionSet('],
}


def digest(data):
    return hashlib.sha256(data).hexdigest()


def function_text(text, anchor):
    start = text.index(anchor)
    opening = text.index('{', start)
    depth = 0
    for index in range(opening, len(text)):
        if text[index] == '{':
            depth += 1
        elif text[index] == '}':
            depth -= 1
            if depth == 0:
                return text[start:index + 1]
    raise AssertionError(f'Unclosed function {anchor}')


def history_files():
    files = list((ASSETS / 'historical_territories_researched').glob('*.geojson'))
    files += list((ASSETS / 'timeline_outlines').glob('*.geojson'))
    files += [ASSETS / name for name in ['historical_territories_researched_index.json',
              'territory_polity_bindings.json', 'events_full.json', 'polities_full.json',
              'territorial_presence_periods.json']]
    return sorted(files)


def record_baseline():
    assert not BASELINE.exists(), 'Historical baseline is immutable; do not overwrite it'
    blocks = {}
    for file, anchors in PROTECTED_FUNCTIONS.items():
        original = subprocess.check_output(['git', 'show', f'HEAD:{file}'], cwd=ROOT).decode()
        blocks[file] = {anchor: digest(function_text(original, anchor).encode()) for anchor in anchors}
    result = {
        'revision': subprocess.check_output(['git', 'rev-parse', 'HEAD'], cwd=ROOT).decode().strip(),
        'files': {str(path.relative_to(ROOT)): digest(path.read_bytes()) for path in history_files()},
        'sourceBlocks': blocks,
    }
    BASELINE.write_text(json.dumps(result, ensure_ascii=False, indent=2) + '\n')


def validate():
    expected, report = build()
    for output in OUTPUTS:
        assert output.read_text() == expected, f'Stale output: {output}'
    data = json.loads(expected)
    features = data['features']
    provinces = [f for f in features if f['properties']['kind'] == 'province']
    countries = [f for f in features if f['properties']['kind'] == 'country']
    assert len(provinces) == 34
    source_provinces = {f['properties']['gb']: f for f in json.loads(NEW_SOURCE.read_text())['features']
                        if f['geometry']['type'] in ('Polygon', 'MultiPolygon')}
    china = unary_union([shape(f['geometry']) for f in provinces])
    for f in provinces:
        assert f['geometry'] == source_provinces[f['properties']['code']]['geometry'], 'China source geometry changed'
    for f in countries:
        assert f['properties']['code'] not in CHINA_CODES
        assert shape(f['geometry']).intersection(china).area < 1e-10
        assert shape(f['geometry']).is_valid
    india = shape(next(f['geometry'] for f in countries if f['properties']['code'] == 'IND'))
    assert china.covers(Point(94, 28)) and not india.covers(Point(94, 28))
    assert data['viewportBounds'] == legacy_viewport()
    for f in provinces + countries:
        assert shape(f['geometry']).covers(Point(*f['properties']['labelPoint']))
    source_lines = [f for f in json.loads(NEW_SOURCE.read_text())['features'] if f['geometry']['type'] == 'MultiLineString']
    auxiliary = next(f for f in features if f['properties']['kind'] == 'auxiliary-boundaries')
    assert auxiliary['geometry']['coordinates'] == [line for f in source_lines for line in f['geometry']['coordinates']]
    for kind in ['country-boundaries', 'province-boundaries']:
        f = next(f for f in features if f['properties']['kind'] == kind)
        seen = set()
        for line in f['geometry']['coordinates']:
            for a, b in zip(line, line[1:]):
                edge = tuple(sorted((tuple(a), tuple(b))))
                assert edge not in seen, f'Duplicate {kind} edge'
                seen.add(edge)
    baseline = json.loads(BASELINE.read_text())
    assert set(baseline['files']) == {str(f.relative_to(ROOT)) for f in history_files()}
    for file, sha in baseline['files'].items():
        assert digest((ROOT / file).read_bytes()) == sha, f'Historical asset changed: {file}'
    for file, blocks in baseline['sourceBlocks'].items():
        current = (ROOT / file).read_text()
        for anchor, sha in blocks.items():
            assert digest(function_text(current, anchor).encode()) == sha, f'Historical code changed: {anchor}'
    repo = (ROOT / REPOSITORY).read_text()
    parser = (ROOT / 'app/src/main/java/com/example/spatialhistory/data/ModernBaseMapParser.kt').read_text()
    drawing = (ROOT / 'app/src/main/java/com/example/spatialhistory/content/ModernBaseMapPaths.kt').read_text()
    assert 'baseMap = ModernBaseMapParser.parse(readObject("basemap/modern_reference.geojson"))' in repo
    assert 'samplePoints' not in parser and 'extractPolygonRings' not in parser
    assert 'PathFillType.EvenOdd' in drawing and '(rings + holes)' in drawing
    report['unchangedHistoricalAssets'] = len(baseline['files'])
    report['protectedHistoricalFunctions'] = sum(len(v) for v in baseline['sourceBlocks'].values())
    report['result'] = 'PASS'
    print(json.dumps(report, ensure_ascii=False))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--record-baseline', action='store_true')
    args = parser.parse_args()
    if args.record_baseline:
        record_baseline()
    else:
        validate()
