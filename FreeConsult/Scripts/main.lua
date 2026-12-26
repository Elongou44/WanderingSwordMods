-- ============================================================================
-- FreeConsult — 请教免费 / Free Consult
-- 作者 / Author: elongou
-- 本 mod 免费分享，禁止倒卖！付费购买即是被倒卖，请立即申请退款并向平台举报。
-- This mod is FREE. NOT FOR SALE. If you paid for it, you were scammed — request a refund and report the seller.
-- ============================================================================
-- FreeConsult: make consult (请教) free.
-- Finds the player's own attribute set (TeamInfo.NpcId == 0) and pre-credits JingLi +60
-- right before HandleConsultConfirm, then settles back to the pre-call value afterwards.
-- Never touches MaxJingLi. Log is outside Scripts/ so writing it does not trigger auto-reload.

local SRC = debug.getinfo(1, "S").source:sub(2)
local DIR = SRC:match("^(.*)[/\\][^/\\]+$") or "."
local LOG = DIR .. "/../free_consult_log.txt"
local COST = 60.0

local function log(msg)
    local f = io.open(LOG, "a")
    if f then f:write(tostring(msg) .. "\n"); f:close() end
end

local function fullname(o)
    if not o then return "<nil>" end
    local ok, n = pcall(function() return o:GetFullName() end)
    if ok then return n end
    return "<err>"
end

local function read_num(v)
    if type(v) == "number" then return v end
    local ok, n = pcall(function() return tonumber(v) end)
    if ok and n then return n end
    ok, n = pcall(function() return tonumber(v:get()) end)
    if ok and n then return n end
    return nil
end

local function read_jingli(set)
    local ok, d = pcall(function() return set.JingLi end)
    if not ok or not d then return nil, nil end
    return read_num(d.CurrentValue), read_num(d.BaseValue)
end

local function write_jingli(set, cur, base)
    local ok, d = pcall(function() return set.JingLi end)
    if not ok or not d then return false end
    local ok1 = pcall(function() d.CurrentValue = cur end)
    local okb = true
    if base ~= nil then okb = pcall(function() d.BaseValue = base end) end
    return ok1 and okb
end

-- Player is the team member with NpcId == 0 (verified runtime: player TeamInfo.NpcId == 0).
local function find_player_set()
    local ok, list = pcall(FindAllOf, "JHAttributeSet")
    if not ok or not list then return nil, 0 end
    local found, count = nil, 0
    for _, obj in pairs(list) do
        local nm = fullname(obj)
        if not nm:find("Default__") then
            local outer = nil
            pcall(function() outer = obj:GetOuter() end)
            if outer then
                local okid, npcId = pcall(function() return outer.NpcId end)
                if okid and type(npcId) == "number" and npcId == 0 then
                    count = count + 1
                    if not found then found = obj end
                end
            end
        end
    end
    return found, count
end

local saved = nil

local function pre(Context)
    local set, count = find_player_set()
    if not set then
        log("pre: player set not found (count=" .. tostring(count) .. ")")
        return
    end
    local cur, base = read_jingli(set)
    if cur == nil then
        log("pre: player set " .. fullname(set) .. " has no JingLi")
        return
    end
    saved = { set = set, cur = cur, base = base, name = fullname(set) }
    local okw = write_jingli(set, cur + COST, (base or cur) + COST)
    local after = read_jingli(set)
    log(string.format("pre: player(%d) %s JingLi %.2f -> credited %s (ok=%s)", count, fullname(set), cur, tostring(after), tostring(okw)))
end

local function post(Context)
    if not saved then return end
    local s = saved
    saved = nil
    local now = read_jingli(s.set)
    local okw = write_jingli(s.set, s.cur, s.base)
    local after = read_jingli(s.set)
    log(string.format("post: %s JingLi now=%.2f -> settled to %s (ok=%s)", s.name, now or -1, tostring(after), tostring(okw)))
end

log("=== FreeConsult load (player-set pre-credit) ===")
local pset, pcount = find_player_set()
log("player lookup: count=" .. tostring(pcount) .. " set=" .. fullname(pset))
if pset then log("player JingLi now=" .. tostring((read_jingli(pset)))) end
local ok, err = pcall(RegisterHook, "/Script/JH.JHNeoUIConsultVM:HandleConsultConfirm", pre, post)
log("hook /Script/JH.JHNeoUIConsultVM:HandleConsultConfirm ok=" .. tostring(ok) .. " err=" .. tostring(err))