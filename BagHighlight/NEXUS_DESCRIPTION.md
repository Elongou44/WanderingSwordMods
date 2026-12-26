# BagHighlight — 背包更优装备高亮 / Better Equipment Highlight

## 简短摘要 / Short Description

**中文：** 打开队伍装备面板时，自动高亮背包里比当前角色已装备属性更好的同类型装备。

**English:** Highlights better same-type equipment in your bag compared to what the selected character currently has equipped.

## 说明（中文）

《逸剑风云决》UE4SS Lua mod：打开队伍装备面板时，自动比较背包里同类型装备与当前角色的已装备属性，把更好的装备用游戏自带的 `IMG_Focus` 高亮标出来。

### 功能
- 只比较同类型装备：武器只在同武器系内比较，防具/饰品/坐骑与当前已装备的比较；该部位没有装备时直接视为更好
- 比较分数 = 基础属性合计（`itemdb.lua`）+ 装备实例附加属性（`Actions.Num`）
- 目标角色 = 装备面板当前显示的角色名（按姓名匹配队员）
- 只改 UI 高亮显隐，不写存档、不改游戏数据

### 安装
1. 先安装 UE4SS。
2. 把压缩包解压到游戏根目录 `Wandering_Sword/`（包含 `Wandering_Sword.exe` 的那一层），提示合并文件夹时选择合并/覆盖即可。
3. 启动游戏，mod 会自动加载；无需编辑 `mods.txt`（`enabled.txt` 已附带）。

安装位置为 `Binaries/Win64/ue4ss/Mods/BagHighlight/`。

### 需求
- 《逸剑风云决》Steam PC 版（开发/测试版本 1.24.32）
- 已安装 UE4SS 4.x（测试环境 UE4SS v4.0.0），并已放入游戏 `Binaries/Win64/ue4ss/`

### 适配版本与说明
- 适配游戏 1.24.32（测试环境 UE4SS v4.0.0）
- 每秒检查一次界面状态；若游戏更新改动了 UI 控件名，本 mod 会失效但不影响游戏与存档
- 物品属性表在 `Scripts/itemdb.lua`，NPC 名称表在 `Scripts/npcnames.lua`

### 卸载
删除 `Binaries/Win64/ue4ss/Mods/BagHighlight/` 整个文件夹即可。

### 署名 / Credits
- 作者 / Author：**elongou**
- 本 mod 免费分享，禁止倒卖。如果你付费购买了本 mod，请立即申请退款并向平台举报。

---

## Description (English)

An UE4SS Lua mod for **Wandering Sword**: when you open the party equipment panel, it compares same-type equipment in your bag against what the selected character currently has equipped and highlights the better items with the game's own `IMG_Focus` highlight.

### Features
- Only compares same-type equipment: weapons are compared within the same weapon class; armor / accessory / mount are compared with the currently equipped item in that slot; an empty slot counts as "better"
- Score = base stat total (from `itemdb.lua`) + equipment instance affixes (`Actions.Num`)
- Target character = the character currently shown in the equipment panel (matched by name)
- Only toggles UI highlight visibility; never edits your save or game data

### Installation
1. Install UE4SS first.
2. Extract the archive into your game root folder `Wandering_Sword/` (the folder that contains `Wandering_Sword.exe`) and allow merging/overwriting folders when asked.
3. Launch the game — the mod loads automatically. No `mods.txt` editing is needed (`enabled.txt` is included).

Installs to `Binaries/Win64/ue4ss/Mods/BagHighlight/`.

### Requirements
- Wandering Sword (Steam PC), developed/tested on game version 1.24.32
- UE4SS 4.x installed (tested with UE4SS v4.0.0) under `Binaries/Win64/ue4ss/`

### Compatibility & Notes
- Built for game version 1.24.32 (tested with UE4SS v4.0.0)
- Checks the UI once per second; if a game update renames UI widgets the mod may stop working, but it cannot harm the game or your save
- Item stat table: `Scripts/itemdb.lua`; NPC name table: `Scripts/npcnames.lua`

### Uninstall
Delete the whole folder `Binaries/Win64/ue4ss/Mods/BagHighlight/`.

### Credits
- Author: **elongou**
- This mod is FREE and NOT FOR SALE. If you paid for it, you were scammed — please request a refund and report the seller.
