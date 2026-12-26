-- ============================================================================
-- QuestRadar — 支线任务雷达 / Side-Quest Radar
-- 作者 / Author: elongou
-- 本 mod 免费分享，禁止倒卖！付费购买即是被倒卖，请立即申请退款并向平台举报。
-- This mod is FREE. NOT FOR SALE. If you paid for it, you were scammed — request a refund and report the seller.
-- ============================================================================
-- QuestRadar: READ-ONLY side-quest availability locator.
-- Runtime discovery: reads the game's Quests DataTable, collects every side-quest root
-- (OwnerQuestId == 0, Name starts with "【支线】") and its talk-step children (rows that
-- carry RequestNPCIds). Availability is decided by the game itself:
--   root  GetQuestStep == 0   -> side quest not started / not finished
--   child GetQuestStep == 0   -> dialogue step idle
--   QuestManager:CanRequest   -> game's own requirement check (PreQuest/NoQuest/Money/
--                                Item/Friendliness/... all evaluated by the game)
-- If the Quests DataTable is not found, falls back to the offline baked questdata.lua list
-- (still using CanRequest when available).
-- Writes per-map availability to quest_radar.txt in this mod's folder. No writes to any game object.
local _ue_ok, UEHelpers = pcall(require, "UEHelpers")
if not _ue_ok or not UEHelpers then
    print("[QuestRadar] UEHelpers not found - please reinstall/update UE4SS (shared module missing). Mod disabled.\n")
    return
end
package.loaded["questdata"] = nil
package.loaded["mapdata"] = nil
local baked = require("questdata") -- offline fallback list only
local md = require("mapdata")
-- Generic event side-quest rules (auto-built from map triggers + wiki rules).
local eventRules = nil
do
    local ok, er = pcall(function()
        package.loaded["event_rules"] = nil
        return require("event_rules")
    end)
    if ok and type(er) == "table" then eventRules = er.rules or er end
end
-- Scene events without Quests rows (pickup/auto-cutscene etc).
local sceneEvents = {}
do
    local ok, se = pcall(function()
        package.loaded["scene_events"] = nil
        return require("scene_events")
    end)
    if ok and type(se) == "table" and type(se.events) == "table" then
        sceneEvents = se.events
    end
end

-- Default location for whole task categories (used only when NPC/desc/asset yield nothing).
local CATEGORY_DEFAULT_MAP = {
    ["姑苏灯会"] = "姑苏夜市",
    ["门派日常"] = "武当派",
}
-- 姑苏灯会支线实际发生在独立子地图 LV_32_P3「姑苏夜市」，NPC 表里误挂在姑苏城/武当派等主城。
local NIGHT_MARKET_QUESTS = {
    [11427] = true, [11431] = true,
    [11441] = true, [11447] = true, [11461] = true,
}
-- 11420【姑苏灯会】猜灯谜 是主线 5401-5406 的剧情驱动行（带主线标签的内部 root，从未以可接支线出现），不是可领支线。
local IGNORE_SIDE_ROOTS = {
    [11420] = true,  -- 猜灯谜：主线内部步骤，无独立对话入口
    [12433] = true,  -- 故人1：空描述占位行，与真实支线 12435 故人 重复，NPC 5003 多地图会误判为黎城
    [11500] = true,  -- 船夫坐船传送：RQuest 服务交互（11501/11502），不是隐藏任务
}
-- Root quests auto-completed by another quest's Blueprint (cross-root FinishQuest):
-- not acceptable from any NPC/trigger; scan-generated from quest blueprints.
do
    local ok, ar = pcall(require, "auto_reward_roots")
    if ok and type(ar) == "table" then
        for rid in pairs(ar) do
            IGNORE_SIDE_ROOTS[rid] = true
        end
    end
end
-- Island exploration / collectible tracker roots: the game keeps their root step at 1
-- even after the chest/book is obtained, so they are not real side-quests in progress.
local WIP_IGNORE_ROOTS = {
    [28790] = true, -- 暮霞岛
    [28800] = true, -- 凌波仙子手札下册
    [28810] = true, -- 蟹岛
    [28820] = true, -- 霹雳岛
    [28830] = true, -- 霓光岛
}
local questNames = {}
local ITEM_NAMES = { [10360] = "白虎牌", [10371] = "秋海棠" }

local REQ_CODE_NAME = {
    [1] = "Item", [4] = "PreQuest", [6] = "Friendliness",
    [11] = "NoQuest", [12] = "Money", [17] = "TeamMember",
    [14] = "Friendliness",
}
local REQ_STR_CODE = {
    Item = 1, PreQuest = 4, Friendliness = 6, NoQuest = 11, Money = 12,
    TeamMember = 17, InTeam = 17,
}
local function req_type_name(v)
    local s = tostring(v)
    local name = s:match("::([%w_]+)") or s
    local n = tonumber(name)
    if n then return REQ_CODE_NAME[n] or n end
    return name
end
local function req_type_code(r)
    local t = r.t
    if type(t) == "number" then return t end
    return REQ_STR_CODE[t] or 0
end
local function req_is(r, name)
    return r.t == name or r.t == REQ_STR_CODE[name]
end
local function map_display_name(lv)
    if type(lv) ~= "string" then return nil end
    local n = md.maps and md.maps[lv]
    if type(n) ~= "string" or n == "" then return nil end
    if n:match("^LV_") then return nil end
    return n
end

-- Generic map resolution (one map per quest = where the quest is accepted):
-- 1) NPC location table  2) quest description text  3) quest-linked map assets as last resort.
-- Returns map name + source tag, so inferred maps can be marked in the UI.
local function resolve_maps(e)
    local desc = e.desc or ""
    -- Some dialogue steps only carry FinishNPCIds (e.g. 30152 “与道微交谈前往绮罗筵”
    -- has no RequestNPCIds). The finishing NPC is still the authoritative map anchor.
    local locNpc = e.npc or e.finNpc
    if NIGHT_MARKET_QUESTS[e.root] or NIGHT_MARKET_QUESTS[e.qid] then
        return "姑苏夜市", "game"
    end
    -- Category tags are more reliable than narrative description text (e.g. a Wudang
    -- daily whose story mentions 玄火教 must still be listed under 武当派).
    local earlyTag = type(e.name) == "string" and e.name:match("^【(.-)】") or nil
    local earlyCatMap = earlyTag and CATEGORY_DEFAULT_MAP[earlyTag] or nil
    if earlyCatMap then return earlyCatMap, "wiki" end
    local qm = md.questMaps[e.qid] or md.questMaps[e.root]
    local pick, source = nil, "unknown"

    -- 1) NPC location (most reliable: where the giver stands)
    local nmaps = md.npcMaps[locNpc]
    if nmaps and #nmaps > 0 then
        if #nmaps == 1 then
            pick = map_display_name(nmaps[1])
            source = "npc"
        else
            local function npc_pick_from(desc_check)
                for _, lv in ipairs(nmaps) do
                    local n = map_display_name(lv)
                    if n and (desc_check == nil or desc_check:find(n, 1, true)) then
                        return n
                    end
                end
            end
            -- Category default map (e.g. 门派日常 -> 武当派) wins when the NPC also
            -- appears in another map but the quest description names none.
            local tag = type(e.name) == "string" and e.name:match("^【(.-)】") or nil
            local defMap = tag and CATEGORY_DEFAULT_MAP[tag] or nil
            local matchedDesc = npc_pick_from(desc)
            if not matchedDesc and defMap then
                for _, lv in ipairs(nmaps) do
                    if map_display_name(lv) == defMap then
                        pick = defMap
                        break
                    end
                end
            end
            pick = pick or npc_pick_from(desc)
            -- Prefer maps where the NPC is actually placed as a scene actor.
            -- This breaks ties when the description names no map (e.g. 道微 has legacy
            -- candidates 和璞山庄/武当派 but is only actually placed in 武当派).
            if not pick then
                local placed = md.npcPlaced and md.npcPlaced[locNpc]
                if placed and #placed > 0 then
                    local pset = {}
                    for _, lv in ipairs(placed) do pset[lv] = true end
                    for _, lv in ipairs(nmaps) do
                        if pset[lv] then
                            pick = map_display_name(lv)
                            if pick then break end
                        end
                    end
                end
            end
            -- Several NPC locations: prefer one that is also a quest-linked map (e.g. 元启 is
            -- listed in 天剑宗 and 武当派, while quest 14186 is linked to LV_WuDang_P -> 武当派)
            if not pick then
                local qmaps = md.questMaps[e.qid] or md.questMaps[e.root]
                if qmaps then
                    local qset = {}
                    for _, lv in ipairs(qmaps) do qset[lv] = true end
                    for _, lv in ipairs(nmaps) do
                        if qset[lv] then
                            pick = map_display_name(lv)
                            if pick then break end
                        end
                    end
                end
            end
            if not pick then
                pick = map_display_name(nmaps[1])
            end
            source = "npc"
        end
    end

    -- 2) description text: map name near the NPC name, else first mentioned
    if not pick and desc ~= "" then
        local best, bestScore = nil, 1e9
        local npcName = md.npcNames[locNpc]
        local npcPos = npcName and desc:find(npcName, 1, true) or nil
        for _, name in pairs(md.maps) do
            if type(name) == "string" and #name >= 2 and not name:match("^LV_") then
                local p = desc:find(name, 1, true)
                if p then
                    local score = p
                    if npcPos and p > npcPos - 14 and p <= npcPos then
                        score = npcPos - p + 1000
                    end
                    if score < bestScore then
                        bestScore, best = score, name
                    end
                end
            end
        end
        if not best then
            for token, full in pairs(md.aliases or {}) do
                if desc:find(token, 1, true) then
                    best = full
                    break
                end
            end
        end
        pick = best
        if pick then source = "desc" end
    end

    -- 3) last resort: quest-linked map assets
    -- Only use this when the candidates point to one display map. A root can own a whole
    -- multi-chapter chain whose descendant assets span dozens of maps; arbitrarily taking
    -- the first LV (e.g. 30150 绮罗筵 -> LV_408_P 一线天) assigns unrelated maps.
    if not pick and qm and #qm > 0 then
        local chosen = nil
        if #qm == 1 then
            chosen = qm[1]
        else
            -- Prefer the map whose name is part of the NPC's name when it disambiguates.
            local npcName = md.npcNames[locNpc]
            if npcName and #npcName > 0 then
                local bestLen = 0
                for _, lv in ipairs(qm) do
                    local n = md.maps[lv]
                    if n and #n >= 2 and #n > bestLen and npcName:find(n, 1, true) then
                        chosen, bestLen = lv, #n
                    end
                end
            end
            if not chosen then
                local onlyName, differs = nil, false
                for _, lv in ipairs(qm) do
                    local n = map_display_name(lv) or ""
                    if onlyName == nil then onlyName = n
                    elseif n ~= onlyName then differs = true; break end
                end
                if not differs and onlyName and onlyName ~= "" then chosen = qm[1] end
            end
        end
        if chosen then
            pick = map_display_name(chosen)
            source = "asset"
        end
    end
    if not pick and e.name then
        local tag = e.name:match("^【(.-)】")
        local cm = tag and CATEGORY_DEFAULT_MAP[tag]
        if cm then pick, source = cm, "wiki" end
    end
    if pick and pick:match("^LV_") then pick = nil end
    return pick or "未知地图", source
end

-- Last-resort generic inference: a quest description mentions a known NPC name
-- (e.g. 道妙/元疆/卫霍/王钧) -> use that NPC's known map when map/NPC/asset data is absent.
local function resolve_npc_mentions(text)
    if not text or text == "" then return nil end
    local bestPos, bestLen, bestMap = nil, 0, nil
    for id, nm in pairs(md.npcNames or {}) do
        if type(nm) == "string" and #nm >= 2 then
            local p = text:find(nm, 1, true)
            if p then
                local maps = md.npcMaps and md.npcMaps[id]
                if maps and #maps > 0 then
                    local m = md.maps[maps[1]] or maps[1]
                    if (not bestPos) or p < bestPos or (p == bestPos and #nm > bestLen) then
                        bestPos, bestLen, bestMap = p, #nm, m
                    end
                end
            end
        end
    end
    return bestMap
end

-- Offline fallback requirement check: evaluates every RequestRequirements entry
-- present in the game's Quests DataTable (PreQuest/NoQuest/Friendliness/TeamMember/
-- InTeam/Item/Always). Returns true (all pass), false (definite unmet condition),
-- or nil (contains a condition that cannot be verified read-only, e.g. Money).
local safe_item_count, safe_friendliness, safe_in_team
local function reqs_state(e, qm)
    local reqs = e and e.reqs or nil
    if not reqs or #reqs == 0 then return true end
    local unknown = false
    for _, r in ipairs(reqs) do
        local t = req_type_name(r.t)
        local id = tonumber(r.id) or 0
        local num = tonumber(r.num or r.n) or 0
        if t == "PreQuest" then
            local ok, st = pcall(function() return qm:GetQuestStep(id) end)
            if not ok or type(st) ~= "number" then return false end
            local need = num > 0 and num or 4
            if st < need then return false end
        elseif t == "NoQuest" then
            local ok, st = pcall(function() return qm:GetQuestStep(id) end)
            if not ok or type(st) ~= "number" then return false end
            if num == 0 then
                if st ~= 0 then return false end
            elseif st >= num then
                return false
            end
        elseif t == "HasQuest" then
            local ok, st = pcall(function() return qm:GetQuestStep(id) end)
            if not ok or type(st) ~= "number" then return false end
            local need = num > 0 and num or 1
            if st < need then return false end
        elseif t == "Friendliness" then
            local val = safe_friendliness(id)
            if val == nil then unknown = true
            elseif val < num then return false end
        elseif t == "TeamMember" or t == "InTeam" then
            local val = safe_in_team(id)
            local want = (num or 1) ~= 0
            if val == nil then unknown = true
            elseif val ~= want then return false end
        elseif t == "Item" then
            local cnt = safe_item_count(id)
            if cnt == nil then unknown = true
            elseif cnt < math.max(num, 1) then return false end
        elseif t == "Always" then
            -- always satisfied
        else
            unknown = true
        end
    end
    if unknown then return nil end
    return true
end

local api_warned = {}
local api_fail = {}
local function warn_api_once(key, err)
    if not api_warned[key] then
        api_warned[key] = true
        print("[QuestRadar] API degraded safely (" .. tostring(key) .. "): " .. tostring(err) .. "\n")
    end
end
local function safe_call(key, fn)
    local ok, res = pcall(fn)
    if ok then
        api_fail[key] = 0
        return true, res
    end
    local n = (api_fail[key] or 0) + 1
    api_fail[key] = n
    warn_api_once(key, res)
    if n >= 3 then api_fail[key .. "_disabled"] = true end
    return false, nil
end
local function api_disabled(key)
    return api_fail[key .. "_disabled"] == true
end

-- Ask the game whether the talk step can currently be requested (PreQuest/NoQuest/Money/
-- Item/Friendliness/...). Falls back to the baked requirement list if the API is missing
-- or stops returning a boolean after a game update.
local function can_request(qm, e)
    local game_known, game_ok = false, false
    if not api_disabled("canrequest") then
        local ok, r = pcall(function() return qm:CanRequest(e.qid) end)
        if ok and type(r) == "boolean" then
            api_fail.canrequest = 0
            game_known, game_ok = true, r
        else
            local n = (api_fail.canrequest or 0) + 1
            api_fail.canrequest = n
            warn_api_once("canrequest", ok and ("non-boolean " .. type(r)) or r)
            if n >= 3 then api_fail.canrequest_disabled = true end
        end
    end
    -- Evaluate the game's RequestRequirements directly as well: CanRequest can report true
    -- for stale dialogue rows while a data-level gate (main stage / region / team / item)
    -- is still unmet. Unverifiable requirement types (nil) never veto a definite game answer.
    local data_state = reqs_state(e, qm)
    if game_known then
        if not game_ok then return false end
        if data_state == false then return false end
        return true
    end
    return data_state == true
end

-- Safe gameplay state helpers (verified: GetNPCManager/GetFriendliness/GetTeamManager/IsInTeam).
-- Everything is pcall-wrapped and throttled; if a future game update changes these APIs the
-- affected rules simply stay hidden while the rest of the radar keeps working.
local npcMgr, teamMgr, itemMgr
local last_state_probe = 0
local function ensure_state_managers()
    if npcMgr and teamMgr and itemMgr then return end
    local now = (os and os.time) and os.time() or 0
    if now > 0 and last_state_probe > 0 and now - last_state_probe < 5 then return end
    last_state_probe = now
    local ok, mf = pcall(StaticFindObject, "/Script/JH.Default__ManagerFuncLib")
    if not ok or not mf then
        warn_api_once("ManagerFuncLib", ok and "not found" or mf)
        return
    end
    if not npcMgr then
        local okN, n = pcall(function() return mf:GetNPCManager() end)
        if okN and n then npcMgr = n else warn_api_once("GetNPCManager", okN and "nil" or n) end
    end
    if not teamMgr then
        local okT, t = pcall(function() return mf:GetTeamManager() end)
        if okT and t then teamMgr = t else warn_api_once("GetTeamManager", okT and "nil" or t) end
    end
    if not itemMgr then
        local okI, it = pcall(function() return mf:GetItemManager() end)
        if okI and it then itemMgr = it else warn_api_once("GetItemManager", okI and "nil" or it) end
    end
end

local item_count_t, item_count_map = 0, nil
safe_item_count = function(id)
    if api_disabled("items") then return nil end
    ensure_state_managers()
    if not itemMgr then return nil end
    local now = (os and os.time) and os.time() or 0
    if item_count_map and now > 0 and item_count_t == now then
        return item_count_map[id] or 0
    end
    -- BackpackItems is a TArray<ItemInfoSpec>; verified fields: ItemDefId (int), Num (int).
    -- Read-only snapshot, cached for one second so multiple rules share one scan.
    local ok, map = safe_call("items", function()
        local bp = itemMgr.BackpackItems
        local n = #bp
        local m = {}
        for i = 1, n do
            local v = bp[i]
            local defId = v.ItemDefId
            if type(defId) == "number" then
                m[defId] = (m[defId] or 0) + (tonumber(v.Num) or 0)
            end
        end
        return m
    end)
    if ok and type(map) == "table" then
        item_count_map, item_count_t = map, now
        return map[id] or 0
    end
    if ok then warn_api_once("items", "non-table result " .. type(map)) end
    return nil
end

safe_friendliness = function(id)
    if api_disabled("friendliness") then return nil end
    ensure_state_managers()
    if not npcMgr then return nil end
    local ok, val = safe_call("friendliness", function() return npcMgr:GetFriendliness(id) end)
    if ok and type(val) == "number" then return val end
    if ok then warn_api_once("friendliness", "non-number " .. type(val)) end
    return nil
end

safe_in_team = function(id)
    if api_disabled("team") then return nil end
    ensure_state_managers()
    if not teamMgr then return nil end
    local ok, val = safe_call("team", function() return teamMgr:IsInTeam(id) end)
    if ok and type(val) == "boolean" then return val end
    if ok then warn_api_once("team", "non-boolean " .. type(val)) end
    return nil
end

-- Generic event-rule evaluator: checks the same requirement kinds the game
-- stores on map trigger boxes / quest rows / NPC friendliness triggers.
local function event_cond_ok(qm, c)
    local t = c.t
    if t == "PreQuest" then
        local ok, st = pcall(function() return qm:GetQuestStep(c.id) end)
        if not ok or type(st) ~= "number" then return false end
        local need = c.num or 4
        if need >= 4 then return st >= 4 end
        return st >= need
    elseif t == "NoQuest" then
        local ok, st = pcall(function() return qm:GetQuestStep(c.id) end)
        if not ok or type(st) ~= "number" then return false end
        local num = c.num or 0
        if num == 0 then return st == 0 end
        return st < num
    elseif t == "Friendliness" then
        local val = safe_friendliness(c.id)
        return val ~= nil and val >= (c.num or 0)
    elseif t == "InTeam" or t == "TeamMember" then
        local val = safe_in_team(c.id)
        if val == nil then return false end
        -- TeamMember Num=1 -> 在队; Num=0 -> 不在队 (e.g. 12791 司马铃、17511 商葶苧离队).
        local want = (c.num or 1) ~= 0
        return val == want
    elseif t == "HasQuest" then
        local ok, st = pcall(function() return qm:GetQuestStep(c.id) end)
        return ok and type(st) == "number" and st ~= 0
    elseif t == "Item" then
        local cnt = safe_item_count(c.id)
        return cnt ~= nil and cnt >= (c.num or 1)
    elseif t == "Always" or t == "None" then
        return true
    end
    return false
end

local function event_all_ok(qm, list)
    if not list or #list == 0 then return false end
    for _, c in ipairs(list) do
        if not event_cond_ok(qm, c) then return false end
    end
    return true
end

local function event_rule_ready(qm, rule)
    if type(rule) ~= "table" then return false end
    if rule.requires and #rule.requires > 0 then
        return event_all_ok(qm, rule.requires)
    end
    if rule.alternates and #rule.alternates > 0 then
        for _, conds in ipairs(rule.alternates) do
            if event_all_ok(qm, conds) then return true end
        end
    end
    return false
end

local function get_event_rule(rid)
    if eventRules and eventRules[rid] then return eventRules[rid] end
    -- Backward compatibility with the old mapdata.eventSideQuests table.
    if md.eventSideQuests and md.eventSideQuests[rid] then
        local reqs = {}
        for _, pid in ipairs(md.eventSideQuests[rid]) do
            reqs[#reqs + 1] = { t = "PreQuest", id = pid, num = 4 }
        end
        return { requires = reqs, source = "desc" }
    end
    return nil
end

-- Dialogue roots that runtime CanRequest reports too loosely: gate them with the
-- same event window as their sibling quests. 11431 茶摊说书只在花灯小贩主线猜谜
-- (5406) 完成后、姑苏灯会结束(5410)前开放。
local TALK_EXTRA_RULES = {
    [11431] = {
        { { t = "PreQuest", id = 5406, num = 4 },
          { t = "NoQuest", id = 5410, num = 4 } },
    },
    [11427] = {
        { { t = "PreQuest", id = 5406, num = 4 },
          { t = "NoQuest", id = 5410, num = 4 } },
    },
    [11441] = {
        { { t = "PreQuest", id = 5406, num = 4 },
          { t = "NoQuest", id = 5410, num = 4 } },
    },
    [11447] = {
        { { t = "PreQuest", id = 5406, num = 4 },
          { t = "NoQuest", id = 5410, num = 4 } },
    },
    -- 13400 赵二磊家书：游戏 RequestRequirements 本身已有 PreQuest 11065#4，
    -- 由 reqs_state 按 Quests 数据直接判定，不再叠加本地手工前置。
    -- 13404 筹备军资：击退渊军后开放，与 13407 筹备药材同一门槛（主线步骤 5535 完成），
    -- 不能等整个「峋谷风云」章节(5500)结束，否则章节进行中会漏报。
    [13404] = {
        { { t = "PreQuest", id = 5535, num = 4 } },
    },
    -- 区域主线解锁：对话 CanRequest 不判断地图是否开放，必须补主线阶段门禁。
    -- 13200 铸剑之争：需进入天水城，主线「天水祝寿」(5780) 开始后（中文流程攻略/ArrPeeGeeZ）。
    [13200] = {
        { { t = "PreQuest", id = 5780, num = 1 } },
    },
    -- 13500 平阳堡：完成主线「峋谷风云」(5500) 后才能穿过樊城前往西域（3DM/中文攻略）。
    [13500] = {
        { { t = "PreQuest", id = 5500, num = 4 } },
    },
    -- 南疆支线：石屏村/蝴蝶村/南渝村需主线「南疆之行」(5860) 开启。
    [18000] = { { { t = "PreQuest", id = 5860, num = 1 } } },
    [11685] = { { { t = "PreQuest", id = 5860, num = 1 } } },
    [18050] = { { { t = "PreQuest", id = 5860, num = 1 } } },
    [11695] = { { { t = "PreQuest", id = 5860, num = 1 } } },
    [11655] = { { { t = "PreQuest", id = 5860, num = 1 } } },
    -- 11700 火药生意：霹雳门需先解决天龙帮（主线「围攻不风山」5600 完成）才开放。
    [11700] = {
        { { t = "PreQuest", id = 5600, num = 4 } },
    },
}

local function talk_extra_ok(qm, rootId)
    local groups = TALK_EXTRA_RULES[rootId]
    if not groups then return true end
    for _, conds in ipairs(groups) do
        if event_all_ok(qm, conds) then return true end
    end
    return false
end

-- Human-readable unmet-condition labels for the hidden "blocked" task view.
local function short_quest_name(id)
    local n = questNames[id]
    if n and n ~= "" then return n end
    -- Internal bookkeeping rows often have no name at all. Do not leak a bare numeric id
    -- into player-facing conditions; keep the wording readable.
    local num = tonumber(id)
    if num and questNames[num] and questNames[num] ~= "" then return questNames[num] end
    -- Internal hidden rows have no loc name; reuse the scene/event display name
    -- so blocked conditions read e.g. 完成「商葶苧·隐藏剧情」 instead of 关联前置剧情.
    if num then
        for _, ev in ipairs(sceneEvents or {}) do
            if ev.row == num and ev.name and ev.name ~= "" then
                return (tostring(ev.name):gsub("%s+$", ""))
            end
        end
        local er = eventRules and eventRules[num]
        if type(er) == "table" and er.name and er.name ~= "" then
            return (tostring(er.name):gsub("%s+$", ""))
        end
    end
    return ""
end
local function quest_ref(id)
    local n = short_quest_name(id)
    if n and n ~= "" then return "「" .. n .. "」" end
    return "关联前置剧情"
end
local function num_text(v)
    local n = tonumber(v) or 0
    if n == math.floor(n) then return tostring(math.floor(n)) end
    return tostring(n)
end
local function npc_label(id)
    local n = md.npcNames and md.npcNames[id]
    if n and n ~= "" then return n end
    return "NPC" .. tostring(id)
end
local function cond_label(c, qm)
    local t = c.t
    if t == "PreQuest" or t == 4 then
        if c.label and c.label ~= "" then return c.label end
        local need = c.num or 4
        if need >= 4 then
            local nm = short_quest_name(c.id)
            if nm ~= "" then return "完成「" .. nm .. "」" end
            return "完成关联前置剧情"
        end
        local nm = short_quest_name(c.id)
        if nm ~= "" then return "开启「" .. nm .. "」" end
        return "开启关联前置剧情"
    elseif t == "NoQuest" or t == 11 then
        local num = c.num or 0
        local nm = short_quest_name(c.id)
        if num == 0 then
            if qm then
                local ok, st = pcall(function() return qm:GetQuestStep(c.id) end)
                if ok and type(st) == "number" and st ~= 0 then
                    local ref = quest_ref(c.id)
                    if st >= 4 then
                        return "需在" .. ref .. "开始前触发（当前已完成，已错过）"
                    end
                    return "需在" .. ref .. "开始前触发（当前进行中，已错过）"
                end
            end
            if nm ~= "" then return "需在「" .. nm .. "」开始前触发" end
            return "需在关联剧情开始前触发"
        elseif num == 1 then
            if qm then
                local ok, st = pcall(function() return qm:GetQuestStep(c.id) end)
                if ok and type(st) == "number" and st >= 1 then
                    if nm ~= "" then return "需未开启「" .. nm .. "」（当前已开启）" end
                    return "需未开启关联前置剧情（当前已开启）"
                end
            end
            if nm ~= "" then return "需未开启「" .. nm .. "」" end
            return "需未开启关联前置剧情"
        end
        if qm then
            local ok, st = pcall(function() return qm:GetQuestStep(c.id) end)
            if ok and type(st) == "number" and st >= 4 then
                if nm ~= "" then return "需未完成「" .. nm .. "」（当前已完成）" end
                return "需未完成关联前置剧情（当前已完成）"
            end
        end
        if nm ~= "" then return "需未完成「" .. nm .. "」" end
        return "需未完成关联前置剧情"
    elseif t == "Friendliness" or t == 6 then
        local num = math.floor((c.num or 0) + 0.5)
        return npc_label(c.id) .. "好感≥" .. tostring(num)
    elseif t == "InTeam" or t == "TeamMember" then
        local want = (c.num or 1) ~= 0
        return npc_label(c.id) .. (want and "在队" or "不在队")
    elseif t == "HasQuest" then
        local nm = short_quest_name(c.id)
        if nm ~= "" then return "已接「" .. nm .. "」" end
        return "已接关联前置剧情"
    elseif t == "Money" or t == 12 then
        return "银两≥" .. tostring(math.floor((c.num or 0) + 0.5))
    elseif t == "Item" or t == 1 then
        local nm = ITEM_NAMES[c.id] or ("道具" .. tostring(c.id))
        return "持有「" .. nm .. "」×" .. num_text(c.num or 1)
    elseif t == "Always" or t == "None" then
        return ""
    end
    if t == "" or t == 0 or t == nil then return "" end
    return "其他前置条件"
end
-- Return only the conditions that are still unmet, so a blocked task shows exactly
-- what the player has to do next instead of repeating already-satisfied gates.
local function unmet_cond_labels(qm, reqs, skip_fn)
    local parts, seen = {}, {}
    for _, c in ipairs(reqs or {}) do
        local skip = skip_fn and skip_fn(c) or false
        if not skip and not event_cond_ok(qm, c) then
            local l = cond_label(c, qm)
            if l ~= "" and not seen[l] then
                seen[l] = true
                parts[#parts + 1] = l
            end
        end
    end
    return parts
end
local function talk_extra_reason(qm, rootId)
    local groups = TALK_EXTRA_RULES[rootId]
    if not groups then return "" end
    local best
    for _, conds in ipairs(groups) do
        local parts = {}
        for _, c in ipairs(conds) do
            if not event_cond_ok(qm, c) then
                local l = cond_label(c, qm)
                if l ~= "" then parts[#parts + 1] = l end
            end
        end
        if not best or #parts < #best then best = parts end
    end
    return best and table.concat(best, " + ") or ""
end
-- A continuation dialogue step often requires its own root to be completed; since the root
-- is still untouched it can never be the initial accept step, so don't list it as "blocked".
local function blocked_self_root(rootId, reason)
    local rn = questNames[rootId]
    if not rn or rn == "" then return false end
    return reason:find("完成「" .. rn .. "」", 1, true) ~= nil
end

local function rule_block_reason(qm, rule, selfId)
    local best = nil
    local function skip_self(c)
        return selfId and (c.t == "PreQuest" or c.t == 4) and c.id == selfId
    end
    local function failed_for(conds)
        return unmet_cond_labels(qm, conds, skip_self)
    end
    local sep = " + "
    if rule.requires and #rule.requires > 0 then
        best = failed_for(rule.requires)
    elseif rule.alternates then
        local parts, seen = {}, {}
        for _, conds in ipairs(rule.alternates) do
            local f = failed_for(conds)
            if f and #f > 0 then
                local part = table.concat(f, " + ")
                if not seen[part] then
                    seen[part] = true
                    parts[#parts + 1] = part
                end
            end
        end
        if #parts == 0 then return "条件未满足" end
        best = parts
        sep = " 或 "
    end
    if not best or #best == 0 then return "条件未满足" end
    local mapHint = (rule.map and rule.map ~= "") and ("推进「" .. rule.map .. "」相关前置剧情") or "推进关联前置剧情"
    for i, l in ipairs(best) do
        if l == "完成关联前置剧情" then
            best[i] = mapHint
        elseif l == "不可与已完成关联前置剧情共存（互斥）" then
            best[i] = "关联前置隐藏剧情已完成（互斥无法再接）"
        end
    end
    return table.concat(best, sep)
end
local function talk_block_reason(e, qm, rootId, mapName)
    local parts = unmet_cond_labels(qm, e.reqs, function(c)
        return rootId and (c.t == "PreQuest" or c.t == 4) and c.id == rootId
    end)
    if #parts == 0 then return "游戏判定暂不可接" end
    local mapHint = (mapName and mapName ~= "" and mapName ~= "未知地图")
        and ("推进「" .. mapName .. "」相关前置剧情") or "推进关联前置剧情"
    for i, l in ipairs(parts) do
        if l == "完成关联前置剧情" then
            parts[i] = mapHint
        elseif l == "不可与已完成关联前置剧情共存（互斥）" then
            parts[i] = "关联前置隐藏剧情已完成（互斥无法再接）"
        end
    end
    return table.concat(parts, " + ")
end
local function merge_reason(base, extra)
    if not extra or extra == "" then return base end
    if not base or base == "" or base == "游戏判定暂不可接" then return extra end
    if base:find(extra, 1, true) then return base end
    if extra:find(base, 1, true) then return extra end
    return base .. " + " .. extra
end

-- Requirement type codes from RequestRequirements: 1=Item, 4=PreQuest(step>=Num),
-- 6=Friendliness(NPC Id, Num), 11=NoQuest, 12=Money. Used only for "friendliness-pending"
-- preview: verify every NON-friendliness requirement so a quest blocked purely by
-- affection can still be listed with its threshold, e.g. 武当元启（元启70）.
local function non_friend_ok(qm, e)
    for _, r in ipairs(e.nreqs or {}) do
        local t = req_type_name(r.t)
        if t == "Friendliness" then
            -- friendliness itself is shown in the label, not evaluated here
        elseif t == "PreQuest" then
            local ok, st = pcall(function() return qm:GetQuestStep(r.id) end)
            if not ok or st < (r.num or 4) then return false end
        elseif t == "NoQuest" then
            local ok, st = pcall(function() return qm:GetQuestStep(r.id) end)
            if not ok then return false end
            local num = tonumber(r.num) or 0
            if num == 0 then
                if st ~= 0 then return false end
            elseif st >= num then return false end
        elseif t == "TeamMember" or t == "InTeam" then
            if safe_in_team(r.id) ~= true then return false end
        elseif t == "Item" then
            local cnt = safe_item_count(r.id)
            if cnt == nil or cnt < math.max(tonumber(r.num) or 1, 1) then return false end
        else
            -- Money / unknown requirement cannot be verified without CanRequest
            return false
        end
    end
    return true
end

-- Current map display name, derived from the world's level path (e.g. .../LV_39_P.)
local function current_map(byMap)
    local okW, w = pcall(function() return UEHelpers.GetWorld() end)
    if not okW or not w then return nil, nil end
    local okf, wf = pcall(function() return w:GetFullName() end)
    if not okf or not wf then return nil, nil end
    local lv = wf:match("(LV_[A-Za-z0-9_]+)%.$") or wf:match("(LV_[A-Za-z0-9_]+)")
    if not lv then return nil, nil end
    if lv == "LV_World" then
        local okp, pl = pcall(function() return UEHelpers.GetPlayer() end)
        if okp and pl then
            local okl, loc = pcall(function() return pl:K2_GetActorLocation() end)
            if okl and loc then
                local best, bd = nil, 1e30
                for mlv, pos in pairs(md.mapPos or {}) do
                    -- only consider maps that actually have available side quests.
                    -- Do not skip _P<n> variants: some maps (天山山麓/少林寺) only
                    -- exist under variant codes, and filtering them out made the
                    -- "nearest map" fall back to a far-away town.
                    local nm = md.maps[mlv] or mlv
                    if byMap[nm] then
                        local dx, dy = loc.X - pos[1], loc.Y - pos[2]
                        local d = dx * dx + dy * dy
                        if d < bd then
                            bd, best = d, mlv
                        end
                    end
                end
                if best then
                    print("[QuestRadar] worldpos=" .. tostring(loc.X) .. "," .. tostring(loc.Y)
                        .. " nearest=" .. tostring(best) .. "\n")
                    return md.maps[best] or best, "near"
                end
            end
        end
        return "世界地图", "world"
    end
    return md.maps[lv] or lv, "map"
end

-- Current persistent level code (e.g. LV_34_P), used to verify that an NPC is
-- actually loaded in the player's current map before listing a talk-only follow-up.
local function current_lv()
    local okW, w = pcall(function() return UEHelpers.GetWorld() end)
    if not okW or not w then return nil end
    local okf, wf = pcall(function() return w:GetFullName() end)
    if not okf or not wf then return nil end
    return wf:match("(LV_[A-Za-z0-9_]+)%.$") or wf:match("(LV_[A-Za-z0-9_]+)")
end

-- Loaded, visible scene-NPC ids in the current world. Returns nil when the game
-- class cannot be queried (so callers can safely skip the presence filter).
local function loaded_npc_ids()
    local actors = nil
    for _, cls in ipairs({"BP_SceneNPC_C", "SceneNPC"}) do
        local ok, arr = pcall(FindAllOf, cls)
        if ok and arr and #arr > 0 then actors = arr; break end
    end
    if not actors or #actors == 0 then return nil end
    local set = {}
    for _, a in ipairs(actors) do
        local okId, id = pcall(function() return a.NPCId end)
        if okId and type(id) == "number" and id > 0 then
            local hidden = false
            pcall(function()
                if a.bHidden == true then hidden = true end
                if not hidden and a.IsHidden then hidden = a:IsHidden() == true end
            end)
            if not hidden then set[id] = true end
        end
    end
    return set
end


-- Resolve output path to this mod's folder (no hardcoded paths, works wherever installed)
local OUT = "quest_radar.txt"
do
    local ok, info = pcall(function() return debug.getinfo(1, "S") end)
    local src = ok and info and info.source or ""
    src = tostring(src):gsub("^@", "")
    local dir = src:match("^(.*)[/\\]Scripts[/\\][^/\\]+$") or src:match("^(.*)[/\\][^/\\]+$")
    if dir and #dir > 0 then OUT = dir .. "/quest_radar.txt" end
end
local INTERVAL = 2000
print("[QuestRadar] output: " .. OUT .. "\n")

-- Auto-launch the desktop overlay exe (if present) once the first radar output is written.
local OVERLAY_SENT = false
local function ensure_overlay()
    if OVERLAY_SENT then return end
    local exe = OUT:gsub("quest_radar%.txt$", "QuestRadarOverlay.exe")
    local f = io.open(exe, "rb")
    if f then
        f:close()
        OVERLAY_SENT = true
        local dir = exe:match("^(.*)[/\\][^/\\]+$") or "."
        local cmd = 'cd /d "' .. dir .. '" & start "" "' .. exe .. '"'
        local ok, err = pcall(os.execute, cmd)
        print("[QuestRadar] overlay launch: " .. tostring(ok) .. " " .. tostring(err) .. "\n")
    end
end

local function clean(s)
    return (tostring(s):gsub("<[^>]->", ""):gsub("|", "/"):gsub("[\r\n]", " "))
end

-- Compose the compact detail text shown under a quest name in the overlay.
-- Multiple fields are separated by " ｜ " so the INFO line stays single-line.
local function info_text(parts)
    local out, seen = {}, {}
    for _, part in ipairs(parts or {}) do
        if part and part ~= "" then
            local s = clean(part):gsub("%s+", " "):gsub("^%s+", ""):gsub("%s+$", "")
            s = s:gsub("。。+", "。"):gsub("%s*。%s*$", "。")
            while true do
                local s2 = s:gsub("^%s+", ""):gsub("^。", ""):gsub("^；", ""):gsub("^，", "")
                if s2 == s then break end
                s = s2
            end
            if s ~= "" and s ~= "。" and not seen[s] then
                seen[s] = true
                out[#out + 1] = s
            end
        end
    end
    return table.concat(out, " ｜ ")
end

-- ---------------------------------------------------------------------------
-- Runtime side-quest discovery from the Quests DataTable
-- ---------------------------------------------------------------------------
local SIDE_PREFIX = "【支线】"
local TASK_TAGS = {
    ["支线"] = true,
    ["碧海仙踪"] = true,
    ["姑苏灯会"] = true,
    ["门派日常"] = true,
    ["紧急任务"] = true,
}
local function is_task_root_name(name)
    if type(name) ~= "string" or name == "" then return false end
    local tag = name:match("^【(.-)】")
    if tag then
        if not TASK_TAGS[tag] then return false end
        local _, e = name:find("】", 1, true)
        local rest = e and name:sub(e + 1) or ""
        return rest:match("%S") ~= nil
    end
    return name:match("%S") ~= nil
end
local function task_display_name(name)
    if name:sub(1, #SIDE_PREFIX) == SIDE_PREFIX then
        return name:sub(#SIDE_PREFIX + 1)
    end
    return name
end

local function find_quest_table()
    local ok, dts = pcall(FindAllOf, "DataTable")
    if not ok or type(dts) ~= "table" then return nil end
    for _, d in ipairs(dts) do
        local fn = ""
        pcall(function() fn = d:GetFullName() end)
        if fn:find("Quests.Quests", 1, true) then return d end
    end
    return nil
end

-- Read a single row's fields defensively (copies scalars/strings out of the row memory).
local function read_row(key, row)
    local id = tonumber(tostring(key))
    if not id then return nil end
    local owner, name, desc, npc = 0, "", "", nil
    pcall(function() owner = tonumber(tostring(row.OwnerQuestId)) or 0 end)
    pcall(function()
        local v = row.Name
        if v then name = tostring(v:ToString() or "") end
    end)
    pcall(function()
        local v = row.Descript
        if v then desc = tostring(v:ToString() or "") end
    end)
    local okIds, ids = pcall(function() return row.RequestNPCIds end)
    if okIds and ids then
        local ln = 0
        pcall(function() ln = #ids end)
        if ln and ln > 0 then
            local okv, v = pcall(function() return ids[1] end)
            if okv and v ~= nil then npc = tonumber(tostring(v)) end
        end
    end
    local reqs = {}
    local finNpc = nil
    local okF, fids = pcall(function() return row.FinishNPCIds end)
    if okF and fids then
        local ln = 0
        pcall(function() ln = #fids end)
        if ln and ln > 0 then
            local okv, v = pcall(function() return fids[1] end)
            if okv and v ~= nil then finNpc = tonumber(tostring(v)) end
        end
    end
    local okR, rr = pcall(function() return row.RequestRequirements end)
    if okR and rr then
        local lr = 0
        pcall(function() lr = #rr end)
        for i = 1, lr or 0 do
            local okv, it = pcall(function() return rr[i] end)
            if okv and it ~= nil and (type(it) == "userdata" or type(it) == "table") then
                local t, rid, num = 0, 0, 0
                pcall(function() t = req_type_name(it.Type) end)
                pcall(function() rid = tonumber(tostring(it.Id)) or 0 end)
                pcall(function() num = tonumber(tostring(it.Num)) or 0 end)
                if t ~= nil and t ~= "" and t ~= 0 and t ~= "None" then
                    reqs[#reqs + 1] = { t = t, id = rid, num = num }
                end
            end
        end
    end
    return { id = id, owner = owner, name = name, desc = desc, npc = npc, finNpc = finNpc, reqs = reqs }
end

local function with_giver(short, giver)
    if giver and giver ~= "" then
        return short .. "（" .. giver .. "）"
    end
    if not short:find("（", 1, true) then
        return short .. "（无接取人）"
    end
    return short
end

-- Build the list of talk-step entries for every side-quest root in the table:
--   root:  OwnerQuestId == 0 and Name starts with "【支线】"
--   child: OwnerQuestId == root.id and RequestNPCIds non-empty (the dialogue step at an NPC)
local runtimeRows = {}

local function build_runtime_entries()
    local dt = find_quest_table()
    if not dt then return nil end
    local all = {}
    runtimeRows = all
    local ok = pcall(function()
        dt:ForEachRow(function(key, row)
            local r = read_row(key, row)
            if r then all[r.id] = r end
        end)
    end)
    if not ok then return nil end
    for id, r in pairs(all) do
        if r.name and r.name ~= "" then
            questNames[id] = task_display_name(r.name)
        end
    end
    -- Unnamed step rows inherit their root's display name, so conditions read "完成「品剑大会」"
    -- rather than exposing an internal numeric id.
    for _ = 1, 3 do
        for id, r in pairs(all) do
            if (not questNames[id] or questNames[id] == "") and r.owner and r.owner ~= 0 then
                local on = questNames[r.owner]
                if on and on ~= "" then questNames[id] = on end
            end
        end
    end

    -- Unnamed main-story steps used by 姑苏夜市 tasks: show a meaningful step name
    -- instead of inheriting the whole 品剑大会 chapter title.
    questNames[5406] = "夜市猜谜"
    questNames[5410] = "夜市逛灯会"
    local byOwner = {}
    for id, r in pairs(all) do
        if r.owner ~= 0 then
            local t = byOwner[r.owner]
            if not t then
                t = {}
                byOwner[r.owner] = t
            end
            t[#t + 1] = id
        end
    end

    -- Generic support for hidden follow-up dialogue roots: some side-quest continuations
    -- live in an unnamed root (Name == "") whose talk step only has PreQuest requirements
    -- (e.g. 12680 -> talk to 李元兴 after 12673 黑白无常伏诛). Derive their display name
    -- from the nearest named side-task ancestor; never hardcode IDs here.
    local function root_of_quest(qid)
        local cur = qid
        local seen = {}
        while cur and cur ~= 0 and all[cur] and not seen[cur] do
            seen[cur] = true
            local row = all[cur]
            if not row.owner or row.owner == 0 then return cur end
            cur = row.owner
        end
        return cur
    end
    local hiddenFollow = {}
    local sceneRows, sceneRoots = {}, {}
    for _, ev in ipairs(sceneEvents or {}) do
        local er = tonumber(ev.row)
        if er and er > 0 then sceneRows[er] = true end
        local eh = tonumber(ev.hidden_root)
        if eh and eh > 0 then sceneRoots[eh] = true end
    end
    for rid, r in pairs(all) do
        local sceneCovered = sceneRoots[rid] or false
        if not sceneCovered then
            for _, cid in ipairs(byOwner[rid] or {}) do
                if sceneRows[cid] then sceneCovered = true; break end
            end
        end
        if not sceneCovered and r.owner == 0 and rid ~= 0 and not IGNORE_SIDE_ROOTS[rid]
                and (not r.name or not r.name:match("%S"))
                and not is_task_root_name(r.name) then
            local cs = byOwner[rid] or {}
            local baseShort, baseRoot, mainAnc, baseNpc = nil, nil, false, nil
            for _, cid in ipairs(cs) do
                local c = all[cid]
                if c and c.npc then
                    for _, rq in ipairs(c.reqs or {}) do
                        if req_is(rq, "PreQuest") then
                            local pid = tonumber(rq.id) or 0
                            if pid ~= 0 and pid ~= rid then
                                local tr = root_of_quest(pid)
                                local trn = tr and all[tr] and all[tr].name or ""
                                -- Dialogue-only hidden roots can also hang off a main-story
                                -- chapter (e.g. 程钰 in 武当 after 带程钰返回武当). Previously
                                -- only named side-task ancestors were accepted, so those roots
                                -- vanished from both the available and blocked views.
                                local isMain = trn:match("^【主线】") ~= nil
                                if is_task_root_name(trn) or isMain then
                                    baseShort = task_display_name(trn)
                                    baseRoot = tr
                                    mainAnc = isMain
                                    baseNpc = c.npc
                                    break
                                end
                            end
                        end
                    end
                end
                if baseShort then break end
            end
            if baseShort then
                local npcName = baseNpc and md.npcNames[baseNpc] or nil
                hiddenFollow[rid] = {
                    base = baseShort, baseRoot = baseRoot, main = mainAnc,
                    short = (mainAnc and npcName and npcName ~= "") and (npcName .. "·隐藏剧情") or nil,
                }
            end
        end
    end

    local entries = {}
    for rid, r in pairs(all) do
        local isNamedRoot = is_task_root_name(r.name)
        local hf = hiddenFollow[rid]
        if r.owner == 0 and (isNamedRoot or hf) and not IGNORE_SIDE_ROOTS[rid] then
            local cs = byOwner[rid]
            if cs then
                table.sort(cs)
                local short
                if isNamedRoot then
                    short = task_display_name(r.name)
                else
                    local stepName = nil
                    for _, cid in ipairs(cs) do
                        local c = all[cid]
                        if c and c.name and c.name:match("%S") then
                            stepName = task_display_name(c.name)
                            break
                        end
                    end
                    short = stepName or hf.short or (hf.base .. "·后续")
                    questNames[rid] = short
                    for _, cid in ipairs(cs) do
                        local c = all[cid]
                        if c and (not c.name or not c.name:match("%S")) then
                            questNames[cid] = short
                        end
                    end
                end
                local hasChildTalk = false
                for _, cid in ipairs(cs) do
                    local c = all[cid]
                    if c.npc then
                        hasChildTalk = true
                        local npcName = md.npcNames[c.npc]
                        -- Friendliness requirement (Type 6): remember NPC + threshold for the label
                        local hasFriend = false
                        local friendName, friendLabel = nil, nil
                        for _, rq in ipairs(c.reqs or {}) do
                            if req_is(rq, "Friendliness") then
                                hasFriend = true
                                friendName = tostring(md.npcNames[rq.id] or npcName or tostring(rq.id))
                                local fnum = (rq.num and rq.num > 0) and math.floor(rq.num + 0.5) or nil
                                friendLabel = friendName .. (fnum and tostring(fnum) or "")
                                break
                            end
                        end
                        local disp = short
                        if friendLabel then
                            -- e.g. 武当元启（元启70）; keep the giver name too if it differs
                            if npcName and npcName ~= "" and npcName ~= friendName then
                                disp = short .. "（" .. npcName .. " · " .. friendLabel .. "）"
                            else
                                disp = short .. "（" .. friendLabel .. "）"
                            end
                        elseif npcName and npcName ~= "" then
                            -- "程钰·隐藏剧情" already names the giver; avoid "（程钰）" duplication.
                            if short:find(npcName .. "·", 1, true) == 1 then
                                disp = short
                            else
                                disp = short .. "（" .. npcName .. "）"
                            end
                        else
                            disp = with_giver(short, nil)
                        end
                        local descText = (r.desc or "") .. "。" .. (c.desc or "")
                        if hf and (r.desc or "") == "" and (c.desc or "") == "" then
                            descText = "「" .. hf.base .. "」后续：与" .. ((npcName and npcName ~= "") and npcName or "相关人物") .. "对话推进剧情。"
                        end
                        entries[#entries + 1] = {
                            qid = cid, root = rid, npc = c.npc, finNpc = c.finNpc, name = disp,
                            desc = descText,
                            reqs = c.reqs, nreqs = c.reqs, hasFriend = hasFriend,
                            hiddenFollow = (hf ~= nil),
                        }
                    end
                end
                -- Root-level request data (daily quests etc): RequestNPCIds and
                -- RequestRequirements live on the root row rather than a child dialog step.
                if not hasChildTalk and (r.npc or (r.reqs and #r.reqs > 0)) then
                    local npcName = r.npc and md.npcNames[r.npc] or nil
                    local hasFriend = false
                    for _, rq in ipairs(r.reqs or {}) do
                        if req_is(rq, "Friendliness") then hasFriend = true; break end
                    end
                    local disp = with_giver(short, npcName)
                    entries[#entries + 1] = {
                        qid = rid, root = rid, npc = r.npc, finNpc = r.finNpc, name = disp,
                        desc = r.desc or "", reqs = r.reqs, nreqs = r.reqs,
                        hasFriend = hasFriend,
                    }
                end
            end
        end
    end
    table.sort(entries, function(a, b)
        if a.root ~= b.root then return a.root < b.root end
        return a.qid < b.qid
    end)

    -- All side quest roots (including event-triggered ones without NPC talk steps) for in-progress listing.
    local roots = {}
    for rid, r in pairs(all) do
        local isNamedRoot = is_task_root_name(r.name)
        local hf = hiddenFollow[rid]
        if r.owner == 0 and (isNamedRoot or hf) and not IGNORE_SIDE_ROOTS[rid] then
            local short = isNamedRoot and task_display_name(r.name)
                or (questNames[rid] or hf.short or (hf.base .. "·后续"))
            local kids = {}
            local giverNpc = nil
            for _, cid in ipairs(byOwner[rid] or {}) do
                local c = all[cid]
                if c.npc and not giverNpc then giverNpc = c.npc end
                kids[#kids + 1] = { id = cid, name = c.name or "", desc = c.desc or "", npc = c.npc, finNpc = c.finNpc, reqs = c.reqs }
            end
            local rdesc = r.desc or ""
            if rdesc == "" and hf then
                rdesc = "「" .. hf.base .. "」后续对话"
            end
            roots[#roots + 1] = {
                id = rid, name = short, desc = rdesc,
                children = kids, npc = giverNpc, reqs = r.reqs,
            }
        end
    end
    table.sort(roots, function(a, b) return a.id < b.id end)
    return entries, roots
end

-- 可重复完成的后续任务：完成后根步骤仍为 4，但条件满足时应继续显示为可接。
local REPEATABLE_ROOTS = {
    [11332] = true, [11335] = true, [11338] = true, [11339] = true, [11344] = true,
    [18510] = true,
}

local runtimeEntries = nil
local runtimeRoots = nil
local function get_entries()
    if runtimeEntries then return runtimeEntries end
    local entries, roots = build_runtime_entries()
    if entries and #entries > 0 then
        runtimeEntries = entries
        runtimeRoots = roots
        print("[QuestRadar] runtime quest table loaded: " .. #entries .. " talk entries\n")
        return runtimeEntries
    end
    return baked
end

LoopAsync(INTERVAL, function()
    ExecuteInGameThread(function()
        local ok, err = pcall(function()
            local qm = FindFirstOf("QuestManager")
            if not qm then return end
            local nproc = 0
            pcall(function() nproc = #qm.QuestProcesses end)
            if nproc == 0 then
                local f0 = io.open(OUT, "w")
                if f0 then
                    f0:write("WAIT")
                    f0:close()
                end
                return
            end
            local entries = get_entries()
            local curLv = current_lv()
            local curMapDisp = curLv and md.maps[curLv] or nil
            local npcPresent = curMapDisp and loaded_npc_ids() or nil
            local byMap = {}
            local infoByMap = {}
            local function add_avail_info(mapName, name, detail)
                detail = info_text({ detail })
                if detail == "" then return end
                local t = infoByMap[mapName]
                if not t then t = {}; infoByMap[mapName] = t end
                if not t[name] or t[name] == "" then t[name] = detail end
            end
            local total = 0
            local seenRoot = {}
            local blockedByMap = {}
            local blockedSeenRoot = {}
            local blockedCandidates = {}
            local blockedTotal = 0
            local function add_blocked(mapName, source, name, cond)
                if mapName == "未知地图" and name and name:find("门派日常", 1, true) then
                    mapName = CATEGORY_DEFAULT_MAP["门派日常"]
                end
                local arrB = blockedByMap[mapName]
                if not arrB then
                    arrB = {}
                    blockedByMap[mapName] = arrB
                end
                local condText = cond or "条件未满足"
                for _, old in ipairs(arrB) do
                    if old.name == name and old.cond == condText then return end
                end
                arrB[#arrB + 1] = { name = name, src = source or "desc", cond = condText }
                blockedTotal = blockedTotal + 1
            end
            for _, e in ipairs(entries) do
                local rootId = e.root or e.qid
                if not seenRoot[rootId] and not blockedSeenRoot[rootId] then
                    local oks, st = pcall(function() return qm:GetQuestStep(e.qid) end)
                    local okr, rst = pcall(function() return qm:GetQuestStep(rootId) end)
                    local repeatDone = okr and REPEATABLE_ROOTS[rootId] and rst == 4
                    -- Some dialogue-only hidden roots are switched to step 1 early and stay
                    -- there with all children still at 0. Let those pending hidden roots
                    -- through to the normal prerequisite check instead of misreporting
                    -- them as in-progress.
                    local rootPending = false
                    if e.hiddenFollow and okr and rst == 1 and runtimeRoots then
                        for _, rt in ipairs(runtimeRoots) do
                            if rt.id == rootId then
                                rootPending = true
                                for _, c in ipairs(rt.children or {}) do
                                    local okc, cst = pcall(function() return qm:GetQuestStep(c.id) end)
                                    if okc and (cst == 1 or cst == 4) then rootPending = false; break end
                                end
                                break
                            end
                        end
                    end
                    if oks and (st == 0 or (repeatDone and (st == 0 or st == 4))) then
                        -- Root must be untouched (or a repeatable root already completed once),
                        -- or a pending hidden dialogue root with no active/completed child.
                        -- Excludes completed (4) and truly in-progress chains.
                        if okr and (rst == 0 or repeatDone or rootPending) then
                            local extraOk = talk_extra_ok(qm, rootId)
                            local avail = can_request(qm, e) and extraOk
                            if not avail and extraOk and e.hasFriend and non_friend_ok(qm, e) then
                                -- only friendliness is missing: still list it with the threshold in the label
                                avail = true
                            end
                            local mapName, source = resolve_maps(e)
                            local npcAbsent = false
                            if avail and e.hiddenFollow and e.npc then
                                -- Talk-only hidden follow-ups: only list them while standing in the
                                -- target map with the NPC actually loaded, otherwise availability
                                -- flips when entering the map and the NPC is in a streamed sublevel.
                                if not curMapDisp or mapName ~= curMapDisp then
                                    npcAbsent = true
                                elseif npcPresent and not npcPresent[e.npc] then
                                    npcAbsent = true
                                end
                            end
                            if avail and not npcAbsent then
                                seenRoot[rootId] = true
                                total = total + 1
                                local t = byMap[mapName]
                                if not t then
                                    t = {}
                                    byMap[mapName] = t
                                end
                                t[e.name] = REPEATABLE_ROOTS[rootId] and "repeat" or source
                                add_avail_info(mapName, e.name, e.desc or "")
                            else
                                if not blockedCandidates[rootId] then
                                    local reason = talk_block_reason(e, qm, rootId, mapName)
                                    if not extraOk then
                                        local xr = talk_extra_reason(qm, rootId)
                                        reason = merge_reason(reason, xr)
                                    end
                                    if npcAbsent then
                                        -- NPC absence can change while entering/leaving a map; keep the
                                        -- actual prerequisite list instead of hiding it behind a generic line.
                                        local absent
                                        local npcName = e.npc and md.npcNames[e.npc] or "任务NPC"
                                        if curMapDisp ~= mapName then
                                            absent = "前往「" .. tostring(mapName) .. "」与" .. tostring(npcName) .. "对话"
                                        else
                                            absent = "进入「" .. tostring(mapName) .. "」对应区域后与" .. tostring(npcName) .. "对话"
                                        end
                                        if reason == "游戏判定暂不可接" then
                                            reason = absent
                                        else
                                            reason = merge_reason(reason, absent)
                                        end
                                    end
                                    if not blocked_self_root(rootId, reason) then
                                        blockedCandidates[rootId] = {
                                            mapName = mapName, source = source,
                                            name = e.name, cond = reason,
                                        }
                                    end
                                end
                            end
                        end
                    end
                end
            end
            -- Only after checking every dialogue entry of a root do we record it as blocked,
            -- so a root with several talk options still lists whichever one is available.
            for rid, b in pairs(blockedCandidates) do
                if not seenRoot[rid] and not blockedSeenRoot[rid] then
                    blockedSeenRoot[rid] = true
                    add_blocked(b.mapName, b.source, b.name, b.cond)
                end
            end
            -- Event-triggered tasks (no NPC talk step): rules from event_rules.lua.
            -- Tasks whose prerequisites are not met are collected for the optional blocked view.
            if runtimeRoots then
                for _, rt in ipairs(runtimeRoots) do
                    if not seenRoot[rt.id] and not blockedSeenRoot[rt.id] then
                        local okr, rst = pcall(function() return qm:GetQuestStep(rt.id) end)
                        if okr and rst == 0 then
                            local rule = get_event_rule(rt.id)
                            if rule then
                                local ready = event_rule_ready(qm, rule)
                                local childId = 0
                                if rule.child and rule.child > 0 then
                                    childId = rule.child
                                else
                                    for _, c in ipairs(rt.children or {}) do
                                        if (c.name and c.name ~= "") or (c.desc and c.desc ~= "") then
                                            childId = c.id
                                            break
                                        end
                                    end
                                    if childId == 0 then
                                        childId = (rt.children[1] and rt.children[1].id) or rt.id
                                    end
                                end
                                local okc, cst = pcall(function() return qm:GetQuestStep(childId) end)
                                local childOk = (not okc) or cst == 0
                                local reqOk = false
                                if ready and childOk then
                                    if rule.source == "trigger" then
                                        -- Map trigger boxes start quests through JumpStep, not the
                                        -- NPC dialogue CanRequest check; their real gates are already
                                        -- in rule.requires/alternates.
                                        reqOk = true
                                    else
                                        local e2 = { qid = childId, root = rt.id, npc = nil, reqs = {} }
                                        reqOk = can_request(qm, e2)
                                    end
                                end
                                local giver = rule.giver
                                if (not giver or giver == "") and rule.source ~= "trigger" then
                                    giver = rt.npc and md.npcNames[rt.npc] or nil
                                end
                                if (not giver or giver == "") and rule.source ~= "trigger" and rule.source ~= "scene" then
                                    -- Generic fallback: derive the giver from the first actionable
                                    -- step/description ("与XX对话…") when the rule has no NPC id.
                                    local texts = {}
                                    for _, c in ipairs(rt.children or {}) do
                                        if c.name and c.name ~= "" then texts[#texts + 1] = c.name end
                                        if c.desc and c.desc ~= "" then texts[#texts + 1] = c.desc end
                                    end
                                    if rt.desc and rt.desc ~= "" then texts[#texts + 1] = rt.desc end
                                    for _, txt in ipairs(texts) do
                                        local nm = txt:match("与(.-)对话")
                                            or txt:match("找(.-)对话")
                                            or txt:match("和(.-)对话")
                                        if nm then
                                            nm = nm:gsub("^%s+", ""):gsub("%s+$", "")
                                        end
                                        if nm and #nm >= 2 and #nm <= 8
                                            and not nm:find("[，。！？：:,%.]") and nm ~= "掌柜" then
                                            giver = nm
                                            break
                                        end
                                    end
                                end
                                local disp
                                if (not giver or giver == "") and rule.source == "trigger" then
                                    -- Auto-trigger story entries (no NPC giver): plain quest name
                                    -- instead of a technical "（场景事件）" suffix.
                                    disp = rule.name or rt.name
                                else
                                    disp = with_giver(rule.name or rt.name, giver)
                                end
                                if ready and childOk and reqOk then
                                    seenRoot[rt.id] = true
                                    total = total + 1
                                    local mapName, source
                                    if rule.map and rule.map ~= "" then
                                        mapName, source = rule.map, (rule.source or "trigger")
                                    else
                                        mapName, source = resolve_maps({
                                            name = rt.name, qid = rt.id, root = rt.id, npc = nil,
                                            desc = (rt.name or "") .. "。" .. (rt.desc or ""),
                                        })
                                    end
                                    local t = byMap[mapName]
                                    if not t then
                                        t = {}
                                        byMap[mapName] = t
                                    end
                                    t[disp] = REPEATABLE_ROOTS[rt.id] and "repeat" or source
                                    local stepLabel = ""
                                    for _, c in ipairs(rt.children or {}) do
                                        if c.id == childId then
                                            if c.name and c.name ~= "" then
                                                stepLabel = c.name
                                            elseif c.desc and c.desc ~= "" then
                                                stepLabel = c.desc
                                            end
                                            break
                                        end
                                    end
                                    if stepLabel == "" then
                                        -- Entry step can be an unnamed guard; show the first
                                        -- named/described goal step instead of an empty target.
                                        for _, c in ipairs(rt.children or {}) do
                                            if c.name and c.name ~= "" then
                                                stepLabel = c.name
                                                break
                                            elseif c.desc and c.desc ~= "" then
                                                stepLabel = c.desc
                                                break
                                            end
                                        end
                                    end
                                    local acquireText = rule.note or ""
                                    if acquireText == "" then
                                        local aps = {}
                                        local conds = rule.requires
                                        if (not conds or #conds == 0) and rule.alternates and rule.alternates[1] then
                                            conds = rule.alternates[1]
                                        end
                                        for _, c in ipairs(conds or {}) do
                                            -- Trigger-box auto-start rules guard only on their own
                                            -- entry step (NoQuest child#0); it is not a player-facing
                                            -- prerequisite, so don't show it as a condition label.
                                            if not (c.t == "NoQuest" and (c.num or 0) == 0
                                                    and rule.child and c.id == rule.child) then
                                                local l = cond_label(c, qm)
                                                if l ~= "" then aps[#aps + 1] = l end
                                            end
                                        end
                                        if #aps > 0 then
                                            acquireText = "满足条件（" .. table.concat(aps, " + ") .. "）后进入地图自动触发"
                                        else
                                            acquireText = "进入地图触发点自动触发"
                                        end
                                    end
                                    add_avail_info(mapName, disp, info_text({
                                        rt.desc or "",
                                        "接取：" .. acquireText,
                                        stepLabel ~= "" and ("目标：" .. stepLabel) or "",
                                    }))
                                else
                                    blockedSeenRoot[rt.id] = true
                                    local mapName, source
                                    if rule.map and rule.map ~= "" then
                                        mapName, source = rule.map, (rule.source or "trigger")
                                    else
                                        mapName, source = resolve_maps({
                                            name = rt.name, qid = rt.id, root = rt.id, npc = nil,
                                            desc = (rt.name or "") .. "。" .. (rt.desc or ""),
                                        })
                                    end
                                    local reason
                                    if not ready then
                                        reason = rule_block_reason(qm, rule, rt.id)
                                    elseif not childOk then
                                        reason = "前置步骤进行中"
                                    else
                                        reason = "游戏判定暂不可接"
                                    end
                                    add_blocked(mapName, source, disp, reason)
                                end
                            else
                                -- No rule available (repeatable dailies etc): show in blocked view only.
                                blockedSeenRoot[rt.id] = true
                                local kidsList = rt.children or {}
                                -- Derive the real unmet gates from this root's own step requirements
                                -- before falling back to a generic wording.
                                local reason, bestCount = nil, nil
                                local ownIds = { [rt.id] = true }
                                for _, c in ipairs(kidsList) do ownIds[c.id] = true end
                                local function consider(reqs)
                                    if not reqs or #reqs == 0 then return end
                                    local ps = unmet_cond_labels(qm, reqs, function(c)
                                        -- Requirements pointing into this root's own step chain are
                                        -- internal sequencing guards, not start conditions.
                                        return ownIds[c.id] == true
                                    end)
                                    if #ps > 0 and (not bestCount or #ps < bestCount) then
                                        bestCount = #ps
                                        reason = table.concat(ps, " + ")
                                    end
                                end
                                consider(rt.reqs)
                                for _, c in ipairs(kidsList) do consider(c.reqs) end
                                if reason or #kidsList > 0 then
                                    if not reason then
                                        if rt.name and rt.name:find("门派日常", 1, true) then
                                            reason = "日常轮换条件"
                                        else
                                            -- Wrapper/auto-start roots with no explicit requirement rows:
                                            -- say so plainly instead of a misleading generic phrase.
                                            reason = "随相关主线/支线剧情推进自动触发（无需手动接取）"
                                        end
                                    end
                                    local giver = rt.npc and md.npcNames[rt.npc] or nil
                                    local disp = with_giver(rt.name, giver)
                                    local mapName, source = resolve_maps({
                                        name = rt.name, qid = rt.id, root = rt.id, npc = rt.npc,
                                        desc = (rt.name or "") .. "。" .. (rt.desc or ""),
                                    })
                                    add_blocked(mapName, source, disp, reason)
                                end
                                -- A root with no child steps (e.g. 11942 莲湖会晤) is only an
                                -- auto-completed wrapper; it is not a player-startable task.
                            end
                        end
                    end
                end
            end
            -- Generic inheritance: hidden trigger events named after an NPC can omit the
            -- missable/mutual-exclusion gates carried by that NPC's visible quest request.
            -- If both share the same PreQuest gate, inherit the visible step's NoQuest gates.
            local scene_npc_steps = {}
            for _, rr2 in pairs(runtimeRows or {}) do
                if rr2.npc and rr2.owner and rr2.owner ~= 0 and rr2.reqs then
                    local lst = scene_npc_steps[rr2.npc]
                    if not lst then lst = {}; scene_npc_steps[rr2.npc] = lst end
                    lst[#lst + 1] = rr2
                end
            end
            local function scene_effective_reqs(ev)
                local base = ev.reqs or {}
                if not ev.npc then return base end
                local cands = scene_npc_steps[ev.npc]
                if not cands then return base end
                local ev_pre = {}
                for _, q in ipairs(base) do
                    if q.t == "PreQuest" then ev_pre[#ev_pre + 1] = string.format("%d#%d", tonumber(q.id) or 0, tonumber(q.num) or 0) end
                end
                if #ev_pre == 0 then return base end
                for _, rr in ipairs(cands) do
                    local share = false
                    for _, q in ipairs(rr.reqs or {}) do
                        if q.t == "PreQuest" then
                            local sig = string.format("%d#%d", tonumber(q.id) or 0, tonumber(q.num) or 0)
                            for _, ep in ipairs(ev_pre) do if ep == sig then share = true; break end end
                        end
                        if share then break end
                    end
                    if share then
                        local out, seen = {}, {}
                        for _, q in ipairs(base) do
                            out[#out + 1] = q
                            seen[tostring(q.t) .. "#" .. string.format("%d#%d", tonumber(q.id) or 0, tonumber(q.num) or 0)] = true
                        end
                        for _, q in ipairs(rr.reqs or {}) do
                            if q.t == "NoQuest" then
                                local key = tostring(q.t) .. "#" .. string.format("%d#%d", tonumber(q.id) or 0, tonumber(q.num) or 0)
                                if not seen[key] then out[#out + 1] = q; seen[key] = true end
                            end
                        end
                        return out
                    end
                end
                return base
            end
            -- Scene trigger events: shown in the same map lists, separated by source "scene".
            local sceneWip = {}
            for _, ev in ipairs(sceneEvents) do
                local _out_root = tonumber(ev.outcome_root) or 0
                local _covered_by_rule = (_out_root > 0) and (get_event_rule(_out_root) ~= nil)
                if not _covered_by_rule then
                local ereqs = scene_effective_reqs(ev)
                local st = nil
                local scene_active = false
                local scene_failed = false
                local scene_hidden = false
                if ev.repeatable and ev.hidden_root then
                    local okr, rst = pcall(function() return qm:GetQuestStep(ev.hidden_root) end)
                    if okr and type(rst) == "number" and rst >= 4 then scene_hidden = true end
                end
                -- A requirement-free entry scene (e.g. 18543 同情心·归宿后续) ignores
                -- its own root guards so it can show before the root activates; once
                -- the hidden root itself is finished, the branch is over and the scene
                -- must not stay "可接" forever when its trigger step was skipped/cleaned.
                if not scene_hidden and ev.entry_open and ev.hidden_root then
                    local okr, rst = pcall(function() return qm:GetQuestStep(ev.hidden_root) end)
                    if okr and type(rst) == "number" and rst >= 4 then scene_hidden = true end
                end
                if not scene_hidden and ev.close_reqs and #ev.close_reqs > 0 then
                    if reqs_state({reqs=ev.close_reqs}, qm) == true then scene_hidden = true end
                end
                if scene_hidden then
                    st = nil
                elseif ev.row then
                    local okq, qstep = pcall(function() return qm:GetQuestStep(ev.row) end)
                    if okq and type(qstep) == "number" then
                        if qstep == 1 or qstep == 3 then scene_active = true
                        elseif qstep == 2 then scene_failed = true; st = false
                        elseif qstep == 0 or (ev.repeatable and qstep == 4) then
                            if ev.step_only then
                                -- Optional post-quest NPC talk: only the game's own
                                -- activation state (step 1/3) makes it available.
                                -- Before the story gate is met show 未达; if the gate
                                -- is met but this branch was never activated (step 0,
                                -- e.g. unchosen parallel chat), hide instead of 可接.
                                local rs = nil
                                if ereqs and #ereqs > 0 then
                                    rs = reqs_state({ reqs = ereqs }, qm)
                                end
                                if rs == false then st = false else st = nil end
                            elseif ev.entry_open then
                                -- A requirement-free entry trigger opens this hidden
                                -- chain on the map (e.g. JHTriggerBox28081 -> 入府一叙).
                                -- Ignore only the chain's own bookkeeping reqs; real
                                -- external requirements still decide availability.
                                local ext = {}
                                for _, q in ipairs(ereqs or {}) do
                                    local selfq = (q.t == "HasQuest" or q.t == "PreQuest" or q.t == "NoQuest" or q.t == "FinishQuest")
                                        and (q.id == ev.row or q.id == ev.hidden_root or q.id == ev.root)
                                    if not selfq then ext[#ext + 1] = q end
                                end
                                if #ext == 0 then st = true
                                else st = reqs_state({ reqs = ext }, qm) end
                            elseif ereqs and #ereqs > 0 then
                                local rs = reqs_state({ reqs = ereqs }, qm)
                                if rs == true then st = true
                                elseif rs == false then st = false end
                            else
                                st = false
                            end
                        elseif qstep == 4 then st = nil
                        else st = false end
                    end
                else
                    st = reqs_state({ reqs = ereqs }, qm)
                end
                local has_hasquest = false
                local hasquest_finished = false
                for _, rr in ipairs(ereqs or {}) do
                    if rr.t == "HasQuest" then
                        has_hasquest = true
                        local okh, hst = pcall(function() return qm:GetQuestStep(rr.id) end)
                        if okh and type(hst) == "number" and hst >= 4 then
                            hasquest_finished = true
                        end
                    end
                end
                if scene_active then
                    -- The game has already started this scene step: it is in progress,
                    -- never "可接". Surface it in the 进行中 tab (current map aware).
                    local swMap = ev.map or "未知地图"
                    local swName = clean(ev.name)
                    if ev.area and ev.area ~= swMap and curMapDisp == ev.area then
                        swMap = curMapDisp
                        swName = swName .. "（" .. ev.map .. "）"
                    end
                    sceneWip[#sceneWip + 1] = { map = swMap, name = swName, detail = ev.cond or "" }
                elseif st == true then
                    local mapName = ev.map or "未知地图"
                    local dispBase = clean(ev.name)
                    if ev.area and ev.area ~= mapName and curMapDisp == ev.area then
                        mapName = curMapDisp
                        dispBase = dispBase .. "（" .. ev.map .. "）"
                    end
                    local giverDisp = clean(ev.giver or "场景事件")
                    local nameDisp = clean(ev.name)
                    local disp = dispBase
                    if not (giverDisp ~= "场景事件" and string.sub(nameDisp, 1, #giverDisp) == giverDisp) then
                        disp = dispBase .. "（" .. giverDisp .. "）"
                    end
                    local t = byMap[mapName]
                    if not t then t = {}; byMap[mapName] = t end
                    if not t[disp] then
                        t[disp] = ev.repeatable and "repeat" or "scene"
                        total = total + 1
                        add_avail_info(mapName, disp, ev.cond or "")
                    end
                elseif st == false and not hasquest_finished then
                    local reason = nil
                    if ereqs and #ereqs > 0 then
                        local ps = unmet_cond_labels(qm, ereqs, function(c)
                            -- Guard rows (the event's own row / parent root) are bookkeeping,
                            -- not player-facing requirements.
                            if c.t == "NoQuest" and ((c.num or 0) >= 4) and
                                (c.id == ev.row or c.id == ev.root) then
                                return true
                            end
                            return has_hasquest and (c.t == "PreQuest" or c.t == 4)
                                and c.id == ev.row
                        end)
                        if #ps > 0 then reason = table.concat(ps, " + ") end
                    end
                    if not reason or reason == "" then
                        reason = ev.cond or "条件未满足"
                    end
                    if has_hasquest then
                        -- Hidden story chains stay at step 0 until the game starts them.
                        -- Keep them visible in "未达" with a readable map hint instead of
                        -- silently dropping them (otherwise e.g. 仙人渡 提举司 scene is invisible).
                        local hint = "推进「" .. (ev.map or "对应地图") .. "」相关前置剧情"
                        local fixed, seen = {}, {}
                        for part in string.gmatch(reason, "[^+]+") do
                            part = (part:gsub("^%s+", ""):gsub("%s+$", ""))
                            if part == "已接关联前置剧情" or part == "开启关联前置剧情"
                                or part == "完成关联前置剧情" then
                                part = hint
                            end
                            if part ~= "" and not seen[part] then
                                seen[part] = true
                                fixed[#fixed + 1] = part
                            end
                        end
                        if #fixed > 0 then reason = table.concat(fixed, " + ") end
                    end
                    if ev.prev_event and ev.prev_event ~= "" then
                        reason = "先完成「" .. ev.prev_event .. "」"
                    end
                    if reason == "完成关联前置剧情" then
                        local mn = ev.map or "对应地图"
                        reason = "推进「" .. mn .. "」相关前置剧情"
                    elseif reason == "不可与已完成关联前置剧情共存（互斥）" then
                        reason = "关联前置隐藏剧情已完成（互斥无法再接）"
                    end
                    if scene_failed then
                        reason = "剧情分支已失败（不可再接）"
                    elseif ev.name and ev.name ~= "" then
                        -- A prerequisite row inherited the same display title as this event
                        -- (e.g. 江小彤 chain). Mark it as 前序 so it never reads like a
                        -- self-referential "complete this task itself".
                        local evbase = tostring(ev.name):gsub("（%d+）$", "")
                        for _, nm in ipairs({ev.name, evbase}) do
                            local pat = tostring(nm):gsub("([%(%)%.%%%+%-%*%?%[%]%^])", "%%%1")
                            reason = reason:gsub("完成「" .. pat .. "」", "完成前序「" .. nm .. "」", 1)
                        end
                    end
                    local bmap = ev.map or "未知地图"
                    local bname = ev.name or "场景事件"
                    if ev.area and ev.area ~= bmap and curMapDisp == ev.area then
                        bmap = curMapDisp
                        bname = bname .. "（" .. ev.map .. "）"
                    end
                    add_blocked(bmap, "scene", bname, reason)
                end
                end
            end
            local arr = {}
            for m, t in pairs(byMap) do
                local names = {}
                for n in pairs(t) do
                    names[#names + 1] = n
                end
                table.sort(names)
                local srcs = {}
                for _, n in ipairs(names) do
                    srcs[#srcs + 1] = t[n]
                end
                arr[#arr + 1] = { m = m, names = names, srcs = srcs }
            end
            table.sort(arr, function(a, b)
                if #a.names ~= #b.names then
                    return #a.names > #b.names
                end
                return a.m < b.m
            end)
            -- In-progress side quests: root step 1..3, mapped and grouped exactly like available ones.
            local wipByMap = {}
            local wipInfoByMap = {}
            local function add_wip_info(mapName, name, detail)
                detail = info_text({ detail })
                if detail == "" then return end
                local t = wipInfoByMap[mapName]
                if not t then t = {}; wipInfoByMap[mapName] = t end
                if not t[name] or t[name] == "" then t[name] = detail end
            end
            local wipTotal = 0
            for _, sw in ipairs(sceneWip) do
                local sm = sw.map or "未知地图"
                local t = wipByMap[sm]
                if not t then t = {}; wipByMap[sm] = t end
                if not t[sw.name] then
                    t[sw.name] = "scene"
                    wipTotal = wipTotal + 1
                    add_wip_info(sm, sw.name, sw.detail or "")
                end
            end
            if runtimeRoots then
                for _, rt in ipairs(runtimeRoots) do
                    local okr2, rst2 = pcall(function() return qm:GetQuestStep(rt.id) end)
                    -- QuestStep: 0=未开始, 1=进行中, 2=失败, 4=完成. Only step 1 is in progress;
                    -- failed branches (e.g. unchosen 异种金蝎/毒物商人) stay at 2 and must not be shown.
                    if okr2 and rst2 == 1 and not WIP_IGNORE_ROOTS[rt.id]
                            and not seenRoot[rt.id] and not blockedSeenRoot[rt.id] then
                        local activeChild = nil
                        local anyChildDone = false
                        local stepName = ""
                        local activeText = ""
                        for _, c in ipairs(rt.children) do
                            local okc2, cst2 = pcall(function() return qm:GetQuestStep(c.id) end)
                            if okc2 and cst2 == 4 then anyChildDone = true end
                            if okc2 and cst2 == 1 then
                                if not activeChild then activeChild = c end
                                activeText = activeText .. "。" .. (c.name or "") .. "。" .. (c.desc or "")
                                local nm = c.name
                                if (not nm or nm == "") then nm = c.desc end
                                if (stepName == "") and nm and nm ~= "" then
                                    stepName = nm
                                end
                            end
                        end
                        -- A root stuck at 1 with completed child steps but no active child is stale
                        -- (e.g. 28800 凌波仙子手札下册); don't report it as in progress.
                        if activeChild or not anyChildDone then
                        local disp = rt.name
                        if stepName ~= "" then disp = rt.name .. " · " .. stepName end
                        local fake = {
                            qid = activeChild and activeChild.id or rt.id,
                            root = rt.id,
                            npc = activeChild and activeChild.npc or nil,
                            finNpc = activeChild and activeChild.finNpc or nil,
                            desc = activeText .. "。" .. (rt.name or "") .. "。" .. (rt.desc or ""),
                        }
                        local mapName, source = resolve_maps(fake)
                        if mapName == "未知地图" then
                            local rrule = get_event_rule(rt.id)
                            if rrule and rrule.map and rrule.map ~= "" then
                                mapName, source = rrule.map, (rrule.source or "wiki")
                            end
                        end
                        if mapName == "未知地图" then
                            -- fallback 1: map of the questline's own talk/accept step (same rule as the available view)
                            for _, c in ipairs(rt.children) do
                                if c.npc then
                                    local m1, s1 = resolve_maps({ qid = c.id, root = rt.id, npc = c.npc, finNpc = c.finNpc, desc = (c.name or "") .. "。" .. (c.desc or "") })
                                    if m1 ~= "未知地图" then mapName, source = m1, s1; break end
                                end
                            end
                        end
                        if mapName == "未知地图" then
                            -- fallback 2: any linked child map asset of the same questline
                            for _, c in ipairs(rt.children) do
                                if md.questMaps[c.id] then
                                    local m2, s2 = resolve_maps({ qid = c.id, root = rt.id, npc = c.npc, desc = "" })
                                    if m2 ~= "未知地图" then mapName, source = m2, s2; break end
                                end
                            end
                        end
                        if mapName == "未知地图" then
                            -- fallback 3: root's own linked map asset if unique
                            local rq = md.questMaps and md.questMaps[rt.id] or nil
                            if rq and #rq == 1 then
                                mapName, source = md.maps[rq[1]] or "未知地图", "asset"
                            end
                        end
                        if mapName == "未知地图" then
                            -- fallback 4: an NPC mentioned in the quest text (generic NPC name -> map dictionary)
                            local allText = activeText .. "。" .. (rt.desc or "")
                            for _, c in ipairs(rt.children) do
                                allText = allText .. "。" .. (c.name or "") .. "。" .. (c.desc or "")
                            end
                            local m4 = resolve_npc_mentions(allText)
                            if m4 then mapName, source = m4, "npc" end
                        end
                        if mapName == "未知地图" and rt.npc and md.npcMaps and md.npcMaps[rt.npc] and #md.npcMaps[rt.npc] == 1 then
                            -- fallback 5: unique giver-NPC map
                            mapName, source = md.maps[md.npcMaps[rt.npc][1]] or "未知地图", "npc"
                        end
                        local t = wipByMap[mapName]
                        if not t then
                            t = {}
                            wipByMap[mapName] = t
                        end
                        if not t[disp] then wipTotal = wipTotal + 1 end
                        t[disp] = source
                        add_wip_info(mapName, disp, info_text({
                            rt.desc or "",
                            activeText or "",
                            stepName ~= "" and ("当前：" .. stepName) or "",
                        }))
                        end
                    end
                end
            end
            local arrW = {}
            for m, t in pairs(wipByMap) do
                local names = {}
                for n in pairs(t) do names[#names + 1] = n end
                table.sort(names)
                local srcs = {}
                for _, n in ipairs(names) do srcs[#srcs + 1] = t[n] end
                arrW[#arrW + 1] = { m = m, names = names, srcs = srcs }
            end
            table.sort(arrW, function(a, b)
                if #a.names ~= #b.names then return #a.names > #b.names end
                return a.m < b.m
            end)
            local totalShown = 0
            for _, it in ipairs(arr) do totalShown = totalShown + #it.names end
            local lines = {}
                        lines[1] = "TOTAL=" .. totalShown .. " MAPS=" .. #arr
            local cur, curkind = current_map(byMap)
            lines[2] = "CURMAP=" .. (cur or "-")
            lines[3] = "CURKIND=" .. (curkind or "unknown")
            for _, it in ipairs(arr) do
                lines[#lines + 1] = "MAP " .. clean(it.m) .. " | " .. #it.names .. " | "
                    .. clean(table.concat(it.names, "、")) .. " | " .. table.concat(it.srcs, ",")
                local infos = infoByMap[it.m] or {}
                for _, n in ipairs(it.names) do
                    local d = infos[n]
                    if d and d ~= "" then
                        lines[#lines + 1] = "INFO " .. clean(it.m) .. " | " .. clean(n) .. " | " .. d
                    end
                end
            end
            local wcur, wcurkind = current_map(wipByMap)
            lines[#lines + 1] = "WIP=" .. wipTotal
            lines[#lines + 1] = "WMAPS=" .. #arrW
            lines[#lines + 1] = "WCURMAP=" .. (wcur or "-")
            lines[#lines + 1] = "WCURKIND=" .. (wcurkind or "unknown")
            for _, it in ipairs(arrW) do
                lines[#lines + 1] = "WMAP " .. clean(it.m) .. " | " .. #it.names .. " | "
                    .. clean(table.concat(it.names, "、")) .. " | " .. table.concat(it.srcs, ",")
                local infos = wipInfoByMap[it.m] or {}
                for _, n in ipairs(it.names) do
                    local d = infos[n]
                    if d and d ~= "" then
                        lines[#lines + 1] = "WINFO " .. clean(it.m) .. " | " .. clean(n) .. " | " .. d
                    end
                end
            end
            lines[#lines + 1] = "BLOCKED=" .. blockedTotal
            local bmaps = {}
            for m in pairs(blockedByMap) do bmaps[#bmaps + 1] = m end
            table.sort(bmaps)
            for _, m in ipairs(bmaps) do
                local list = blockedByMap[m]
                table.sort(list, function(a, b)
                    if a.name ~= b.name then return a.name < b.name end
                    return a.cond < b.cond
                end)
                for _, it in ipairs(list) do
                    lines[#lines + 1] = "BLOCK " .. clean(m) .. " | " .. clean(it.name)
                        .. " | " .. clean(it.cond) .. " | " .. tostring(it.src)
                end
            end
            local f = io.open(OUT, "w")
            if f then
                f:write(table.concat(lines, "\n"))
                f:close()
                ensure_overlay()
            end
        end)
        if not ok then
            local f = io.open(OUT, "w")
            if f then
                f:write("ERROR " .. tostring(err))
                f:close()
            end
        end
    end)
    return false
end)