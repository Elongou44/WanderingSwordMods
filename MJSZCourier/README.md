# MJSZCourier（名剑山庄驿站）


## 免费声明 / Free & Anti-Resale Notice

> 本 mod **免费分享，禁止倒卖**！如果你是通过付费购买的，说明你被倒卖了——请立即申请退款并向平台举报。
> **作者 / Author：elongou**
>
> This is a **FREE** fan-made mod by **elongou**. **NOT FOR SALE.** If you paid for it, you were scammed — please request a refund and report the seller.

为《逸剑风云决》在名剑山庄门口提供原版镖夫入口，并在原版驿站面板「中原」分组下新增可点击的「名剑山庄驿站」条目。

## 功能

- 名剑山庄门口 NPC 使用原版镖夫外观与对话入口。
- 打开原版驿站面板时，在「中原」标题下显示「名剑山庄驿站」。
- 点击条目扣除 100 文，传送到名剑山庄 `LV_MJSZ_P`（MapId=1005，落点 4300, 11990, 588）。
- 保留原版 15 个驿站；不使用快捷键、不使用轮询。

## 安装

需要先安装 UE4SS。将压缩包内容按以下结构放入游戏根目录（`Wandering_Sword`）：

- `Content/Paks/MJSZ_Gate_P.pak` → `Content/Paks/MJSZ_Gate_P.pak`
- `enabled.txt` → `Binaries/Win64/ue4ss/Mods/MJSZCourier/enabled.txt`
- `Scripts/main.lua` → `Binaries/Win64/ue4ss/Mods/MJSZCourier/Scripts/main.lua`

## 重要提示（可能导致卡关 / 死档）

- 本 mod 的驿站和门口镖夫是**非正常流程的传送入口**，请把它当作正常游玩时的便利功能，**不要为了作弊、跳关而专门开启/使用**。
- 通过传送提前进入名剑山庄、或跳过原本的剧情步骤，可能导致任务状态错乱、剧情无法触发，严重时会出现卡关甚至死档。
- **强烈建议在正常剧情抵达名剑山庄后再使用**，并在传送前手动备份存档；因跳过剧情使用造成的问题请自行承担风险。

## 卸载

删除以下文件即可：

- `Content/Paks/MJSZ_Gate_P.pak`
- `Binaries/Win64/ue4ss/Mods/MJSZCourier/`

## 文件

- `Scripts/main.lua`：UE4SS Lua 脚本
- `enabled.txt`：UE4SS 启用标记
- `Content/Paks/MJSZ_Gate_P.pak`：名剑山庄门口镖夫补丁

日志：`Binaries/Win64/ue4ss/Mods/MJSZCourier/mjsz_courier.log`。