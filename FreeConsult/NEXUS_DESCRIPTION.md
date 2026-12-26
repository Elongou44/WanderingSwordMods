# FreeConsult — 请教免费 / Free Consultation

## 简短摘要 / Short Description

**中文：** 向 NPC 请教不消耗精力：确认请教前临时补足精力门槛，请教结束后还原精力数值。

**English:** Consult NPCs for free: temporarily tops up your energy so the game's consultation requirement is met, then restores your energy afterwards.

## 说明（中文）

《逸剑风云决》UE4SS Lua mod：确认请教前临时给玩家当前精力 +60 以通过「精力 ≥ 60」门槛，请教动作结束后把精力还原回请教前的数值，实现请教不消耗精力。

### 功能与原理
- Hook `JHNeoUIConsultVM:HandleConsultConfirm`：确认前临时 +60 精力，请教完成后把精力还原回操作前的数值
- 纯 Hook 触发，无轮询
- 只改玩家精力数值的临时读写，不写存档文件

### 安装
1. 先安装 UE4SS。
2. 把压缩包解压到游戏根目录 `Wandering_Sword/`（包含 `Wandering_Sword.exe` 的那一层），提示合并文件夹时选择合并/覆盖即可。
3. 启动游戏，mod 会自动加载；无需编辑 `mods.txt`（`enabled.txt` 已附带）。

安装位置为 `Binaries/Win64/ue4ss/Mods/FreeConsult/`。纯 Lua 版本即可独立生效，不需要额外的 pak 文件。

### 需求
- 《逸剑风云决》Steam PC 版（开发/测试版本 1.24.32）
- 已安装 UE4SS 4.x（测试环境 UE4SS v4.0.0），并已放入游戏 `Binaries/Win64/ue4ss/`

### 说明
- 日志文件：`Binaries/Win64/ue4ss/Mods/FreeConsult/free_consult_log.txt`
- 适配游戏 1.24.32（测试环境 UE4SS v4.0.0）；若游戏更新改动了请教精力消耗值，需要同步修改 `Scripts/main.lua` 顶部的 `COST = 60.0`
- 本下载只包含 Lua 版（请教免费）；旧版配套的 `VigorFree_P.pak`（另一条改蓝图把请教消耗清零 + 钓鱼免费的方案）为可选项，不包含在本包中
- 游戏更新导致接口变化时可能失效，不影响游戏本体与存档

### 卸载
删除 `Binaries/Win64/ue4ss/Mods/FreeConsult/` 整个文件夹即可。

### 署名 / Credits
- 作者 / Author：**elongou**
- 本 mod 免费分享，禁止倒卖。如果你付费购买了本 mod，请立即申请退款并向平台举报。

---

## Description (English)

An UE4SS Lua mod for **Wandering Sword**: before confirming a consultation it temporarily adds 60 to your current energy so the game's "energy ≥ 60" check passes, then restores your energy to its pre-consultation value when the consultation finishes — so consulting NPCs costs no energy.

### Features & How it works
- Hooks `JHNeoUIConsultVM:HandleConsultConfirm`: temporarily +60 energy before confirming, restores the original value when the consultation ends
- Hook-driven only — no polling
- Only reads/writes the player's energy value temporarily; never writes save files

### Installation
1. Install UE4SS first.
2. Extract the archive into your game root folder `Wandering_Sword/` (the folder that contains `Wandering_Sword.exe`) and allow merging/overwriting folders when asked.
3. Launch the game — the mod loads automatically. No `mods.txt` editing is needed (`enabled.txt` is included).

Installs to `Binaries/Win64/ue4ss/Mods/FreeConsult/`. The Lua script works standalone; no extra pak file is required.

### Requirements
- Wandering Sword (Steam PC), developed/tested on game version 1.24.32
- UE4SS 4.x installed (tested with UE4SS v4.0.0) under `Binaries/Win64/ue4ss/`

### Notes
- Log file: `Binaries/Win64/ue4ss/Mods/FreeConsult/free_consult_log.txt`
- Built for game version 1.24.32 (tested with UE4SS v4.0.0); if a game update changes the consultation energy cost, edit `COST = 60.0` at the top of `Scripts/main.lua`
- This download contains the Lua version only (free consultations). The old companion `VigorFree_P.pak` (which also zeroes the consultation cost via blueprint edits and makes fishing free) is optional and not included
- A game update that changes the hooked API may disable the mod, with no harm to the game or your save

### Uninstall
Delete the whole folder `Binaries/Win64/ue4ss/Mods/FreeConsult/`.

### Credits
- Author: **elongou**
- This mod is FREE and NOT FOR SALE. If you paid for it, you were scammed — please request a refund and report the seller.
