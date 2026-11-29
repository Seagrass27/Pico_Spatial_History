# 中国历史大事纪

基于 PICO Spatial SDK 的中国历史空间应用。通过可拖动的朝代时间轴、事件前后疆域地图，以及政权、人物和统治者资料，浏览秦至清的重要历史进程。

## 特色

- 空间化时间轴，支持选择朝代并进入事件视图。
- 按事件时间展示中国与世界历史政权地图，支持前后状态切换。
- 涉事政权、历史人物和有效统治任期相互关联。
- 大地图支持政权图例定位与高亮；朝代视图支持显示或隐藏底板。
- 现代参考底图采用提供的天地图中国省级数据，邻国重叠部分按该中国范围裁切；不用于裁切或重建历史政权。
- 桌面图标使用同源中国主图，支持 PICO 原生分层浮起效果，不显示独立的南海附图。

## 构建

项目使用 Kotlin、SpatialUI、PICO Spatial SDK 0.13.3 和 Android SDK 35，面向具备相应空间运行环境的 PICO 设备。建议使用 Android Studio 自带的 JDK 17 或更新兼容版本。

使用 Android Studio 打开项目并设置本机 Android SDK 路径，或设置 `JAVA_HOME` 和 `ANDROID_HOME` 后执行：

```bash
./gradlew assembleDebug
```

Debug APK 输出到 `app/build/outputs/apk/debug/`。

```bash
./gradlew assembleRelease
```

Release 构建输出未签名 APK，需用自己的 keystore 签名。仓库不包含作者的 keystore、签名密码或 APK 安装包。

## 历史数据与地图

运行时数据位于 `app/src/main/assets/`：

| 文件或目录 | 用途 |
| --- | --- |
| `timeline.json` | 朝代与历史时期时间轴 |
| `events_full.json` | 事件详情、人物关系与地图视图 |
| `figures_full.json` | 人物资料 |
| `polities_full.json` | 规范政权与统一简介 |
| `rulerships_full.json` | 时间化统治者任期 |
| `historical_territories_researched/` | 505 个事件地图帧 |
| `territory_polity_bindings.json` | 地图要素与政权绑定 |
| `timeline_outlines/` | 从事件地图派生的首页轮廓 |
| `basemap/modern_reference.geojson` | 独立的现代国家、省份及边界参考层 |

本发布快照包含 447 条事件、155 个政权及 369 条统治任期。主要地图几何来自 Cliopatria v0.1.3，部分交替期或短期主体采用有史料依据的重建与推断。每帧保留来源及处理元数据；推断边界具有历史不确定性。来源及第三方资料见 [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md)。

## 数据校验与地图工具

```bash
python3 tools/validate_history_relations.py
```

安装 Shapely 后，可校验现代底图裁切、生成结果与历史资源不变性：

```bash
python3 tools/validate_modern_reference_basemap.py
```

现代底图来源与重建方法见 [tools/MODERN_BASEMAP.md](tools/MODERN_BASEMAP.md)。图标源素材与处理记录在 `assets/app_icon/`；`tools/build_app_icon.mjs` 和 `tools/validate_app_icon.mjs` 保留图标生成及像素、分层、SDF 校验流程。Android 构建直接使用已生成资源，不依赖这些处理工具。

`tools/` 还保留地图构建、历史覆盖及连续性审计工具。部分早期迁移脚本依赖原作者本机路径、外部源数据或旧版数据，仅作为开发记录；使用前需阅读脚本及 `AGENTS.md`。

为了避开单文件上传上限，原始地图汇总 JSON 以无损 gzip 形式放在 `tools/data/territories_gpt_compact.json.gz`。应用运行和 Android 构建直接读取各 GeoJSON 帧，不需要解压它。需要使用依赖该汇总文件的历史工具时，可执行：

```bash
gzip -dc tools/data/territories_gpt_compact.json.gz > app/src/main/assets/territories_gpt_compact.json
```

解压后的文件已被 Git 忽略；构建 APK 前可将它移到 assets 目录以外，避免重复打包。

## 发布快照

本仓库基于已提交版本的当前源码快照建立。`PUBLICATION_MANIFEST.json` 记录原始提交、被排除的本地参考文件、清理的 CHGIS 辅助字段，以及压缩汇总数据的校验值。旧本地 Git 历史、CHGIS 本地参考资料、签名文件和构建输出均未上传。

应用代码未另行授予开源许可证；第三方数据与依赖保留各自的授权条件，公开仓库不改变这些条件。
