# 中国历史事件地图：全量疆域重建交接

更新：2026-07-29

适用项目：`/Users/suntieyang/AndroidStudioProjects/Spatial_History_App`，分支 `main`。

本文是给**没有任何对话上下文的新 agent**的工作说明。它取代旧的局部修图路线；仅就“全量事件疆域图重建”而言，优先级高于旧 handoff 和旧地图迁移脚本。旧文件 `/Users/suntieyang/Downloads/HISTORY_MAP_HANDOFF.md` 仍应保留，作为早期事实层与时间线材料的历史记录，不得覆盖或删除。

## 0. 当前结论：不要在现有事件地图上继续打补丁

本项目曾多次在已有 GeoJSON 上为新增事件追加局部图层、使用后期模板、或删掉失败政权而不做完整交接。即使单项关系、图例或拓扑检查通过，仍会产生史实错误和时间不连续。因此新任务不是“修几个问题帧”，而是：

> 以当前事件、人物、政权、统治权数据为事实需求，重新构造秦至清全部事件所需的、按时间状态连续的完整中国—世界政治地图；只有新状态链全量通过后，才替换运行时地图资产。

现有运行时地图文件是一个**可运行但历史上不可信的中间基线**。它们只能用于诊断、比较、提取可再核查的原始来源信息；不能因为已有几何或元数据就默认正确，更不能在其上追加补丁来完成新任务。

## 1. 用户目标与不可协商的产品决定

### 1.1 最终交付

应用覆盖秦至清及同一时期与中国史直接相关的并行政权、地方势力和世界政权。每条重要事件应具备：

- 正确时间、同年顺序和主朝代时间轴归属；
- 正确的人物、涉事政权、事件时点统治者/领导者关系；
- 与事件时点相符的完整地图；
- 对征服、割让、建国、亡国、分裂、合并等疆域变化，提供事件前、事件后两张独立状态图；
- 中国/世界图层归属正确，政权图例可点击并定位到唯一地图区域。

### 1.2 主朝代不是唯一政权归属

朝代详情页和首页 timeline 以事件时点的“主朝代”作为视觉时间主轴，目的是保持轴线和分隔线稳定。并行政权**不得**改变主朝代段或分隔线；真实政治主体由 `polityRelations`、事件参与者与地图表达。

### 1.3 关系模型已经确定

- `rulerships_full.json` 是唯一的、时间化的统治权表。皇帝只是 `authorityType: emperor` 的 ruler；不要恢复或重新引入 `emperors_full.json`。
- 同一历史人物可同时有 figure 与 ruler 资料；事件通过 `participants[].rulerTermId` 指向精确任期。
- 同一事件中，关键统治者不要在“人物”和“统治者”卡重复展示同一身份。
- `polityRelations` 用 `primary/opponent/ally/subject/target/context`；这是地图和涉事政权卡的政治语义，不可用主朝代标签替代。

### 1.4 UI 约束

此任务只重建数据和地图，不得随意改动整体 UI、timeline 尺寸或空间布局。既定可视基准为 `1200dp × 720dp` 满视野。地图图例、卡片和点击定位必须继续工作；政权说明不得出现构建注释、字段说明或 TODO。

## 2. 当前可作为需求基线的数据

以下运行时文件是新地图必须服务的对象。关系和事件本身也应继续接受史实审校，但不要因为地图重建而丢失已建立的 ID 关系。

| 文件 | 用途 |
|---|---|
| `app/src/main/assets/events_full.json` | 446 条事件；`year`、`sequenceInYear`、`timelinePeriodId`、`mapViews`、`polityRelations`、`participants`。 |
| `app/src/main/assets/figures_full.json` | 人物资料。 |
| `app/src/main/assets/polities_full.json` | 153 个规范政权/势力的身份、时段、名称与说明。 |
| `app/src/main/assets/rulerships_full.json` | 367 条统治权任期。 |
| `app/src/main/assets/territory_polity_bindings.json` | 当前 `frameId + featureId -> polityId` 绑定；结构可保留，但内容会随重建替换。 |
| `app/src/main/assets/territorial_presence_periods.json` | 已证实持续存在的政权在事件图中的最低表示要求。 |
| `app/src/main/assets/historical_territories_researched_index.json` | 当前帧索引；不可把其中现有“正确性”当作证明。 |
| `app/src/main/assets/historical_territories_researched/*.geojson` | 当前运行时帧，属于被替换对象。 |

当前关系基线检查结果（重建开始前应重新跑）：`446 events, 153 polities, 367 ruler terms, 446 fully linked events, 748 ruler-linked participants, 1364 bindings, 505 frames`。

重大事件覆盖基线已经按史料目录审阅；当前 16 个范围均通过最低清单审计。相关文件：

- `tools/historical_event_coverage_manifest.json`
- `tools/historical_event_coverage_extension.json`
- `tools/audit_historical_event_coverage.py`

这只是“重大事件最低集合”，不是地图正确性的证明，也不替代继续搜索史料。新 agent 可以并且应当继续使用可靠来源检索遗漏事件、修正日期和事件关系；任何新增/修正都必须同时进入关系、统治权和地图状态链。

## 3. 事实来源、可使用资料与边界

### 3.1 可用来源

1. **Cliopatria v0.1.3**：原始全局政权几何、名称和有效期。历史工作中本地输入曾位于：
   `/private/tmp/cliopatria-source/cliopatria_polities_only.geojson`。
   其用途是可再分发的原始多边形事实层，不是对每一个中国短期政权或事件交接的充分证明。
2. **正史/编年史目录**：现有覆盖 manifest 中含《史记》《汉书》《后汉书》《三国志》《晋书》《魏书》《宋书》《隋书》《旧唐书》《新唐书》《旧五代史》《辽史》《宋史》《金史》《元史》《明史》《清史稿》《资治通鉴》等 CText 入口。
3. **可靠历史地图、学术资料和可公开核查资料**：允许通过网络检索补足短期政权、战争结果、控制范围和地理锚点；应优先一手史料、权威学术数据库、大学/博物馆/可靠地图集说明。
4. **CHGIS**：仅允许作为本地交叉核验/信息参照，绝不能把 CHGIS 几何、属性或其受限数据复制进运行时 GeoJSON，也不得把它写作运行时数据来源。

### 3.2 证据与推断规则

- 正式国家/稳定政权：优先使用来源原生多边形或有明确史料支持的细粒度边界。
- 来源缺少短期政权或事件更替年时，允许“史料约束疆域推断”，但必须明确是推断，不能伪装为精确国界。
- 每个推断 feature 至少应记录：`sourceComponents`、可公开核查的 `inferenceEvidence`、`inferenceMethodZh`、`inferenceConfidence`（low/medium）、`geographicalAnchorZh`、`representationLabelZh`（必须含“推断”“非精确国界”）。
- 禁止首都缓冲、轴对齐矩形、任意包络框、仅为显示方便的极小块或局部 overlay 来充当疆域。
- “中国地图语境”不是现代主权主张。`historicalContext: china` 指本应用的中国史政治图范围；真正的外国政权使用 `world`。

## 4. 新地图应采用的状态链架构

### 4.1 先建状态，后挂事件

不要为每个事件独立拿一个最近年份图，也不要先做 300 多张孤立地图后再补关系。应建立按 `(year, sequenceInYear)` 排序的**政治状态链**：

1. 每个状态是完整中国—世界政治图，含该时点全部可表示的相关政权。
2. 每个状态有唯一 `stateId/frameId`、精确时间点、前一状态和后一状态引用。
3. 领土变化事件引用明确的 `beforeState` 与 `afterState`；默认图必须是 `afterState`。
4. 非疆域事件引用该事件时点的一个状态；若复用前/后状态，须有 `reuseEvidence={status:'verified-unchanged', basisZh:...}`，且不得隐瞒其间发生的状态变化。
5. 每一状态变更必须有事件或显式的“时间线间史实变化”记录；不得让政权在无依据时突然扩大、缩小、消失或重新出现。

建议先在一个新的 staging 目录、索引和绑定文件中重建，例如 `map_rebuild_v2_staging/`；所有状态链和全量 QA 通过后，再一次性替换 `historical_territories_researched/`、索引、绑定和事件 `mapViews`。不要边改运行时帧边把新旧体系混在一起。

### 4.2 每张状态图必须是完整图

每次重建都从该时点的事实层重新组装完整中国和世界图层，而不是在旧 GeoJSON 上加/删一块：

- 保留当年仍存在、与中国史地图范围相关的其他政权；它们未必都是该事件的直接关系对象。
- 同一状态中，中国语境的可比政治区域不得有正面积重叠；不得用裁剪掩盖本应不存在的政治共存。
- 同一规范政权在同一状态中只能有一个规范地图实体、一个 canonical binding 和一个用户可见标签。若其区域由多个证据组件组成，应先融合/dissolve 成一个实体，而不是同时显示“孙吴势力”和“孙权江东势力”或“源图层 + 新得地区补丁”。
- 未绑定的背景政权可以存在，但不得与事件关系主体或持续存在主体表示同一历史实体；这类 alias/重复实体必须被识别和合并。

### 4.3 领土交接需要可检验的“变化域”

仅比较总面积不够。每个 `requires-before-after` 事件需有显式状态合同，至少包含：

- 哪些 `polityId` 终结、获得、失去、改名或持续；
- 被终结政权由哪些承接者覆盖，以及最低覆盖比例；
- 同一前后帧中允许的并发变化及其事件依据；
- 前图早于事件年份时的持续证据；
- **预期变化域**：依据史料/历史地理定义的、可复核的实际变化区域，附地理锚点、证据与置信度。

校验应验证：胜方新增或承接区域覆盖预期变化域；被灭者前图范围不会在后图留下无主空洞；无关变化不在变化域外悄然发生。预期变化域只用于 QA，不应作为运行时局部叠图。

### 4.4 相邻状态连续性

除现有“持续政权是否出现”的检查外，必须新建几何连续性门禁：

- 某状态的 `after` 与下一状态的 `before/default` 对同一持续政权应连续；
- 若范围变化，必须由状态合同、同年顺序或已记录的时间线间变化解释；
- 政权改国号/受禅而未发生疆域变化时，几何应保持连续，只改变规范身份；
- 同一事件中的前后图也须与邻近事件状态相接，避免 219 年后刘备突然扩大、220 年又缩小的跳变。

## 5. 已确认的失败模式：必须避免

### 5.1 典型错误及直接证据

以下不是待讨论的“视觉感受”，而是从当前 GeoJSON 绑定和 Shapely 几何差分确认的错误；它们应成为新 QA 的回归样本。

| 事件 | 当前错误 | 新状态链应保证 |
|---|---|---|
| 前221 秦灭齐 | 齐前图面积约 11.0496，后图被删；秦前后面积约 148.4184，未承接齐地。 | 齐终结，秦后图覆盖齐的稳定控制区，不留空洞。 |
| 前214 秦平岭南 | 前后秦仅有极小变化，变化位置在华北东部而非岭南。 | 前图不提前显示三郡；后图在岭南形成有证据支持的秦控制/郡县状态。 |
| 前127 卫青收复河套 | 汉、匈奴前后几何完全相同。 | 在河套变化域内可见且可量化的控制交接。 |
| 前121 霍去病河西之战 | 前后虽有几何差分，但差分横跨华北/东北，不对应河西走廊。 | 汉的新增与匈奴的退出应落在河西变化域；不得用无关区域变化代替。 |
| 219 吕蒙袭荆州 | 前图刘备是 13.21 的局部推断块；后图突然为 81.44 的后期蜀汉模板。后图又同时有未绑定的完整“孙吴势力”源层和 3.62 的荆州补丁。 | 同一 219 状态链中，刘备失去荆州而保有益州/汉中；孙吴作为一个唯一实体表示江东加新得荆州；前后及 220 相邻状态连续。 |
| 280 晋灭吴 | 前后无有效政治交接，且同年非疆域事件曾复用含吴旧图。 | 吴在后状态终结，晋承接；同年序列明确。 |
| 630 唐灭东突厥 | 东突厥被放在 `world`，后图删除后唐未正确呈现其历史上的控制/羁縻性质。 | 作为中国史边疆事件主体归入 `china`；后状态说明并准确表达直接/羁縻/非精确范围。 |

### 5.2 绝对禁止的实现方式

- 在旧事件 GeoJSON 上添加小 polygon、首都附近块、矩形或“战区”来代表政权疆域；
- 仅删掉失败政权 feature，却不将其区域按史实交接给承接者或明确无稳定承接；
- 用后期政权（如 221 年蜀汉）的完整模板回填早期事件，而不标注/证明该时点控制范围；
- 复用相邻年份图而不记录其政治状态为何持续；
- 以 `sourceName` 直接当作规范政权身份；来源几何可能被后继政权暂时复用，必须通过 canonical identity registry 判定；
- 以“所有中国区域面积并集不同”作为征服成功证据。征服可能保持总面积不变，必须按政权归属比较；
- 为了使 validator 通过，把实际疆域变化事件错误标为 `no-territorial-change`；
- 修改 UI 比例、主朝代时间线或关系语义来迁就错误地图。

## 6. 现有工具的状态与使用限制

### 6.1 可保留/复用的需求与验证工具

- `tools/history_completion_contract.json`：完整产品和历史约束，必须阅读。
- `tools/validate_history_relations.py`：跨文件关系/ID 完整性。
- `tools/audit_historical_event_coverage.py`：重大事件最低基线审计。
- `tools/audit_event_polity_map_coverage.py`：直接政治关系是否在声明图中得到绑定表示。
- `tools/validate_territorial_continuity.py`：持续存在最低表示；它**不**检查几何连续性，需扩展或新建 validator。
- `tools/validate_historical_map_truth.py`：生命周期、时间、拓扑、矩形和推断元数据检查；现有版本还不足以验证变化域。
- `tools/validate_map_presentation.py`：图例/focus/canonical binding；需增加“同一 canonical polity 不得有未绑定 alias 重复图层”。
- `tools/audit_map_state_contract.py`、`tools/map_state_validation_contract.json`：本轮新增的按 canonical polity 检查状态合同工具；它正确揭露了秦灭齐等问题，但现有 113 条事件尚未完成合同。
- `tools/generate_full_map_remediation_ledger.py` 与 `tools/run_full_history_completion_audit.py`：生成全量问题队列/总门禁报告。

### 6.2 不能直接运行的旧迁移/重建工具

以下工具或其输出属于旧路线的证据，不能作为新地图的生成基础：

- `tools/rebuild_completed_scope_maps.py`：已被拒绝，曾产生低精度矩形和错误生命周期；严禁运行。
- `tools/complete_chuhan_han_sanguo.py`、`tools/curate_late_han_actor_maps.py` 及 `tools/curated_actor_overlay_specs.json`：含旧 actor overlay 思路；不得运行或复制其局部几何。
- 所有以 `curated-event-actor-overlay`、`attested-regional-control-reconstruction`、`historical-transition-generalization` 为结果的现存帧，不能直接承认为正确状态。
- `tools/build_transition_event_frame.py`、`tools/generate_event_year_frame.py`、`tools/map_fact_builder.py` 可作为代码参考，但必须先审计、重构为新状态链生成器。尤其 `map_fact_builder.py` 含历史硬编码路径和旧分类假设；不得盲跑。
- 名称中含 `complete_*`、`migrate_*`、`repair_*`、`refresh_*` 的旧脚本多数是一次性、局部或依赖旧帧的迁移；未经逐行审计不得运行。

### 6.3 当前失败基线（不是完成状态）

最近全量审计约有 5/10 门禁通过；当前债务至少包括：

- 113 个领土变化事件缺少完成的状态合同；
- 75 个事件的前图早于事件年但没有“状态持续未变”证据；
- 已写入秦状态合同后揭露 6 个真实状态/几何错误；
- 39 组动态来源身份尚未在 `tools/source_identity_registry.json` 中完成史实分类；
- 9 个持续存在政权在应出现的事件地图中缺失；
- 4 个事件缺少正确的 `territoryChange` 分类；
- 81 个图例/呈现错误，主要是旧局部 overlay；
- 全量修复账本中 157/446 事件被至少一个当前规则命中。

这些数字用于优先审计，不应通过删除 validator、降低阈值或写泛化白名单来消除。

## 7. 已成功的经验：应保留

1. 事件—人物—政权—ruler 时间关系层已经统一，且跨文件 ID 检查可靠。
2. 重大事件最小基线采用正史/编年史目录审计，比单纯按事件数量估计覆盖度可靠。
3. `territorial_presence_periods.json` 将“政权身份”与“必须持续出现在地图的阶段”分离，能防止刘备等政权只在相关事件中出现、在无关事件中消失。
4. canonical `frameId + featureId -> polityId` 绑定和地图 focus 交互是正确产品方向，应继续保留；新生成器需要一次性产出 binding，而不是事后手工补。
5. 地图中 `china/world` 分类应是统一的来源政策。已确认南越、闽越、北匈奴、突厥汗国、东/西突厥、四卫拉特在本产品相关事件中使用 `china` 语境；`tools/map_historical_context_policy.json` 可作初始政策，但仍要整体审校。
6. 每次大迁移前做完整备份是必要的。`backups/` 约 3.4GB，故保留本地且被 `.gitignore` 排除；不要删除。

## 8. 推荐执行顺序

1. 阅读：根目录 `AGENTS.md`、本文、`tools/history_completion_contract.json`、两份 event coverage manifest。
2. 不修改运行时地图，先创建新的本地备份和 v2 staging 目录。
3. 审计当前事件数据，建立可版本化的“状态—事件—证据”清单；每一条 territorial event 写明前后主体、承接关系、变化域和来源。
4. 先构造全局 source/canonical identity registry 和统一 `china/world` 规则，再生成任何地图。
5. 按时间排序生成状态链；可按连续史段实施和验证，但同一史段不得把旧/新状态图混用。推荐先完成一条端到端样板链（例如秦统一至秦亡），验证生成器和 QA，再扩展至全部朝代。
6. 每生成一个状态，立即检查来源时效、身份唯一性、推断披露、零正面积重叠、图例 binding。
7. 每生成一个领土事件前后对，立即检查承接覆盖、预期变化域、无关变化、相邻状态连续性。
8. 全部状态链完成后，一次性更新 runtime assets、索引、binding、事件 `mapViews`；再跑全量门禁、构建 APK、在设备/模拟器抽样检查。

## 9. 必须通过的验收门禁

完成时至少应有以下自动化门禁全部通过，并保留可复跑报告：

1. 重大事件基线；
2. 事件—人物—政权—统治权关系；
3. 政权生命周期、国号/继承和同年顺序；
4. 事件地图时点和受控复用证据；
5. 领土事件的前后状态、承接覆盖、预期变化域和无关变化检查；
6. canonical 政权身份唯一性，禁止 source alias 重复显示；
7. `china/world` 语境；
8. 零正面积重叠、有效几何、无矩形/首都补丁；
9. 持续存在和相邻状态几何连续性；
10. 图例、focus、卡片名称与可点击定位；
11. 手工视觉抽样：至少覆盖秦灭齐、岭南、河套、河西、楚汉、208–220、晋灭吴、南北朝交接、唐突厥、宋辽金元、明清转换；
12. `./gradlew assembleDebug`、单元测试以及设备/模拟器启动无崩溃。

## 10. 环境与常用命令

- Android 项目：`/Users/suntieyang/AndroidStudioProjects/Spatial_History_App`
- GeoPython：`/private/tmp/geoenv/bin/python`（含 Shapely）
- Android JBR：`/Users/suntieyang/Applications/Android Studio.app/Contents/jbr/Contents/Home`
- Android SDK：`/Users/suntieyang/Library/Android/sdk`

示例：

```bash
/private/tmp/geoenv/bin/python tools/validate_history_relations.py
/private/tmp/geoenv/bin/python tools/audit_historical_event_coverage.py --strict --require-all-dynasties
/private/tmp/geoenv/bin/python tools/run_full_history_completion_audit.py --print-failures
JAVA_HOME='/Users/suntieyang/Applications/Android Studio.app/Contents/jbr/Contents/Home' \
ANDROID_HOME=/Users/suntieyang/Library/Android/sdk ./gradlew assembleDebug
```

## 11. Git、备份与交付纪律

- 本文所在提交是“重建前可运行基线”，不是历史地图验收提交。
- `backups/` 和 `artifacts/` 被故意保留在本机、排除在 Git 之外；其中含多个完整回退点和诊断截图。不要删除、清理或把它们当作新地图来源。
- 任何批量替换前都新增命名清楚的备份目录；先 dry-run、审阅样本和全量 QA，再写入 runtime assets。
- 新 agent 不得声称任何朝代或全量地图“完成”，除非上述全部门禁通过；单个数据结构 validator 通过不等于历史正确。

## 12. 交接时的首要任务

首要任务不是修复现有齐、岭南、河西或荆州单帧，而是设计并落地新的 staging 状态链生成器与其 QA；随后以同一链路重建所有地图。已有问题账本和本文中的典型错误必须作为新生成器的回归用例。

