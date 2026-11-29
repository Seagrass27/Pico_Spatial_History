# 第三方资料与来源

## Cliopatria

地图主要来源为 Seshat Global History Databank 的 Cliopatria v0.1.3。项目保留的来源记录标注授权为 CC BY 4.0。

- 项目及作者信息：https://github.com/Seshat-Global-History-Databank/cliopatria
- 固定版本记录：https://doi.org/10.5281/zenodo.14714684
- 论文：https://doi.org/10.1038/s41597-025-04516-9
- 授权说明：https://creativecommons.org/licenses/by/4.0/

本应用进行了事件年份筛选、中文名称整理、政权绑定、几何合并/修复/裁剪及部分史料约束重建。这些修改由本项目完成，不代表上游认可或提供相同的历史判断。详细依据保留在地图 feature 属性、状态合同及 `historical_territories_researched_evidence.json` 中。

## Natural Earth

`app/src/main/assets/basemap/ne_*.geojson` 为 Natural Earth 地理底图的整理版本。Natural Earth 官方将其地图数据置于公有领域。

- 项目：https://www.naturalearthdata.com/
- 来源与使用条件：https://www.naturalearthdata.com/about/terms-of-use/
- 署名：Made with Natural Earth。

## 天地图现代中国参考层

`assets/basemap/中国_省.geojson` 是项目维护者提供、从天地图“行政区划可视化”下载的中国省级数据，声明坐标基准为 CGCS2000 / EPSG:4490。该数据用于独立的现代参考底图及图标，不改动历史政权几何。

- 下载入口：https://cloudcenter.tianditu.gov.cn/administrativeDivision
- 派生资源：`basemap/modern_reference.geojson`、图标中的中国主图。
- 处理：保留中国源轮廓、岛屿及辅助线，对现代 Natural Earth 国外参考区域减去新中国范围，合并共用边界描边；图标另作投影与版式处理。
- 2026-11-29，项目维护者确认允许将所提供原始省界、派生底图及图标随本次公开仓库分发。这不是对第三方资料授予新的通用许可证；其他用途仍需核对来源方条款。

## 早期历史底图与参考资源

部分早期朝代 GeoJSON 文件的 metadata 标注来源为 A. Ourednik 及贡献者的 historical-basemaps，并记录 CC BY-SA 4.0。已保留这些原始来源说明；上游代码、数据及其组成资料的授权应按对应版本分别核对，不应将其一概视为本应用代码的许可证。

- 上游项目：https://github.com/aourednik/historical-basemaps
- 原始来源、参考年份与处理说明位于各文件的 metadata 中。

## 史实文本与审校依据

事件、人物和政权简介由项目基于正史、编年史及公开权威资料整理，具体覆盖参考见 `tools/historical_event_coverage_manifest.json` 和 `tools/historical_event_coverage_extension.json`。地图推断依据保留在相应事件合同和 feature 元数据中。

CHGIS 曾作为本地交叉核验参考。公开发布副本排除了其专用几何文件、旧区域索引及政权记录中的辅助属性，不发布该资料的本地副本。

## 代码依赖与视觉素材

PICO Spatial SDK、AndroidX、Kotlin、Gradle 等依赖由构建时下载，并适用各自授权。应用图标来自项目作者提供的原始图像，仓库保留原图与处理后的图标资源。

本说明用于来源标注，不授予第三方材料或应用自有代码额外的使用权。
