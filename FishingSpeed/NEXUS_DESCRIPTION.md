# FishingSpeed — 钓鱼加速 / Faster Fishing

## 简短摘要 / Short Description

**中文：** 钓鱼界面打开时自动加快钓鱼流程（默认约 2 倍速），关闭界面后恢复正常速度。

**English:** Speeds up the fishing flow while the fishing UI is open (about 2x by default) and restores normal speed when you close it.

## 说明（中文）

《逸剑风云决》UE4SS Lua mod：钓鱼界面打开时把全局时间膨胀设为 `config.SPEED`（默认 2.0），关闭钓鱼界面后自动恢复 1.0，让抛竿 / 等待咬钩 / 收竿等流程按约 2 倍速度进行。

### 安装
1. 先安装 UE4SS。
2. 把压缩包解压到游戏根目录 `Wandering_Sword/`（包含 `Wandering_Sword.exe` 的那一层），提示合并文件夹时选择合并/覆盖即可。
3. 启动游戏，mod 会自动加载；无需编辑 `mods.txt`（`enabled.txt` 已附带）。

安装位置为 `Binaries/Win64/ue4ss/Mods/FishingSpeed/`。

### 配置
编辑 `Binaries/Win64/ue4ss/Mods/FishingSpeed/Scripts/config.lua`：
`SPEED = 2.0`（1.0 = 原速，2.0 = 两倍速，3.0 = 三倍速）

### 原理与说明
- Hook `JHNeoUIOpenFishingAction:HandleUICast` / `HandleUIClose` 判断钓鱼状态
- 每 500ms 检查一次时间膨胀并校正；非钓鱼状态下若膨胀值正好是设定值则恢复 1.0
- 只改世界时间膨胀，不写存档、不改游戏数据
- 适配游戏 1.24.32（测试环境 UE4SS v4.0.0）；游戏更新后若钓鱼界面函数变化可能失效，不影响游戏本体

### 需求
- 《逸剑风云决》Steam PC 版（开发/测试版本 1.24.32）
- 已安装 UE4SS 4.x（测试环境 UE4SS v4.0.0），并已放入游戏 `Binaries/Win64/ue4ss/`

### 卸载
删除 `Binaries/Win64/ue4ss/Mods/FishingSpeed/` 整个文件夹即可。

### 署名 / Credits
- 作者 / Author：**elongou**
- 本 mod 免费分享，禁止倒卖。如果你付费购买了本 mod，请立即申请退款并向平台举报。

---

## Description (English)

An UE4SS Lua mod for **Wandering Sword**: while the fishing UI is open it sets the global time dilation to `config.SPEED` (default 2.0), and restores it to 1.0 when the fishing UI closes, making casting / waiting for a bite / reeling about 2x faster.

### Installation
1. Install UE4SS first.
2. Extract the archive into your game root folder `Wandering_Sword/` (the folder that contains `Wandering_Sword.exe`) and allow merging/overwriting folders when asked.
3. Launch the game — the mod loads automatically. No `mods.txt` editing is needed (`enabled.txt` is included).

Installs to `Binaries/Win64/ue4ss/Mods/FishingSpeed/`.

### Configuration
Edit `Binaries/Win64/ue4ss/Mods/FishingSpeed/Scripts/config.lua`:
`SPEED = 2.0` (1.0 = normal speed, 2.0 = double speed, 3.0 = triple speed)

### How it works & Notes
- Hooks `JHNeoUIOpenFishingAction:HandleUICast` / `HandleUIClose` to track the fishing state
- Checks and corrects time dilation every 500 ms; outside fishing, resets it to 1.0 if it equals the configured value
- Only changes world time dilation; never edits your save or game data
- Built for game version 1.24.32 (tested with UE4SS v4.0.0); a game update that changes the fishing UI functions may disable the mod, with no harm to the game

### Requirements
- Wandering Sword (Steam PC), developed/tested on game version 1.24.32
- UE4SS 4.x installed (tested with UE4SS v4.0.0) under `Binaries/Win64/ue4ss/`

### Uninstall
Delete the whole folder `Binaries/Win64/ue4ss/Mods/FishingSpeed/`.

### Credits
- Author: **elongou**
- This mod is FREE and NOT FOR SALE. If you paid for it, you were scammed — please request a refund and report the seller.
