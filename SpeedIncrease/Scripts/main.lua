-- ============================================================================
-- Faster Gameplay Toggle — SpeedIncrease (1.24.32 fix adaptation)
-- Original Author: PADEV (Nexus Mods, uploaded by ADAAMENTER) | Fix & Adaptation: elongou
-- 本 mod 免费分享，禁止倒卖！付费购买即是被倒卖，请立即申请退款并向平台举报。
-- This mod is FREE. NOT FOR SALE. If you paid for it, you were scammed — request a refund and report the seller.
-- ============================================================================
-- SpeedIncrease (Faster Gameplay Toggle) - patched for game 1.24.32
-- Click the in-game "x2" button: native battle speed becomes 2x, this mod bumps it to config.SPEED (5x).
-- Patch note: the original hook-based version (2025-07) no longer fires on current builds;
-- switched to polling the battle time manager (same approach as the Nexus community fix, 2026-08).

local DEFAULT_SPEED = 5.0
local config = { SPEED = DEFAULT_SPEED }
pcall(function()
    local c = require("config")
    if type(c) == "table" and type(c.SPEED) == "number" and c.SPEED > 0 then
        config = c
    end
end)
local MOD_NAME = "SpeedIncrease"
local CHECK_INTERVAL_MS = 500
local lastAppliedSpeed = nil

local function Log(message)
    print("[" .. MOD_NAME .. "] " .. tostring(message) .. "\n")
end

local function GetGameTimeManager()
    local manager = StaticFindObject("/Script/JH.Default__ManagerFuncLib")
    if not manager then return nil end
    local validOk, managerValid = pcall(function() return manager:IsValid() end)
    if not validOk or not managerValid then return nil end
    local timeOk, timeManager = pcall(function() return manager:GetGameTimeManager() end)
    if not timeOk or not timeManager then return nil end
    return timeManager
end

local function ApplyConfiguredSpeed()
    local timeManager = GetGameTimeManager()
    if not timeManager then return end
    local readOk, currentSpeed = pcall(function() return timeManager:GetGameTimeDilationInFight() end)
    if not readOk or type(currentSpeed) ~= "number" then return end
    if math.abs(currentSpeed - 2.0) < 0.01 then
        local writeOk, writeError = pcall(function() timeManager:SetGameTimeDilationInFight(config.SPEED, true) end)
        if writeOk then
            if lastAppliedSpeed ~= config.SPEED then
                Log("battle speed x2 -> x" .. tostring(config.SPEED))
                lastAppliedSpeed = config.SPEED
            end
        else
            Log("failed to set battle speed: " .. tostring(writeError))
        end
    elseif math.abs(currentSpeed - 1.0) < 0.01 then
        lastAppliedSpeed = nil
    end
end

Log("loaded, configured battle speed: x" .. tostring(config.SPEED))

LoopAsync(CHECK_INTERVAL_MS, function()
    ExecuteInGameThread(function()
        local ok, err = pcall(ApplyConfiguredSpeed)
        if not ok then Log("apply speed error: " .. tostring(err)) end
    end)
    return false
end)
