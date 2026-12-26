# QuestRadar


## 免费声明 / Free & Anti-Resale Notice

> 本 mod **免费分享，禁止倒卖**！如果你是通过付费购买的，说明你被倒卖了——请立即申请退款并向平台举报。
> **作者 / Author：elongou**
>
> This is a **FREE** fan-made mod by **elongou**. **NOT FOR SALE.** If you paid for it, you were scammed — please request a refund and report the seller.

实时显示「哪些地图有哪些任务可以接/正在进行」的只读任务雷达 mod（《逸剑风云决》/ Wandering Sword）。

## 已知限制与免责声明（请务必阅读）

- 游戏内容量非常大，本 mod 的支线数据**无法做到 100% 准确、100% 覆盖**，它只是尽可能给你提示、帮你查漏补缺，不能保证每条支线 / 每个触发条件都显示正确，请以游戏内实际任务状态为准。
- 本 mod 是我在游戏流程中途加入开发的，前期部分剧情没有测试到位，可能存在漏报、误报或显示不准确的情况。
- 如果发现遗漏、误报或错误，欢迎留言反馈（带上支线名和截图更好），我会尽量在后续版本修正。

## 功能

- 每 2 秒读取一次支线数据，按地图汇总显示在桌面悬浮窗
- 悬浮窗顶部有 **「可接」/「进行中」两个 Tab**，点击切换；两个 Tab 展示方式完全相同（地图分组、当前/最近地图置顶、折叠展开、来源颜色、数量统计），只是数据源不同
- 可接：根任务与对话步骤均未开始的支线（含仅差好感度门槛的支线）
- 进行中：根任务 step 1..3 的支线（含无 NPC 对话步骤的事件型），名字显示为 `支线名 · 当前步骤名`（如 `雷家村 · 回雷家村找冷无情`）
- 悬浮窗默认尺寸 320×300，可自由缩放；尺寸和位置保存在 `overlay_layout.txt`，下次启动自动恢复
- 地图列表可上下滚动；地图分组可点击折叠/展开，支持「全部展开/折叠」（每个 Tab 各自记忆展开状态）
- 悬浮窗随游戏自动启动，游戏退出后自动关闭；在主菜单时显示「等待进入游戏存档...」
- 当前所在地图的支线固定在窗口上方置顶框；换地图只更新置顶框，下方列表不跳动
- 在世界地图时，只从**当前视图中有支线的地图**中按角色世界坐标找最近的一个，置顶框显示「最近地图：XXX（世界地图）」；室内子地图和无支线的地点不参与计算
- 只读：不修改任何游戏对象，不写存档

## 安装

1. 将整个 `QuestRadar` 文件夹放入：
   `Wandering_Sword/Binaries/Win64/ue4ss/Mods/`
2. 启动游戏即可（`enabled.txt` 已包含，无需改 `mods.txt`）

依赖：UE4SS（与 ChestRadar 相同）。

## 显示说明

- 顶部 Tab：`可接 {N}` 与 `进行中 {M}`，当前选中的 Tab 高亮；点击切换，标题栏、置顶框、列表、底栏地图数与「全部展开/折叠」状态随之切换
- 标题栏下方有 **`☐ 显示未达前置 (数量)`** 筛选项：未满足前置条件的任务默认不显示；勾选后会在「可接」列表中连同可接任务一起展开显示（灰色文字），并在任务名后标明能解析出的未满足条件，例如 `暗中交易（汤统30） [完成「前往凤凰洞采集硫磺，交给汤统」 + 汤统好感≥30]`；没有可核验条件的重复制门派日常显示 `日常轮换条件` 并默认隐藏
- **`☐ 鼠标穿透`**：勾选后悬浮窗不拦截鼠标，点击/滚轮会直接传给下面的游戏或窗口；此时可用全局快捷键 **`Ctrl+Alt+P`** 关闭穿透（底栏会显示「穿透开 Ctrl+Alt+P 关」提示）。重开悬浮窗时默认关闭穿透
- 打开「显示未达前置」后会启用第二个开关 **`☐ 置顶也显示未达`**：默认关闭时置顶框只显示可接任务；打开后置顶框会在可接任务之后追加当前/最近地图的未达前置任务（灰色并带条件）。关闭主筛选时第二个开关自动复位，置顶框恢复只显示可接任务
- 地图标题显示 `▸ 地图名 (可接数) (未达前置数)`，如 `峋谷关 (2) (6)`；某个地图没有未达前置任务时只显示 `(数量)`；未达前置任务本身默认隐藏，只有勾选筛选后才会列出
- 进行中 Tab 的置顶框只显示进行中任务，不受未达前置开关影响
- 每个地图是一行可点击标题；点击展开显示支线名，再点折叠（可接与进行中的折叠状态互不影响）
- 支线名后标注接取 NPC，例如 `平康麟子（陈麟熙）`；带好感度门槛的支线在括号内带 NPC 名与数值，例如 `武当元启（元启70）`（接取人与好感 NPC 不同时显示 `接取人 · 张三70`）
- 支线来源用颜色区分（底栏有图例）：白色 = NPC 地点表确认，黄色 = 任务描述推断，蓝色 = 任务资源推断；未达前置任务统一为灰色并附条件文本
- 标题栏右侧「全部展开/折叠」可一次切换当前 Tab 的所有地图
- 地图按支线数量从多到少排序；鼠标滚轮上下滚动
- `未知地图`：NPC 地点表、任务描述、地图资源都无线索时才归入此组（当前可接与进行中支线中均无此类）
- 拖动标题栏移动窗口，双击标题栏关闭
- 拖动右下角「↘ 缩放」自由调整窗口大小；缩放/移动后自动保存布局

## 判定口径

- **运行时自动发现**：模组加载后直接读取游戏内存里的 `Quests` DataTable（`/Game/JH/Tables/Quests.Quests`），枚举全部 6437 行，不再依赖离线烘焙的任务清单
- 任务根任务：`OwnerQuestId == 0` 且名称属于任务分类：`【支线】`（202）、`【碧海仙踪】`（16）、`【姑苏灯会】`（5）、`【门派日常】`（30，4 条空名占位行自动跳过）、`【紧急任务】`（3），以及 5 条无前缀的 DLC 岛屿/手札引导任务；共 257 条有名称的任务根（122 条 NPC 对话任务 + 135 条事件触发任务）
- 接取步骤：根任务的直接子行中 `RequestNPCIds` 非空的那一步（对话任务，当前版本共 161 条候选步骤）；另外若根任务自身带 `RequestNPCIds` / `RequestRequirements`（主要是【门派日常】），也自动作为对话接取条目，直接显示根任务前置与地图，不再落入「日常轮换条件 / 特殊触发条件」
- 可接判定（全部由游戏本体判定）：
  1. 根任务 `GetQuestStep == 0`（未开始/未完成）——这样已完成的（step=4）和进行中的（step=1..3）整条支线都会被排除，不会因为对话子步骤被清理读回 0 而误报（拦路打劫类问题）
  2. 子步骤 `GetQuestStep == 0`（当前对话步骤空闲）
  3. `QuestManager:CanRequest(子步骤 id) == true`——直接调用游戏自己的接取条件检查，完整涵盖前置任务（PreQuest/NoQuest）、银两（Money）、道具（Item）、好感度（Friendliness）等全部条件类型，无需再手工解析
- 因此：条件未满足的支线会隐藏，满足后 2 秒内自动出现；靠道具触发的支线（如需要食谱/赤血珊瑚/遗书的「萧家食谱」「失而复得」「遗书」）拿到道具后自动出现；好感度门槛支线（如「武当元启」）好感达标后自动出现；已被 `NoQuest` 永久挡住的（如「沙盘演武」「海商赵伦」「百晓生 - 命中贵人」）不再误报
- **好感度门槛也列入**：读取 `RequestRequirements` 中 `Type=6` 的好感度条件（`Id` = NPC，`Num` = 门槛）。若某条支线仅差好感度（其余 `PreQuest`/`NoQuest` 等条件全部满足、根任务与对话步骤均为 0），也会列出并在名字后标注门槛，例如 `武当元启（元启70）`；好感达标后仍保持该标注
- **事件型支线（通用规则）**：没有 NPC 对话步骤的支线统一由 `Scripts/event_rules.lua` 声明规则（`requires` 全部满足，或 `alternates` 任一组满足），运行时按 `PreQuest`（step 达到指定值，4=完成）/`NoQuest`/`Friendliness`（NPC 好感度，来自安全接口 `NPCManager:GetFriendliness`）/`InTeam`（是否在队，来自 `TeamManager:IsInTeam`）/`Always` 等条件逐项校验，再检查根任务均为 0、`CanRequest` 为真后列入「可接」：
  - 地图触发盒规则自动生成（严格动作语义）：`build_event_rules.py` 扫描 `map_triggers.json`（从游戏 pak 的 `JHTriggerBox` 离线抽取），只接受**真正接取/开启根任务**的触发：动作必须是 `JumpStep#1`（置为进行中）且目标为根或首个占位子步，条件必须是纯 `PreQuest#4` 解锁（不得含 `NoQuest` 守卫/时限窗、`Friendliness`/`TeamMember` 等队伍好感守卫、自身链引用、或 `PreQuest#1` 进行中条件）。`JumpStep#4`（自动完成/跳过占位步，如莲心湖「娄赴召的归宿」旧误报）、`JumpStep#0`（重置/跳过，如「天龙暗桩」）、纯 `NoQuest` 守卫一律拒绝，并打印拒绝原因统计；当前版本游戏内没有符合该语义的触发盒，因此自动触发规则 0 条（原先把 `JumpStep#4` 当可接的 20 余条已全部移入「未达前置」视图显示为「特殊触发条件」）
  - 前置链规则自动合并：`build_event_rules.py` 同时读取 `quest_action_rules.json`（由 `Quests` 表的 `FinishedActions` 离线解析得到：某步骤完成后会启动的任务根），自动生成 `PreQuest 来源步骤=4` 条件规则（当前 10 条，来源步骤必须在 questdb 存在、根任务必须有子步骤即非空根、且不是已由 NPC 对话承接的根任务；空根「莲湖会晤」11942 已被剔除）
  - 无资产触发条件或依靠任务链推进的任务（如「破庙老猿」「周家纠葛 - 复仇」「和璞山庄」「慕艾的考验」、碧海仙踪 DLC 链等）作为同一规则表里的显式数据项维护（`MANUAL`，当前 82 条，含 NPC 好感度/在队规则、背包道具规则、剧情队友链、主线阶段链、DLC/灯会/紧急任务链）；事件任务总覆盖 **92/135**；剩余 43 条为重复制的【门派日常】等无静态条件可核验的任务，实际开放由游戏内轮换控制，为避免误报不推测为可接，仅保留游戏 `CanRequest` 判定的对话型日常及进行中展示；道具类条件通过只读背包快照 `ItemManager.BackpackItems`（`ItemInfoSpec.ItemDefId` / `Num`）校验，例如「插翅虎的来历」需要白虎牌（道具 10360）；接口异常时规则自动隐藏，不影响其余功能
  - **时限/窗口型手工规则**：有截止窗口的规则必须带 `NoQuest` 关闭条件（`NoQuest id#0`=未接、`#1`=未进行、`#4`=未完成，`requires` 内 AND）。注意 `PreQuest X#1` 在 `main.lua` 里是 `st >= 1`，X 完成(4) 也会通过，所以“仅在 X 进行中（1..3 步）”必须写成 **`PreQuest X#1 + NoQuest X#4`**（例：28070 黄金蟹斗 仅 28000 东海明珠进行中有效；12060 公子相邀、12780 诊治裴庆、12935 鬼鹰现踪、13213 程家二爷、17170 禁忌之术、18530 天青台盏、28220 仙猿山 同理）；开始前关闭用 `NoQuest X#0`（12200 绝响难求：`PreQuest 5700#4 + PreQuest 5749#4 + NoQuest 5750#0`，晋升传功弟子开始前有效）；「娄赴召的归宿」`PreQuest 12540#4 + NoQuest 5508#0`（峋谷风云开始前）、「昏鸦」`NoQuest 5424#0`（品剑大会开始前）、「破庙老猿」`NoQuest 28000#1/#4 + NoQuest 28200#1/#4`（见步微月/碧海仙踪开启后关闭，剑法精通≥100 属数值门槛无法自动核验，仅在备注说明）。所有 `PreQuest num<4` 规则必须在 `PREQ_OPEN_PERMANENT` / `PREQ_WINDOW_CROSS_CLOSE` 白名单写明“开启后长期有效”依据或带关闭条件，否则构建失败
  - **生成期校验 + 回归审计**：`build_event_rules.py` 在写盘前校验（条件类型 ∈ `PreQuest`/`NoQuest`/`Friendliness`/`InTeam`/`Item`/`Always`、引用的 questdb id 必须存在、手工规则地图非空且在字典内、`questMaps` 冲突报错、`desc` 中 `【地图】` 冲突告警、窗口型备注必须带 NoQuest、纯 NoQuest 手工规则必须列入 `NOQUEST_ONLY_ALLOW` 白名单、`EXCLUDED` 中的任务不得生成规则、自动规则条件必须为 `PreQuest#4`、`PreQuest num<4` 必须带 `NoQuest` 关闭条件或列入白名单 `PREQ_OPEN_PERMANENT`/`PREQ_WINDOW_CROSS_CLOSE`）；校验不通过则不写出文件。`python audit_event_rules.py` 额外做 lua 回读比对、独立重扫 `map_triggers.json` 复核证据、地图证据核对、针对误报案例的断言（12570/12395/12230/11370/11942/16500）与 12 条动作语义单元测试、以及按 `save_states.json` 的离线可接 dry-run（当前存档下 12570/11370 不可接、12395 可接），结果写入 `event_rules_validation.txt`
  - 全部分类均已接入同一套「可接 / 进行中」视图：`【支线】` 保持纯任务名，其余分类保留 `【分类】` 前缀便于区分；碧海仙踪、灯会、紧急任务等事件型任务由规则表驱动，NPC 对话任务仍由游戏 `CanRequest` 判定；门派日常仅进行中跟踪，不推测可接
  - 游戏更新后：重新抽取 `map_triggers.json` → `python build_event_rules.py` 即可刷新规则；脚本同时输出仍未覆盖的事件任务清单，便于持续补充
- 地图归属采用**通用解析，不写死在单条任务上**：依次为 NPC 地点表 → 任务描述中的地点名 → 任务关联地图资源；全部基于 `Scripts/mapdata.lua` 的通用字典
- NPC 地点表有多个候选地图时：先看任务描述提到哪张，再优先取同时出现在任务关联地图资源里的那张（如元启挂在 天剑宗/武当派，任务 14186 关联 `LV_WuDang_P` → 武当派），否则取第一个
- 任务关联多个地图时（如「萧家食谱」同时挂在姑苏城与峋谷关），优先取地图名出现在 NPC 名称里的那张（峋谷关士兵 → 峋谷关）；NPC 名称不在名称表时，支线名只显示任务名（不带括号 NPC）
- **进行中支线**：根任务 `GetQuestStep` 为 1..3 的支线（含无 NPC 对话步骤的事件型），取当前处于 1..3 的子步骤名作为当前目标，展示名 `支线名 · 当前步骤名`；按与可接支线相同的通用地图解析规则（当前步骤描述/NPC → 关联地图资源 → 唯一接取 NPC 地图）分组，写入 `WIP=N`、`WMAPS=N`、`WCURMAP`、`WCURKIND` 与 `WMAP 地图 | 数量 | 名称 | 来源`，在悬浮窗「进行中」Tab 展示
- 兼容与安全回退（游戏更新导致接口变化时不会拖垮旧功能）：
  - 所有运行时接口调用（`QuestManager:CanRequest`、`ManagerFuncLib`、`GetFriendliness`、`IsInTeam`、`ItemManager.BackpackItems`）均为独立 `pcall` 隔离并带类型校验，任何一项失效只影响依赖它的那几条规则，不会中断雷达主循环；连续 3 次出错自动停用该项并在 `UE4SS.log` 打印一次 `[QuestRadar] API degraded safely (...)` 提示
  - `CanRequest` 不可用或返回非布尔值时，自动退回离线要求校验：只放行能安全验证的 `PreQuest`/`NoQuest`，凡涉及物品/好感/银两等无法验证的条件一律按「不可接」处理，避免更新后出现大面积误报；兜底清单 `questdata.lua` 也会在运行时任务表缺失时接管
  - 好感度/队伍接口失效时，对应事件规则保持隐藏（宁可少报不误报），普通 NPC 对话支线与只依赖 `PreQuest`/`NoQuest` 的事件规则照常显示
- 兼容兜底：若某些版本找不到 `Quests` DataTable 或 `CanRequest` 接口，会自动退回 `Scripts/questdata.lua` 的离线清单与 `reqs` 规则；两者都不可用时仍可显示清单里的可接项
- 通用字典（`Scripts/mapdata.lua`）来源：地图任务资源路径、地图名称表、NPC 名称/地点表，离线烘焙；另有少量通用文本别名（如「少林」→少林寺、「天龙帮」→天龙帮暗道、「姑苏」→姑苏城、「慕家/慕迟」→和璞山庄）用于描述推断。游戏更新新增任务时任务与步骤自动发现，若新 NPC/新地图尚未收录进字典，会退回任务描述推断或显示为「未知地图」

## 文件

- `Scripts/main.lua`：运行时读取 Quests 表、轮询与汇总逻辑
- `Scripts/event_rules.lua`：事件型支线规则表（自动生成 + 少量显式规则）
- `Scripts/questdata.lua`：110 条离线兜底支线清单（仅当运行时任务表不可用时启用）
- `Scripts/mapdata.lua`：通用字典（地图名 243、NPC 地点 279、任务关联地图 3664、NPC 名称、别名）
- `build_event_rules.py` / `map_triggers.json`：从地图触发盒生成事件规则表的脚本与抽取数据
- `audit_event_rules.py`：回归审计（lua 回读比对、触发动作语义单元测试、地图证据、离线可接 dry-run），输出 `event_rules_validation.txt`；`event_rules_audit.txt` 为未覆盖事件任务清单
- `QuestRadarOverlay.exe`：桌面悬浮窗（读取同目录 `quest_radar.txt`）
- `enabled.txt`：自动加载标记

## 快速诊断与全量审计（`diagnose.py`）

排查「任务没显示 / 显示不对 / 更新后回归」时不再逐个脚本手动跑，统一入口：

```powershell
python diagnose.py health          # 5 项审计 + 源文件/部署 Scripts MD5 同步 + scene_index 新鲜度（约 5s）
python diagnose.py gap             # 隐藏过场/触发盒漏项扫描（对照 LS_CG 与 JHTriggerBox）
python diagnose.py event 28083     # 单条场景事件完整解释（来源规则、触发点、前置、实时日志）
python diagnose.py live 仙人渡      # 直接查当前 quest_radar.txt 的实时行
python diagnose.py why 提举司       # 一次查完 live + scene_index + event_rules + quest_full
```

约定：

- `audit_event_rules.py` / `audit_quest_data.py` 只读调用 `build_event_rules.build(write=False)`，不会覆盖 `event_rules.lua`；只有显式运行 `python build_event_rules.py` 才写盘。
- `health` 会比对 `_quest` 与游戏 `Mods/QuestRadar/Scripts` 下 `main.lua / scene_events.lua / event_rules.lua / questdata.lua / mapdata.lua / auto_reward_roots.lua` 的 MD5，部署漏拷会直接失败。
- 修改 `build_scene_events.py` 后：`python build_scene_events.py` → `python build_scene_index.py` → 复制 `scene_events.lua` 到部署目录 → `python diagnose.py health`。
- `audit_scene_gaps.py` 同时检查两类隐藏链漏项：`LS_CG` 关卡蓝图触发器与 `JHTriggerBox JumpStep` 触发盒；只报满足生成条件（隐藏无名根、链长 2..60、根可完成、链内尚无事件）的真实缺口。
