# QuickSave — 快速存档 / F5 Quick Save

## 简短摘要 / Short Description

**中文：** 按 F5 用游戏自身的保存功能快速存到下一个手动存档位；手动位用满后只在快速存档位之间循环覆盖，不碰命名存档和自动存档。

**English:** Press F5 to quick save into the next manual save slot using the game's own save function. Once all manual slots are full it only cycles through quick-save slots — named saves and autosaves are never touched.

## 说明（中文）

按 **F5** 使用游戏自身 `USaveManager:SaveSlot` 快速保存到下一个手动存档位。

### 功能
- 手动存档位：`0.sav` ~ `29.sav`（30 个）；自动存档位：`30.sav` ~ `59.sav`（不触碰）
- 策略：优先写入空的手动存档位；手动位全满后，只在「快速存档」生成的槽位中从游标循环覆盖
- **不会覆盖你自定义命名的存档**：存档名不是「快速存档 MM-DD HH:MM」格式的非空命名存档（手动命名/特殊存档）永不覆盖；自动存档位 `30.sav`~`59.sav` 同样永不触碰；若没有可用快速存档位则本次跳过并记日志
- 建议仍定期手动备份存档
- 防止误触发：战斗中、对话/菜单/过场状态、保存冷却 2 秒、PlayerController 未就绪时不会保存
- 保存请求由游戏线程调用 `USaveManager:SaveSlot`；若上一次保存尚未落盘（返回 `false`），本次不会推进槽位游标
- 不弹屏幕提示（避免 `ClientMessage` 崩溃）；只写日志
- 快捷键和槽位可在 `Scripts/main.lua` 顶部 `CONFIG` 修改

### 安装
1. 先安装 UE4SS。
2. 把压缩包解压到游戏根目录 `Wandering_Sword/`（包含 `Wandering_Sword.exe` 的那一层），提示合并文件夹时选择合并/覆盖即可。
3. 启动游戏，mod 会自动加载；无需编辑 `mods.txt`（`enabled.txt` 已附带）。

安装位置为 `Binaries/Win64/ue4ss/Mods/QuickSave/`。安装后需要重启游戏一次加载新 mod；游戏内按 F5 测试，正常保存会在 `quick_save.log` 记录 `SAVED: slot=...`，并在存档界面出现对应手动存档。

### 状态与日志
`Binaries/Win64/ue4ss/Mods/QuickSave/quick_save_state.txt`（槽位游标）与 `quick_save.log`（保存记录）。

### 需求
- 《逸剑风云决》Steam PC 版（开发/测试版本 1.24.32）
- 已安装 UE4SS 4.x（测试环境 UE4SS v4.0.0），并已放入游戏 `Binaries/Win64/ue4ss/`

### 卸载
删除 `Binaries/Win64/ue4ss/Mods/QuickSave/` 整个文件夹即可。已生成的手动存档仍会保留。

### 署名 / Credits
- 作者 / Author：**elongou**
- 本 mod 免费分享，禁止倒卖。如果你付费购买了本 mod，请立即申请退款并向平台举报。

---

## Description (English)

Press **F5** to quick save to the next manual save slot using the game's own `USaveManager:SaveSlot`.

### Features
- Manual save slots: `0.sav` – `29.sav` (30 slots); autosave slots: `30.sav` – `59.sav` (never touched)
- Strategy: fills empty manual slots first; once all manual slots are full, it only cycles through slots created by QuickSave
- **Your custom-named saves are never overwritten**: only empty manual slots and slots created by QuickSave are written. Non-empty named saves (manually named / special saves) whose name is not in the "快速存档 MM-DD HH:MM" format are never touched, and autosave slots `30.sav`–`59.sav` are never touched; if no quick-save slot is available, the save is skipped and logged
- Still recommended to keep your own periodic save backups
- Safeguards: does nothing in combat, dialogue/menus/cutscenes, within the 2-second save cooldown, or while the PlayerController is not ready
- The save request is issued on the game thread via `USaveManager:SaveSlot`; if the previous save has not finished writing (returns `false`), the slot cursor does not advance
- No on-screen toast (avoids `ClientMessage` crashes); log only
- Hotkey and slot settings are in the `CONFIG` block at the top of `Scripts/main.lua`

### Installation
1. Install UE4SS first.
2. Extract the archive into your game root folder `Wandering_Sword/` (the folder that contains `Wandering_Sword.exe`) and allow merging/overwriting folders when asked.
3. Launch the game — the mod loads automatically. No `mods.txt` editing is needed (`enabled.txt` is included).

Installs to `Binaries/Win64/ue4ss/Mods/QuickSave/`. Restart the game once after installation to load the new mod. Press F5 in-game; a successful save logs `SAVED: slot=...` in `quick_save.log` and appears as a manual save in the save menu.

### State & Logs
`Binaries/Win64/ue4ss/Mods/QuickSave/quick_save_state.txt` (slot cursor) and `quick_save.log` (save records).

### Requirements
- Wandering Sword (Steam PC), developed/tested on game version 1.24.32
- UE4SS 4.x installed (tested with UE4SS v4.0.0) under `Binaries/Win64/ue4ss/`

### Uninstall
Delete the whole folder `Binaries/Win64/ue4ss/Mods/QuickSave/`. Manual saves already created are kept.

### Credits
- Author: **elongou**
- This mod is FREE and NOT FOR SALE. If you paid for it, you were scammed — please request a refund and report the seller.
