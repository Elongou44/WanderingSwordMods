# Faster_Mounts_Fix_3_P — Even Faster Mounts（1.24.32 修复重打包版 / Fixed Repack）

## 简短摘要 / Short Description

**中文：** 坐骑跑图加速：世界地图移动速度 +3000、场景移动速度 +1500（按游戏 1.24.32 的 Mount 表重新打包）。基于 Conjugated 的《Even Faster Mounts》修复重打包。

**English:** Faster mounted travel: world map speed +3000 and scene speed +1500, repacked for the game 1.24.32 Mount table. Fixed repack based on "Even Faster Mounts" by Conjugated.

## 说明（中文）

这是《Even Faster Mounts》按游戏 1.24.32 重新打包的修复版，直接替换游戏内坐骑移动速度表（`Mount` 表）。

### 修改内容
- 世界地图移动速度：+3000
- 场景内移动速度：+1500
- 保持原版 mod 的加速思路，无脚本、无轮询

### 安装
把 `Faster_Mounts_Fix_3_P.pak` 复制到游戏目录：
`Wandering_Sword/Content/Paks/`
或者直接把压缩包解压到游戏根目录 `Wandering_Sword/`（包含 `Wandering_Sword.exe` 的那一层）覆盖合并即可。

### 需求
- 《逸剑风云决》Steam PC 版（测试版本 1.24.32）
- 不需要 UE4SS

### 注意事项
- **不要与其他修改 `Mount` 表的 pak 同时使用**，否则可能冲突或后加载者覆盖生效
- 游戏更新后若 `Mount` 表结构变化，可能失效或引发冲突，请先禁用本 pak 再更新游戏

### 署名与授权
- **原作者 / Original Author：Conjugated** —— Nexus Mods《Even Faster Mounts》（Nexus mod 21，灵感来自 Guku 的《Faster Mounts》）
- **修复与重打包 / Fix & Repack：elongou** —— 按游戏 1.24.32 的 Mount 表重新打包
- 本修复版免费分享，禁止倒卖；原 mod 页面要求修改/分支需先征得作者同意，二次分发或再修改前请先联系原作者

### 卸载
删除 `Wandering_Sword/Content/Paks/Faster_Mounts_Fix_3_P.pak` 即可。

---

## Description (English)

A fixed repack of "Even Faster Mounts" rebuilt for game version 1.24.32, replacing the in-game mount movement speed table (`Mount` table).

### Changes
- World map movement speed: +3000
- Scene movement speed: +1500
- Same speed-up idea as the original mod; no scripts and no polling

### Installation
Copy `Faster_Mounts_Fix_3_P.pak` into:
`Wandering_Sword/Content/Paks/`
Or simply extract the archive into your game root folder `Wandering_Sword/` (the folder containing `Wandering_Sword.exe`) and allow merging/overwriting.

### Requirements
- Wandering Sword (Steam PC), tested on game version 1.24.32
- UE4SS is NOT required

### Notes
- **Do not use together with other paks that modify the `Mount` table** — they may conflict or overwrite each other
- If a game update changes the `Mount` table structure, the pak may stop working or conflict; disable it before updating the game

### Credits & Permissions
- **Original Author: Conjugated** — Nexus Mods "Even Faster Mounts" (Nexus mod 21, inspired by "Faster Mounts" by Guku)
- **Fix & Repack: elongou** — repacked for the game 1.24.32 Mount table
- This fixed build is FREE and NOT FOR SALE. The original mod page requires asking the author before modifying/branching; please contact the original author before redistributing or further modifying

### Uninstall
Delete `Wandering_Sword/Content/Paks/Faster_Mounts_Fix_3_P.pak`.
