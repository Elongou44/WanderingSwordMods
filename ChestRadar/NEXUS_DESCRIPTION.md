# ChestRadar — 宝箱雷达 / Chest Radar

## 简短摘要 / Short Description

**中文：** 屏幕小悬浮窗显示当前场景里最近一个未开宝箱的距离和方向，随游戏自动启停，只读不改游戏。

**English:** A tiny overlay that shows the distance and direction to the nearest unopened treasure chest in the current level. Starts and closes with the game, read-only.

## 说明（中文）

一个只读的宝箱定位 mod（UE4SS Lua mod）。

扫描当前所在关卡里未打开的宝箱，在屏幕小悬浮窗上显示最近宝箱的距离与方向，同时把相同数据写入 `radar.txt`。不修改任何游戏对象。

### 功能
- 悬浮窗显示 `宝箱 12.3m ↘`（距离 + 屏幕方向）以及当前附近未开宝箱的数量
- 用鼠标拖动悬浮窗；双击关闭
- 随游戏自动启动，游戏进程退出后自动关闭（`ChestRadarOverlay.exe` 已包含，无需 Python）
- 每秒刷新一次
- 已打开的宝箱会被自动识别（模型切换为 Open 状态）并跳过

### 输出文件
`Binaries/Win64/ue4ss/Mods/ChestRadar/radar.txt`，每秒刷新：
```
NEAR=2763 ↘ COUNT=1 DX=-2154 DY=1731
#1 2766 -13256 4262
```
- `NEAR`：最近未开宝箱的水平距离（厘米，除以 100 为米）；`COUNT`：当前关卡未开宝箱数量
- 箭头：最近宝箱的屏幕方向
- `DX` / `DY`：世界坐标轴偏移（调试用）
- `#N dist X Y`：最多列出最近的 10 个宝箱的距离和世界坐标

### 安装
1. 先安装 UE4SS。
2. 把压缩包解压到游戏根目录 `Wandering_Sword/`（包含 `Wandering_Sword.exe` 的那一层），提示合并文件夹时选择合并/覆盖即可。
3. 启动游戏，mod 会自动加载；无需编辑 `mods.txt`（`enabled.txt` 已附带）。

安装位置为 `Binaries/Win64/ue4ss/Mods/ChestRadar/`。

### 需求
- 《逸剑风云决》Steam PC 版（开发/测试版本 1.24.32）
- 已安装 UE4SS 4.x（测试环境 UE4SS v4.0.0），并已放入游戏 `Binaries/Win64/ue4ss/`

### 卸载
删除 `Binaries/Win64/ue4ss/Mods/ChestRadar/` 整个文件夹即可。

### 署名 / Credits
- 作者 / Author：**elongou**
- 本 mod 免费分享，禁止倒卖。如果你付费购买了本 mod，请立即申请退款并向平台举报。

---

## Description (English)

A read-only chest locator mod (UE4SS Lua mod) for **Wandering Sword**.

It scans the current level for unopened treasure chests, shows the nearest one's distance and direction in a small on-screen overlay, and writes the same data to `radar.txt`. It never writes to any game object.

### Features
- Overlay shows `Chest 12.3m ↘` (distance + screen direction) and how many unopened chests are nearby
- Drag with the mouse; double-click to close
- Starts automatically with the game and exits when the game process is gone (`ChestRadarOverlay.exe` is bundled, no Python needed)
- Refreshes once per second
- Opened chests are detected automatically (their mesh switches to the Open variant) and skipped

### Output file
`Binaries/Win64/ue4ss/Mods/ChestRadar/radar.txt`, refreshed every second:
```
NEAR=2763 ↘ COUNT=1 DX=-2154 DY=1731
#1 2766 -13256 4262
```
- `NEAR`: horizontal distance (cm) to the nearest unopened chest (divide by 100 for meters); `COUNT`: number of unopened chests in the level
- Arrow: screen direction of the nearest chest
- `DX` / `DY`: raw world-axis offset (debug)
- `#N dist X Y`: up to 10 nearest chests with distance and world coordinates

### Installation
1. Install UE4SS first.
2. Extract the archive into your game root folder `Wandering_Sword/` (the folder that contains `Wandering_Sword.exe`) and allow merging/overwriting folders when asked.
3. Launch the game — the mod loads automatically. No `mods.txt` editing is needed (`enabled.txt` is included).

Installs to `Binaries/Win64/ue4ss/Mods/ChestRadar/`.

### Requirements
- Wandering Sword (Steam PC), developed/tested on game version 1.24.32
- UE4SS 4.x installed (tested with UE4SS v4.0.0) under `Binaries/Win64/ue4ss/`

### Uninstall
Delete the whole folder `Binaries/Win64/ue4ss/Mods/ChestRadar/`.

### Credits
- Author: **elongou**
- This mod is FREE and NOT FOR SALE. If you paid for it, you were scammed — please request a refund and report the seller.
