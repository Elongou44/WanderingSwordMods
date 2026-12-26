# ChestRadar


## 免费声明 / Free & Anti-Resale Notice

> 本 mod **免费分享，禁止倒卖**！如果你是通过付费购买的，说明你被倒卖了——请立即申请退款并向平台举报。
> **作者 / Author：elongou**
>
> This is a **FREE** fan-made mod by **elongou**. **NOT FOR SALE.** If you paid for it, you were scammed — please request a refund and report the seller.

A read-only chest locator mod for **Wandering Sword** (UE4SS Lua mod).

It scans the current level for unopened treasure chests, shows the nearest one's
distance + direction in a small on-screen overlay, and writes the same data to
`radar.txt`. It never writes to any game object.

## Install

1. Copy the whole `ChestRadar` folder into:
   `Wandering_Sword/Binaries/Win64/ue4ss/Mods/`
2. Start the game.

That's it. No extra software needed, no `mods.txt` editing needed:

- `enabled.txt` is included, so UE4SS loads the mod automatically.
- The overlay (`ChestRadarOverlay.exe`) starts by itself when the game starts,
  and closes by itself when the game exits.

## Overlay

- Shows `宝箱 12.3m ↘` (distance in meters + screen direction) and how many
  unopened chests are nearby.
- Draggable with the mouse; double-click to close it manually.
- Automatically exits when the game process is gone.

## Output file

`Mods/ChestRadar/radar.txt`, refreshed every second:

```
NEAR=2763 ↘ COUNT=1 DX=-2154 DY=1731
#1 2766 -13256 4262
```

- `NEAR` — horizontal distance (cm) to the nearest unopened chest; `COUNT` — number of unopened chests in the level
- arrow — screen direction of the nearest chest
- `DX` / `DY` — raw world-axis offset (debug)
- `#N dist X Y` — up to 10 nearest chests, distance and world coordinates

Opened chests are detected (mesh switches to the `Open` variant) and skipped.

## Notes

- Requires UE4SS (tested on UE4SS v4.0.0, game 1.24.32).
- Distance is in Unreal units (cm); divide by 100 for meters.
- The overlay exe is self-contained (no Python installation required).
