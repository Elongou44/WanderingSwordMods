-- ============================================================================
-- QuickSave — F5 快速存档 / Quick Save
-- 作者 / Author: elongou
-- 本 mod 免费分享，禁止倒卖！付费购买即是被倒卖，请立即申请退款并向平台举报。
-- This mod is FREE. NOT FOR SALE. If you paid for it, you were scammed — request a refund and report the seller.
-- ============================================================================
-- QuickSave: press hotkey to save to the next manual slot in a ring.
-- Manual slots in Wandering Sword are 0..29 (30 slots total); auto slots are 30..59.
-- Uses the game's own USaveManager:SaveSlot so SaveGameList/Steam Cloud metadata stays valid.

local _ue_ok, UEHelpers = pcall(require, "UEHelpers")
if not _ue_ok or not UEHelpers then
    print("[QuickSave] UEHelpers not found - please reinstall/update UE4SS (shared module missing). Mod disabled.\n")
    return
end

local CONFIG = {
    KEY = Key.F5,              -- hotkey; change to Key.F6 etc. if it conflicts
    SLOT_START = 0,            -- first manual save slot
    SLOT_COUNT = 30,           -- manual slots: 0..29
    SAVE_NAME_PREFIX = "快速存档",
    COOLDOWN_SEC = 2.0,
    DRY_RUN = false,          -- true = only log the target slot, do not write a save
}

-- Resolve this mod's folder so state/log live beside the mod.
local MOD_DIR = "."
do
    local ok, info = pcall(function() return debug.getinfo(1, "S") end)
    local src = ok and info and info.source or ""
    src = tostring(src):gsub("^@", "")
    local dir = src:match("^(.*)[/\\]Scripts[/\\][^/\\]+$") or src:match("^(.*)[/\\][^/\\]+$")
    if dir and #dir > 0 then MOD_DIR = dir end
end
local STATE_FILE = MOD_DIR .. "/quick_save_state.txt"
local LOG_FILE = MOD_DIR .. "/quick_save.log"

local last_save_at = -100
local busy = false

local function log(msg)
    local line = string.format("[%s] %s\n", os.date("%Y-%m-%d %H:%M:%S"), tostring(msg))
    local f = io.open(LOG_FILE, "a")
    if f then
        f:write(line)
        f:close()
    end
    print("[QuickSave] " .. tostring(msg) .. "\n")
end

local function read_cursor()
    local f = io.open(STATE_FILE, "r")
    if not f then return nil end
    local s = f:read("*a")
    f:close()
    local n = tonumber((s or ""):match("%d+"))
    if n and n >= CONFIG.SLOT_START and n < CONFIG.SLOT_START + CONFIG.SLOT_COUNT then
        return n
    end
    return nil
end

local function write_cursor(slot)
    local f = io.open(STATE_FILE, "w")
    if f then
        f:write(tostring(slot) .. "\n")
        f:close()
    end
end

local function get_manager_func_lib()
    local ok, mf = pcall(StaticFindObject, "/Script/JH.Default__ManagerFuncLib")
    if ok and mf then return mf end
    return nil
end

local function is_valid_obj(obj)
    if obj == nil then return false end
    local ok, valid = pcall(function() return obj:IsValid() end)
    if ok then return valid == true end
    return true
end

local function fstr(v)
    if v == nil then return "" end
    local ok, s = pcall(function() return v:ToString() end)
    if ok then return tostring(s) end
    return tostring(v)
end

-- QuickSave-generated names look like "快速存档 12-25 21:56".
-- Any other non-empty SaveGameName is treated as a user-named special save and is never overwritten.
local function is_quick_save_name(name)
    if name == nil or name == "" then return false end
    local prefix = CONFIG.SAVE_NAME_PREFIX
    local esc = prefix:gsub("([%^%$%(%)%%%.%[%]%*%+%-%?])", "%%%1")
    return name:match("^" .. esc .. " %d%d%-%d%d %d%d:%d%d") ~= nil
end

-- Returns { empty, protected, name } when SaveGameConfig is readable, nil when unknown.
local function slot_info(sm, slot)
    local ok, info = pcall(function()
        local cfg = sm.GameSaveConfig
        if not cfg or not is_valid_obj(cfg) then return nil end
        local list = cfg.SaveGameList
        if not list then return nil end
        local item = list[slot + 1] -- UE4SS TArray is 1-based
        if not item then return { empty = true, protected = false, name = "" } end
        local name = fstr(item.SaveGameName)
        local map = fstr(item.MapName)
        local empty = (name == "" and map == "")
        return {
            empty = empty,
            protected = (not empty) and (not is_quick_save_name(name)),
            name = name,
        }
    end)
    if ok and type(info) == "table" then return info end
    return nil
end

local function choose_slot(sm)
    local cursor = read_cursor() or CONFIG.SLOT_START
    local saw_unknown = false
    local fallback = nil
    -- Fill empty manual slots first (cursor order); when full, overwrite the first
    -- non-protected slot from cursor. Named special saves are skipped entirely.
    for i = 0, CONFIG.SLOT_COUNT - 1 do
        local slot = CONFIG.SLOT_START + ((cursor - CONFIG.SLOT_START + i) % CONFIG.SLOT_COUNT)
        local info = slot_info(sm, slot)
        if not info then
            saw_unknown = true
        elseif info.protected then
            -- user-named special save: never overwrite
        elseif info.empty then
            return slot
        elseif not fallback then
            fallback = slot
        end
    end
    if saw_unknown then
        -- Never guess a slot and risk overwriting an existing save.
        return nil, "无法读取存档槽位状态"
    end
    if fallback then return fallback end
    return nil, "没有可用的快速存档槽位（已命名存档均已保护）"
end

local function next_cursor(slot)
    return CONFIG.SLOT_START + ((slot - CONFIG.SLOT_START + 1) % CONFIG.SLOT_COUNT)
end

local function can_save_now(mf)
    local okf, fighting = pcall(function() return mf:IsFighting() end)
    if okf and fighting == true then
        return false, "战斗中不能存档"
    end
    local oks, scene = pcall(function() return mf:IsSceneWorldType() end)
    if oks and scene == false then
        return false, "当前不在场景世界"
    end
    local okp, pc = pcall(function() return mf:GetPlayerController(0) end)
    if not okp or not is_valid_obj(pc) then
        return false, "PlayerController 未就绪"
    end
    local okui, ui = pcall(FindFirstOf, "JHNeoUISubsystem")
    if not okui or not ui then
        local okcdo, cdo = pcall(StaticFindObject, "/Script/JH.Default__JHNeoUISubsystem")
        if okcdo then ui = cdo end
    end
    if ui then
        -- IsInDefaultStatus() is false during normal field gameplay on this build;
        -- ShouldDisableInput() is the actual modal/dialogue/menu input lock flag.
        local okd, disabled = pcall(function() return ui:ShouldDisableInput() end)
        if okd and disabled == true then
            return false, "当前处于菜单/对话/过场状态"
        end
    end
    return true
end

local function do_quick_save()
    if busy then return end
    local now = os.clock()
    if now - last_save_at < CONFIG.COOLDOWN_SEC then return end
    busy = true

    local ok, err = pcall(function()
        local mf = get_manager_func_lib()
        if not mf then log("FAIL: ManagerFuncLib not found"); return end
        local okm, sm = pcall(function() return mf:GetSaveManager() end)
        if not okm or not is_valid_obj(sm) then log("FAIL: SaveManager not available"); return end

        local allowed, reason = can_save_now(mf)
        if not allowed then
            log("BLOCK: " .. tostring(reason))
            return
        end

        local slot, slot_err = choose_slot(sm)
        if not slot then
            log("FAIL: " .. tostring(slot_err or "无法选择存档槽位"))
            return
        end
        local name = CONFIG.SAVE_NAME_PREFIX .. " " .. os.date("%m-%d %H:%M")
        if CONFIG.DRY_RUN then
            log(string.format("DRY_RUN: next slot=%d name=%s", slot, name))
        else
            local oks, accepted = pcall(function() return sm:SaveSlot(slot, false, name) end)
            if not oks then
                log(string.format("FAIL: SaveSlot(%d) error: %s", slot, tostring(accepted)))
                return
            end
            -- SaveSlot returns false when a previous save is still pending; don't move the cursor then.
            if accepted ~= true then
                log(string.format("BUSY: SaveSlot(%d) rejected (previous save pending?)", slot))
                return
            end
            write_cursor(next_cursor(slot))
            last_save_at = os.clock()
            log(string.format("SAVED: slot=%d (%d.sav) name=%s", slot, slot, name))
        end
    end)
    if not ok then log("FAIL: unexpected error: " .. tostring(err)) end
    busy = false
end

local function init()
    local mf = get_manager_func_lib()
    log(string.format("init: key=F5 slots=%d..%d dry_run=%s manager=%s",
        CONFIG.SLOT_START, CONFIG.SLOT_START + CONFIG.SLOT_COUNT - 1,
        tostring(CONFIG.DRY_RUN), tostring(mf ~= nil)))
    local ok, berr = pcall(function()
        RegisterKeyBind(CONFIG.KEY, function()
            ExecuteInGameThread(function() do_quick_save() end)
        end)
    end)
    if not ok then log("FAIL: RegisterKeyBind: " .. tostring(berr)) end
end

init()
