# FishingSpeed（钓鱼加速）

## 免费声明 / Free & Anti-Resale Notice

> 本 mod **免费分享，禁止倒卖**！如果你是通过付费购买的，说明你被倒卖了——请立即申请退款并向平台举报。
> **作者 / Author：elongou**
>
> This is a **FREE** fan-made mod by **elongou**. **NOT FOR SALE.** If you paid for it, you were scammed — please request a refund and report the seller.

《逸剑风云决》UE4SS Lua mod：钓鱼界面打开时把全局时间膨胀设为 `config.SPEED`（默认 2.0），关闭钓鱼界面后自动恢复 1.0，让抛竿 / 等待咬钩 / 收竿等流程按约 2 倍速度进行。

## 安装
1. 需要 UE4SS。把 `FishingSpeed` 文件夹放到 `Wandering_Sword/Binaries/Win64/ue4ss/Mods/`
2. 启动游戏即可（已附带 `enabled.txt`）

## 配置
编辑 `Scripts/config.lua`：`SPEED = 2.0`（1.0 = 原速，2.0 = 两倍速，3.0 = 三倍速）

## 原理
- Hook `JHNeoUIOpenFishingAction:HandleUICast` / `HandleUIClose` 判断钓鱼状态
- 每 500ms 检查一次时间膨胀并校正；非钓鱼状态下若膨胀值正好是设定值则恢复 1.0
- 只改世界时间膨胀，不写存档、不改游戏数据

## 适配版本
- 游戏 1.24.32

作者 / Author：elongou
