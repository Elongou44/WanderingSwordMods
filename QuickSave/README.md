# QuickSave


## 免费声明 / Free & Anti-Resale Notice

> 本 mod **免费分享，禁止倒卖**！如果你是通过付费购买的，说明你被倒卖了——请立即申请退款并向平台举报。
> **作者 / Author：elongou**
>
> This is a **FREE** fan-made mod by **elongou**. **NOT FOR SALE.** If you paid for it, you were scammed — please request a refund and report the seller.

按 **F5** 使用游戏自身 `USaveManager:SaveSlot` 快速保存到下一个手动存档位。

- 手动存档位：`0.sav` ~ `29.sav`（30 个）
- 自动存档位：`30.sav` ~ `59.sav`（不触碰）
- 策略：优先写入空的手动存档位；手动位全满后，只在“快速存档”生成的槽位中从游标循环覆盖
- **不会覆盖你自定义命名的存档**：只有存档名不是“快速存档 MM-DD HH:MM”格式的非空命名存档（手动命名 / 特殊存档）永不覆盖；自动存档位 `30.sav`~`59.sav` 同样永不触碰；若没有可用快速存档位则本次跳过并记日志
- 建议仍定期手动备份存档，避免任何意外损失
- 防止误触发：战斗中、对话/菜单/过场状态、保存冷却 2 秒、PlayerController 未就绪时不会保存
- 保存请求由游戏线程调用 `USaveManager:SaveSlot`；若上一次保存尚未落盘（返回 `false`），本次不会推进槽位游标
- 不弹屏幕提示（避免 `ClientMessage` 崩溃）；只写日志
- 快捷键和槽位可在 `Scripts/main.lua` 顶部 `CONFIG` 修改
- 状态和日志：本目录下 `quick_save_state.txt`、`quick_save.log`

安装后需要重启游戏一次加载新 mod；游戏内按 F5 测试，正常保存会在 `quick_save.log` 记录 `SAVED: slot=...`，并在存档界面出现对应手动存档。