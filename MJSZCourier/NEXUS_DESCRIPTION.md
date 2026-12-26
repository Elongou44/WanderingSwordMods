# MJSZCourier — 名剑山庄驿站 / Mingjian Villa Courier Station

## 简短摘要 / Short Description

**中文：** 在名剑山庄门口增加原版镖夫入口，并在原版驿站面板的「中原」分组新增可点击的「名剑山庄驿站」条目，花费 100 文传送。

**English:** Adds a vanilla-style courier at the gate of Mingjian Villa and a clickable "Mingjian Villa Station" entry under the Central Plains group in the courier panel. Teleport costs 100 coins.

## 说明（中文）

为《逸剑风云决》在名剑山庄门口提供原版镖夫入口，并在原版驿站面板「中原」分组下新增可点击的「名剑山庄驿站」条目。

### 功能
- 名剑山庄门口 NPC 使用原版镖夫外观与对话入口
- 打开原版驿站面板时，在「中原」标题下显示「名剑山庄驿站」
- 点击条目扣除 100 文，传送到名剑山庄 `LV_MJSZ_P`（MapId=1005，落点 4300, 11990, 588）
- 保留原版 15 个驿站；不使用快捷键、不使用轮询

### 安装
1. 先安装 UE4SS。
2. 把压缩包解压到游戏根目录 `Wandering_Sword/`（包含 `Wandering_Sword.exe` 的那一层），提示合并文件夹时选择合并/覆盖。
   压缩包内已包含两部分：
   - `Content/Paks/MJSZ_Gate_P.pak` → 游戏 `Content/Paks/`（名剑山庄门口镖夫补丁）
   - `Binaries/Win64/ue4ss/Mods/MJSZCourier/`（Lua 脚本 + `enabled.txt`）
3. 启动游戏；打开任意驿站即可看到新增条目，或直接到名剑山庄门口找镖夫。

### 需求
- 《逸剑风云决》Steam PC 版（测试版本 1.24.32）
- 已安装 UE4SS 4.x（测试环境 UE4SS v4.0.0）
- 本 mod 需要 Lua 与 pak 两个文件同时安装，缺一不可

### 重要提示（可能导致卡关 / 死档）
- 本 mod 的驿站和门口镖夫属于**非正常流程的传送入口**，请把它当作正常游玩时的便利功能，**不要为了作弊、跳关而专门开启/使用**。
- 通过传送提前进入名剑山庄或跳过原本的剧情步骤，可能导致任务状态错乱、剧情无法触发，严重时会出现卡关甚至死档。
- **强烈建议在正常剧情抵达名剑山庄后再使用**，并在使用前手动备份存档；因跳过剧情使用造成的问题请自行承担风险。

### 注意事项
- 本 mod 的 pak 覆盖了名剑山庄相关地图文件；与其他修改名剑山庄场景（`LV_MJSZ_S`）的 pak 可能冲突，请避免同时使用
- 日志文件：`Binaries/Win64/ue4ss/Mods/MJSZCourier/mjsz_courier.log`
- 游戏大版本更新后若驿站面板 UI 或地图 ID 变化，mod 需要同步适配

### 卸载
删除以下两项即可：
- `Content/Paks/MJSZ_Gate_P.pak`
- `Binaries/Win64/ue4ss/Mods/MJSZCourier/`

### 署名 / Credits
- 作者 / Author：**elongou**
- 本 mod 免费分享，禁止倒卖。如果你付费购买了本 mod，请立即申请退款并向平台举报。

---

## Description (English)

Adds a vanilla-style courier NPC at the gate of Mingjian Villa (名剑山庄) and a clickable **"Mingjian Villa Station"** entry under the **Central Plains (中原)** group in the vanilla courier panel.

### Features
- The NPC at the villa gate uses the vanilla courier appearance and dialogue entry
- When you open the vanilla courier panel, "Mingjian Villa Station" appears under the Central Plains header
- Clicking the entry costs 100 coins and teleports you to Mingjian Villa `LV_MJSZ_P` (MapId=1005, landing point 4300, 11990, 588)
- All 15 vanilla stations are preserved; no hotkeys and no polling

### Installation
1. Install UE4SS first.
2. Extract the archive into your game root folder `Wandering_Sword/` (the folder containing `Wandering_Sword.exe`) and allow merging/overwriting folders. The archive contains both parts:
   - `Content/Paks/MJSZ_Gate_P.pak` → game `Content/Paks/` (gate courier patch)
   - `Binaries/Win64/ue4ss/Mods/MJSZCourier/` (Lua script + `enabled.txt`)
3. Launch the game; open any courier station to see the new entry, or talk to the courier at Mingjian Villa gate.

### Requirements
- Wandering Sword (Steam PC), tested on game version 1.24.32
- UE4SS 4.x installed (tested with UE4SS v4.0.0)
- Both the Lua script and the pak file are required — the mod needs them installed together

### Important Warning (Possible Quest Block / Dead Save)
- The station entry and gate courier are a **non-vanilla teleport shortcut**. Treat them as a convenience for normal play — **do not enable/use them specifically for cheating or skipping story content**.
- Teleporting into Mingjian Villa early, or skipping the original story steps, can break quest states, prevent cutscenes/quests from triggering, and in the worst case softlock (dead save) your playthrough.
- **It is strongly recommended to use this only after reaching Mingjian Villa through normal story progression**, and to make a manual save backup before using it. Any issues caused by using it to skip story content are at your own risk.

### Notes
- The pak replaces the Mingjian Villa map file; it may conflict with other paks that modify the same villa level (`LV_MJSZ_S`) — do not use them together
- Log file: `Binaries/Win64/ue4ss/Mods/MJSZCourier/mjsz_courier.log`
- A major game update that changes the courier UI or map IDs may require a mod update

### Uninstall
Delete both:
- `Content/Paks/MJSZ_Gate_P.pak`
- `Binaries/Win64/ue4ss/Mods/MJSZCourier/`

### Credits
- Author: **elongou**
- This mod is FREE and NOT FOR SALE. If you paid for it, you were scammed — please request a refund and report the seller.
