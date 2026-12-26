-- ============================================================================
-- FishingSpeed — 钓鱼加速 / Fishing Speed
-- 作者 / Author: elongou
-- 本 mod 免费分享，禁止倒卖！付费购买即是被倒卖，请立即申请退款并向平台举报。
-- This mod is FREE. NOT FOR SALE. If you paid for it, you were scammed — request a refund and report the seller.
-- ============================================================================
-- FishingSpeed: 钓鱼过程加速
-- 原理：钓鱼界面打开时，用全局时间膨胀（SetGlobalTimeDilation）把世界时钟调快，
--       抛竿 / 等待咬钩 / 收竿等依赖世界时间的流程随之加速；关闭钓鱼界面后恢复 1.0。
-- 检测方式：Hook 钓鱼动作的抛竿（HandleUICast）与关闭（HandleUIClose）事件，与 AutoFish 同源，已验证可用。
-- v2：去掉 UI 存在性兜底（该 UI 对象离开钓鱼后可能仍存在导致误判），非钓鱼状态下若 dilation 仍是 SPEED 则恢复 1.0。
local _ue_ok, UEHelpers = pcall(require, "UEHelpers")
if not _ue_ok or not UEHelpers then
    print("[FishingSpeed] UEHelpers not found - please reinstall/update UE4SS (shared module missing). Mod disabled.\n")
    return
end

local MOD_NAME = "FishingSpeed"
local POLL_MS = 500

local config = { SPEED = 2.0 }
pcall(function()
    local c = require("config")
    if type(c) == "table" and type(c.SPEED) == "number" then config = c end
end)

local function Log(msg)
    print("[" .. MOD_NAME .. "] " .. tostring(msg) .. "\n")
end

local inFishing = false

-- 钓鱼开始：抛竿
pcall(function()
    RegisterHook("/Script/JH.JHNeoUIOpenFishingAction:HandleUICast", function(Context)
        inFishing = true
    end)
end)
-- 钓鱼结束：关闭钓鱼界面
pcall(function()
    RegisterHook("/Script/JH.JHNeoUIOpenFishingAction:HandleUIClose", function(Context)
        inFishing = false
    end)
end)

local function GetDilation(gs, ctx)
    local ok, v = pcall(function() return gs:GetGlobalTimeDilation(ctx) end)
    if ok and type(v) == "number" then return v end
    return nil
end

local function SetDilation(gs, ctx, v)
    local ok, err = pcall(function() gs:SetGlobalTimeDilation(ctx, v) end)
    return ok, err
end

local function Tick()
    local gs = UEHelpers.GetGameplayStatics()
    if not gs then return end
    local ctx = UEHelpers.GetWorldContextObject()
    if not ctx then return end

    local cur = GetDilation(gs, ctx)
    if cur == nil then return end

    if inFishing then
        if math.abs(cur - config.SPEED) > 0.01 then
            local ok, err = SetDilation(gs, ctx, config.SPEED)
            if ok then
                Log("fishing -> dilation " .. tostring(config.SPEED))
            else
                Log("set failed: " .. tostring(err))
            end
        end
    else
        -- 非钓鱼状态：只有当前值正好是我们设的 SPEED 时才恢复 1.0（不干扰游戏自己的过场时间缩放）
        if math.abs(cur - config.SPEED) < 0.01 then
            local ok = SetDilation(gs, ctx, 1.0)
            if ok then Log("not fishing -> dilation 1.0") end
        end
    end
end

Log("loaded (speed=" .. tostring(config.SPEED) .. ")")

LoopAsync(POLL_MS, function()
    ExecuteInGameThread(function()
        local ok, err = pcall(Tick)
        if not ok then Log("tick error: " .. tostring(err)) end
    end)
    return false
end)
