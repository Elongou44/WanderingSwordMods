# FreeConsult（请教免费 / 不扣精力）

## 免费声明 / Free & Anti-Resale Notice

> 本 mod **免费分享，禁止倒卖**！如果你是通过付费购买的，说明你被倒卖了——请立即申请退款并向平台举报。
> **作者 / Author：elongou**
>
> This is a **FREE** fan-made mod by **elongou**. **NOT FOR SALE.** If you paid for it, you were scammed — please request a refund and report the seller.

《逸剑风云决》UE4SS Lua mod：确认请教前临时给玩家当前精力 +60 以通过「精力 ≥ 60」门槛，请教动作结束后把精力还原回请教前的数值，实现请教不消耗精力。

## 安装
1. 需要 UE4SS。把 `FreeConsult` 文件夹放到 `Wandering_Sword/Binaries/Win64/ue4ss/Mods/`
2. 启动游戏即可（已附带 `enabled.txt`）

## 说明
- Hook `JHNeoUIConsultVM:HandleConsultConfirm`（前 +60、后还原），无轮询
- Lua 版自身即可生效；原配套的 `VigorFree_P.pak`（另一条改蓝图把请教消耗清零 + 钓鱼免费的旧方案）为可选项
- 日志：`Mods/FreeConsult/free_consult_log.txt`
- 适配版本：游戏 1.24.32；若请教消耗被游戏改动，需要同步修改 `Scripts/main.lua` 里的 `COST = 60.0`

作者 / Author：elongou
