# SpeedIncrease — Faster Gameplay Toggle（1.24.32 修复适配版 / Fixed Build）

## 简短摘要 / Short Description

**中文：** 点击战斗界面的 x2 按钮后，把战斗速度提升到 5 倍（可配置）。基于 PADEV 的《Faster Gameplay Toggle》修复适配游戏 1.24.32。

**English:** After clicking the x2 button in battle, raises battle speed to 5x (configurable). Fixed and adapted for game 1.24.32, based on "Faster Gameplay Toggle" by PADEV.

## 说明（中文）

这是《Faster Gameplay Toggle》的 **1.24.32 修复适配版**。原版使用 Hook 切换战斗速度，该 Hook 在新版游戏中已失效；本修复版改为轮询战斗时间管理器实现原功能（沿用 N 网社区修复思路）。

### 功能
- 在战斗界面点击 x2 按钮后，战斗内速度变为 `config.SPEED`（默认 5 倍）
- 关闭 x2 时恢复游戏原本的加速逻辑
- 每 500ms 轻量校正一次战斗速度

### 修改速度
编辑 `Binaries/Win64/ue4ss/Mods/SpeedIncrease/Scripts/config.lua` 中的 `SPEED`（默认 `5.0`）。即使删除或写错 `config.lua`，mod 也会回退到默认 5 倍并正常加载。

### 安装
1. 先安装 UE4SS。
2. 把压缩包解压到游戏根目录 `Wandering_Sword/`（包含 `Wandering_Sword.exe` 的那一层），提示合并文件夹时选择合并/覆盖即可。
3. 启动游戏，mod 会自动加载；无需编辑 `mods.txt`（`enabled.txt` 已附带）。

安装位置为 `Binaries/Win64/ue4ss/Mods/SpeedIncrease/`。

### 需求
- 《逸剑风云决》Steam PC 版（开发/测试版本 1.24.32）
- 已安装 UE4SS 4.x（测试环境 UE4SS v4.0.0），并已放入游戏 `Binaries/Win64/ue4ss/`

### 说明与兼容性
- 适配游戏 1.24.32；游戏更新后若战斗时间管理器接口变化，可能失效
- 仅改战斗内时间速度，不写存档、不改游戏数据

### 署名与授权
- **原作者 / Original Author：PADEV** —— Nexus Mods《Faster Gameplay Toggle》（上传者 ADAAMENTER，Nexus mod 32）
- **修复适配 / Fix & Adaptation：elongou** —— 原版 Hook 失效后改为轮询实现
- 本修复版免费分享，禁止倒卖；原作者原 mod 页面声明修改/分支需先征得作者同意，二次分发或再修改前请先联系原作者

### 卸载
删除 `Binaries/Win64/ue4ss/Mods/SpeedIncrease/` 整个文件夹即可。

---

## Description (English)

This is a **fixed/adapted build of "Faster Gameplay Toggle" for game version 1.24.32**. The original used a hook to change battle speed, which stopped firing on newer game builds; this fixed version implements the same feature by polling the battle time manager (following the community fix approach on Nexus Mods).

### Features
- After clicking the x2 button in the battle UI, battle speed becomes `config.SPEED` (default 5x)
- When x2 is turned off, the game's normal speed logic applies again
- Lightweight correction of battle speed every 500 ms

### Changing the speed
Edit `SPEED` (default `5.0`) in `Binaries/Win64/ue4ss/Mods/SpeedIncrease/Scripts/config.lua`. If `config.lua` is missing or invalid, the mod falls back to the default 5x and still loads normally.

### Installation
1. Install UE4SS first.
2. Extract the archive into your game root folder `Wandering_Sword/` (the folder that contains `Wandering_Sword.exe`) and allow merging/overwriting folders when asked.
3. Launch the game — the mod loads automatically. No `mods.txt` editing is needed (`enabled.txt` is included).

Installs to `Binaries/Win64/ue4ss/Mods/SpeedIncrease/`.

### Requirements
- Wandering Sword (Steam PC), developed/tested on game version 1.24.32
- UE4SS 4.x installed (tested with UE4SS v4.0.0) under `Binaries/Win64/ue4ss/`

### Notes & Compatibility
- Built for game version 1.24.32; a game update that changes the battle time manager API may break it
- Only changes battle time dilation; never edits your save or game data

### Credits & Permissions
- **Original Author: PADEV** — Nexus Mods "Faster Gameplay Toggle" (uploaded by ADAAMENTER, Nexus mod 32)
- **Fix & Adaptation: elongou** — rewritten from the broken hook to polling
- This fixed build is FREE and NOT FOR SALE. The original mod page requires asking the author before modifying/branching; please contact the original author before redistributing or further modifying

### Uninstall
Delete the whole folder `Binaries/Win64/ue4ss/Mods/SpeedIncrease/`.

### Credits
- This mod is FREE and NOT FOR SALE. If you paid for it, you were scammed — please request a refund and report the seller.
