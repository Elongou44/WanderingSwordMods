# BagHighlight（背包更优装备高亮）

## 免费声明 / Free & Anti-Resale Notice

> 本 mod **免费分享，禁止倒卖**！如果你是通过付费购买的，说明你被倒卖了——请立即申请退款并向平台举报。
> **作者 / Author：elongou**
>
> This is a **FREE** fan-made mod by **elongou**. **NOT FOR SALE.** If you paid for it, you were scammed — please request a refund and report the seller.

《逸剑风云决》UE4SS Lua mod：打开队伍装备面板时，自动比较背包里同类型装备与当前角色的已装备属性，把更好的装备用游戏自带的 `IMG_Focus` 高亮标出来。

## 功能
- 只比较同类型装备：武器只在同武器系内比较，防具/饰品/坐骑与当前已装备的比较；该部位没有装备时直接视为更好
- 比较分数 = 基础属性合计（`itemdb.lua`）+ 装备实例附加属性（`Actions.Num`）
- 目标角色 = 装备面板当前显示的角色名（按姓名匹配队员）
- 只改 UI 高亮显隐，不写存档、不改游戏数据

## 安装
1. 需要 UE4SS。把整个 `BagHighlight` 文件夹放到 `Wandering_Sword/Binaries/Win64/ue4ss/Mods/`
2. 启动游戏即可（已附带 `enabled.txt`）

## 文件
- `Scripts/main.lua`：主逻辑（每秒检查一次界面状态）
- `Scripts/itemdb.lua`：物品属性/类型离线表
- `Scripts/npcnames.lua`：NPC 名称离线表

## 适配版本
- 游戏 1.24.32（游戏更新若改动 UI 控件名，本 mod 会失效但不影响游戏与存档）

作者 / Author：elongou
