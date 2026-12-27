# Wandering Sword Mods (《逸剑风云决》mod 合集)

本仓库收录我（**elongou**）为《逸剑风云决 / Wandering Sword》（Steam 版，游戏版本 1.24.32，UE4SS v4.x）制作或修复的 10 个 mod，每个 mod 一个独立文件夹，包含可直接安装的文件、说明文档与源码。

> **免费声明 / Free & Anti-Resale Notice**
> 本仓库所有内容 **免费分享，禁止倒卖**。如果你是通过付费购买的，说明你被倒卖了——请立即申请退款并向平台举报。
> All content here is **FREE** and **NOT FOR SALE**. If you paid for it, you were scammed — please request a refund and report the seller.

## Mod 列表

| # | 文件夹 | 功能简述 | 来源 / 署名 | 类型 |
|---|---|---|---|---|
| 1 | `QuestRadar` | 支线任务雷达：桌面悬浮窗按地图列出当前可接、进行中的支线 | 原创：elongou | UE4SS Lua + Overlay.exe |
| 2 | `ChestRadar` | 宝箱雷达：显示最近未开宝箱的距离和方向 | 原创：elongou | UE4SS Lua + Overlay.exe |
| 3 | `MJSZCourier` | 名剑山庄门口增加镖夫，驿站面板多一个花 100 文传送到名剑山庄的条目 | 原创：elongou | UE4SS Lua + pak（同包发布） |
| 4 | `BagHighlight` | 换装备时高亮同类型、属性更好的装备 | 原创：elongou | UE4SS Lua |
| 5 | `FishingSpeed` | 钓鱼流程加速（约 2 倍速，可配置） | 原创：elongou | UE4SS Lua |
| 6 | `FreeConsult` | 请教不花精力、无精力门槛（顺带钓鱼免费） | 原创：elongou | UE4SS Lua |
| 7 | `QuickSave` | F5 保存到下一个手动存档位，手动位满后只循环覆盖快速存档 | 原创：elongou | UE4SS Lua |
| 8 | `TeamSkillsViewer` | 独立存档配装器：按六类武学修改上阵角色技能槽并写回存档 | 原创：elongou | 独立 exe（含源码） |
| 9 | `SpeedIncrease` | 战斗内点 x2 后把战斗速度顶到 5 倍 | 原 mod「Faster Gameplay Toggle」作者：**PADEV**（Nexus mod 32）；失效修复与重打包：elongou | UE4SS Lua（修复版） |
| 10 | `Faster_Mounts_Fix_3_P` | 坐骑跑图加速（重打包的 Mount 表：世界地图 +3000、场景 +1500 左右） | 原 mod「Even Faster Mounts」作者：**Conjugated**（Nexus mod 21，灵感来自 Guku 的 Faster Mounts）；失效修复与重打包：elongou | pak 替换 |

- 原创 mod 作者：**elongou**
- 非原创 mod：原作者见上表；仅做失效修复 / 重打包，作者为 **elongou（修复）**
- 本项目非官方，与《逸剑风云决》开发团队无关。游戏本体资源版权归原作者所有，本仓库不包含任何从游戏中提取的原始资源文件。

## 安装方法

### UE4SS Lua mod（QuestRadar / ChestRadar / MJSZCourier / BagHighlight / FishingSpeed / FreeConsult / QuickSave / SpeedIncrease）

1. 确认游戏已安装 UE4SS（v4.x，Steam 版）。
2. 把对应 mod 文件夹整体复制到：
   `Wandering_Sword\Binaries\Win64\ue4ss\Mods\`
3. **MJSZCourier** 需额外把包内的 `Content\Paks\MJSZ_Gate_P.pak` 复制到：
   `Wandering_Sword\Content\Paks\`（与 Lua 同属一个 mod，需要一起安装）
4. 重启游戏生效。各 mod 的配置与详细说明见各自文件夹内的 `README.md`。

### pak mod（Faster_Mounts_Fix_3_P）

把 `Faster_Mounts_Fix_3_P.pak` 复制到 `Wandering_Sword\Content\Paks\`，重启游戏。

### 独立工具（TeamSkillsViewer）

无需安装，直接运行 `TeamSkillsViewer.exe`；命令行版为 `AGENT\TeamSkillsCLI.exe`。存档修改前请先备份存档。

## 目录结构

每个 mod 文件夹都是自包含、可单独下载安装的独立 mod：

- `README.md`（或 `README.txt`）：功能、安装、配置、注意事项
- `Scripts/`（Lua mod）：mod 源码，同时也是运行时加载的内容
- `source/`：构建 / 生成 / 打包脚本（部分需要本地解包的游戏数据才能重跑，仅作开源参考）
- `NEXUS_DESCRIPTION.md`：中英双语说明（Short Description / Description / Credits / Permissions），可直接复制到 Nexus Mods 页面
- `enabled.txt`：UE4SS mod 启用标记
- `QuestRadarOverlay.exe` / `ChestRadarOverlay.exe`：悬浮窗程序（源码在对应 `source/`）
- `TeamSkillsViewer/source/`：`team_skills.py` 等源码

## 构建说明

`QuestRadarOverlay.exe`、`ChestRadarOverlay.exe`、`TeamSkillsViewer.exe` 与 `TeamSkillsCLI.exe` 均为 PyInstaller 打包。完整依赖与构建命令见 [`BUILD.md`](BUILD.md)。

## 开源协议

- 由 **elongou** 原创的代码以 MIT 协议开源（见根目录 `LICENSE`）。
- `TeamSkillsViewer` 文件夹内另附其自身的 `LICENSE.txt`，以该文件为准。
- `SpeedIncrease`、`Faster_Mounts_Fix_3_P` 属于基于他人原 mod 的修复 / 重打包，版权归原作者（PADEV / Conjugated）所有，请同时遵守原 mod 页面的使用条款；发布或二次分发前请先取得原作者许可。
- 任何二次分发请保留本免费声明与作者署名，禁止倒卖。