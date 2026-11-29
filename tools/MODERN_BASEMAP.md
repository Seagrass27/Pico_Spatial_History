# Modern Reference Basemap

This layer is a geographic reference only, not a historical territorial source.

- China: user-provided `assets/basemap/中国_省.geojson` downloaded from
  <https://cloudcenter.tianditu.gov.cn/administrativeDivision>. Source declares
  CGCS2000 / EPSG:4490; 34 province polygons and eight auxiliary line features.
- Foreign reference areas: the existing Natural Earth 50m country download
  (`app/src/main/assets/basemap/ne_50m_admin_0_countries.geojson`), CRS84 / WGS84.
  Its imported release version is not recorded. Remove CHN, TWN, HKG, MAC from
  the foreign layer. Subtract the new China polygon union from other modern
  countries, never the reverse. Old-China-only gaps remain unassigned.
- Preserve every China source coordinate, island, interior ring, and auxiliary
  line segment. Do not sample vertices. Shared modern boundary networks are
  noded and drawn once. Source longitude/latitude values are retained for this
  small-scale visual reference; no survey-grade datum equivalence is claimed.
- The new parser and cached drawing paths are modern-only. Do not modify
  `samplePoints`, `extractPolygonRings`, historical render loops or historical
  GeoJSON to accommodate a modern map. The legacy sampled modern bounds are
  recorded as a camera reference so expanded-map framing does not change.
- Download provenance is not redistribution permission. Confirm authorization
  for APK distribution and especially public repository publication separately.
  This change is not a certificate of public-map approval.

Rebuild with Python 3 and Shapely 2:

```sh
python3 tools/build_modern_reference_basemap.py --write
python3 tools/validate_modern_reference_basemap.py
```

Without `--write`, the builder checks reproducibility without writing assets.
The historical guard records 505 event map files, 20 timeline outlines, five
linked data files, and the historical extractor/projection function hashes.
Do not regenerate its baseline to conceal a changed historical asset.
