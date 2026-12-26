# QuestRadar — 支线任务雷达 / Side Quest Radar

## 简短摘要 / Short Description

**中文：** 桌面悬浮窗实时显示《逸剑风云决》各张地图上当前可接与进行中的支线任务，打开游戏自动出现、退出自动关闭，只读不写存档。

**English:** A desktop overlay radar that shows which side quests are available or in progress on each map in Wandering Sword. It starts and exits with the game and is fully read-only — it never touches your save.

## 已知限制与免责声明（请务必阅读）

- 游戏内容量非常大，本 mod 的支线数据**无法做到 100% 准确、100% 覆盖**，它只是尽可能给你提示、帮你查漏补缺，不能保证每条支线 / 每个触发条件都显示正确，请以游戏内实际任务状态为准。
- 本 mod 是我在游戏流程中途加入开发的，前期部分剧情没有测试到位，可能存在漏报、误报或显示不准确的情况。
- 如果发现遗漏、误报或错误，欢迎留言反馈（带上支线名和截图更好），我会尽量在后续版本修正。

## 说明（中文）

实时显示「哪些地图有哪些支线可以接 / 正在进行」的只读任务雷达 mod。

### 功能
- 每 2 秒读取一次支线数据，按地图汇总显示在桌面悬浮窗
- 顶部有「可接 / 进行中」两个 Tab 切换，展示方式一致（地图分组、当前/最近地图置顶、折叠展开、来源颜色、数量统计）
- 可接：根任务与对话步骤均未开始的支线（含仅差好感度门槛的支线）
- 进行中：根任务进行中的支线，显示为 `支线名 · 当前步骤名`（如 `雷家村 · 回雷家村找冷无情`）
- 当前所在地图置顶显示；在世界地图时自动找当前视图里最近的有支线地图
- 可选「显示未达前置」：列出暂时不满足前置条件的支线，并用灰字标明缺少的条件（如好感度门槛、前置任务）
- 支持「鼠标穿透」（开启后点窗口会穿透到游戏，可用 `Ctrl+Alt+P` 关闭穿透）
- 悬浮窗可拖动、缩放、折叠地图分组，窗口大小与位置自动保存
- 只读：不修改任何游戏对象，不写存档

### 安装
1. 先安装 UE4SS。
2. 把压缩包解压到游戏根目录 `Wandering_Sword/`（包含 `Wandering_Sword.exe` 的那一层），提示合并文件夹时选择合并/覆盖即可。
3. 启动游戏，mod 会自动加载；无需编辑 `mods.txt`（`enabled.txt` 已附带）。

安装位置为 `Binaries/Win64/ue4ss/Mods/QuestRadar/`。桌面悬浮窗 `QuestRadarOverlay.exe` 已包含在压缩包内，随游戏自动启动、游戏退出后自动关闭，不需要安装 Python。

### 需求
- 《逸剑风云决》Steam PC 版（开发/测试版本 1.24.32）
- 已安装 UE4SS 4.x（测试环境 UE4SS v4.0.0），并已放入游戏 `Binaries/Win64/ue4ss/`

### 兼容性与说明
- 悬浮窗布局保存在 `Binaries/Win64/ue4ss/Mods/QuestRadar/overlay_layout.txt`
- 已针对游戏更新做安全回退：接口失效时相关条目自动隐藏或退回离线清单，不影响游戏本体与存档
- 游戏大版本更新后若任务/地图数据变化，可能需要等待更新

### 卸载
删除 `Binaries/Win64/ue4ss/Mods/QuestRadar/` 整个文件夹即可。

### 署名 / Credits
- 作者 / Author：**elongou**
- 本 mod 免费分享，禁止倒卖。如果你付费购买了本 mod，请立即申请退款并向平台举报。

---

## Known Limitations & Disclaimer (Please Read)

- The game has a huge amount of quest content. This mod's side quest data **cannot be 100% accurate or 100% complete** — it is only meant to give hints and help you spot what you might have missed. It does not guarantee that every quest or trigger condition is shown correctly. Please treat the in-game quest state as the source of truth.
- This mod was developed partway through my own playthrough, so some earlier story content was not fully tested; there may be missed quests, false positives, or inaccurate entries.
- If you find a missing quest, false positive, or error, please leave a comment (quest name + screenshot helps a lot) and I will try to fix it in future updates.

## Description (English)

A read-only side quest radar for **Wandering Sword**. It shows, per map, which side quests are currently available or in progress.

### Features
- Refreshes side quest data every 2 seconds and summarizes it by map in a desktop overlay
- Two tabs at the top: **Available** and **In Progress**
- Available: quests whose root quest and dialogue steps have not started yet (including quests that only miss a friendship threshold)
- In Progress: quests currently underway, shown as `Quest name · Current step name`
- The map you are currently on is pinned at the top; while on the world map it picks the nearest map with quests
- Optional **"Show unmet prerequisites"** filter: lists quests not yet available in grey with the missing requirements (e.g. friendship threshold, prerequisite quest)
- **Click-through** mode (mouse passes through the overlay to the game; press `Ctrl+Alt+P` to turn it off)
- Draggable, resizable, collapsible map groups; layout is saved automatically
- Read-only: never modifies game objects or your save

### Installation
1. Install UE4SS first.
2. Extract the archive into your game root folder `Wandering_Sword/` (the folder that contains `Wandering_Sword.exe`) and allow merging/overwriting folders when asked.
3. Launch the game — the mod loads automatically. No `mods.txt` editing is needed (`enabled.txt` is included).

Installs to `Binaries/Win64/ue4ss/Mods/QuestRadar/`. The desktop overlay `QuestRadarOverlay.exe` is bundled: it starts with the game and exits when the game closes. No Python installation is required.

### Requirements
- Wandering Sword (Steam PC), developed/tested on game version 1.24.32
- UE4SS 4.x installed (tested with UE4SS v4.0.0) under `Binaries/Win64/ue4ss/`

### Compatibility & Notes
- Layout is saved in `Binaries/Win64/ue4ss/Mods/QuestRadar/overlay_layout.txt`
- Built-in safe fallbacks: if a game API changes, affected entries are hidden or the mod falls back to an offline list; the game and your save are unaffected
- A major game update may require a mod update if quest/map data changes

### Uninstall
Delete the whole folder `Binaries/Win64/ue4ss/Mods/QuestRadar/`.

### Credits
- Author: **elongou**
- This mod is FREE and NOT FOR SALE. If you paid for it, you were scammed — please request a refund and report the seller.
