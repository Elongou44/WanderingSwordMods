-- ============================================================================
-- BagHighlight — 背包更优装备高亮 / Better-Item Highlight
-- 作者 / Author: elongou
-- 本 mod 免费分享，禁止倒卖！付费购买即是被倒卖，请立即申请退款并向平台举报。
-- This mod is FREE. NOT FOR SALE. If you paid for it, you were scammed — request a refund and report the seller.
-- ============================================================================
-- BagHighlight (standalone mod): compare total item stats (base + per-instance Actions)
-- Target character = the character shown on the team equip panel (read its TXT_Name text).
-- name -> team index mapping is learned at runtime: whenever a member's equipment changes
-- while the equip panel shows that name, the member is recorded for that name.
-- Default target = TeamInfos[1] (hero). Highlight via IMG_Focus visible on better same-type items.

local itemdb = require("itemdb")
local npcnames = require("npcnames")

local function Log(msg)
    print("[BagHighlight] " .. tostring(msg) .. "\n")
end

local WEAPON = { Sword = true, Sabre = true, Spear = true, Fist = true, HiddenWeapon = true }
local IMG_PREFIX = ".WidgetTree.ItemDisplay.WidgetTree.CMP.WidgetTree."

local imgMap = nil
local function rebuildImageMap()
    imgMap = {}
    local images = FindAllOf("Image")
    if not images then return end
    for _, img in ipairs(images) do
        local okf, fn = pcall(function() return img:GetFullName() end)
        if okf and fn then
            local p = fn:match("^%S+ (.+)$") or fn
            if p:find("BPEntry_Item_WDT_C", 1, true) then
                imgMap[p] = img
            end
        end
    end
end

local function getImg(cpath, leaf)
    if not imgMap then return nil end
    return imgMap[cpath .. IMG_PREFIX .. leaf]
end

local function getTeamManager()
    local m = StaticFindObject("/Script/JH.Default__ManagerFuncLib")
    if not m or not m:IsValid() then return nil end
    local ok, tm = pcall(function() return m:GetTeamManager() end)
    if ok and tm and tm:IsValid() then return tm end
    return nil
end

local function specScore(spec, defId)
    local score = 0
    local d = defId and itemdb[defId] or nil
    if d and d.s then
        for _, st in ipairs(d.s) do score = score + st[2] end
    end
    local okA, arr = pcall(function() return spec.Actions end)
    if okA and arr then
        pcall(function()
            arr:ForEach(function(Index, Elem)
                local ok1, s = pcall(function() return Elem:get() end)
                if ok1 and s then
                    local num = nil
                    pcall(function() num = s.Num end)
                    if type(num) == "number" then score = score + num end
                end
            end)
        end)
    end
    return score
end

-- list of { index, npc, sig, map }
local function getTeamList()
    local list = {}
    local tm = getTeamManager()
    if not tm then return list end
    local ok, arr = pcall(function() return tm.TeamInfos end)
    if not ok or not arr then return list end
    pcall(function()
        arr:ForEach(function(Index, Elem)
            local ok1, t = pcall(function() return Elem:get() end)
            if ok1 and t and t:IsValid() then
                local nid = nil
                pcall(function() nid = t.NPCId end)
                local sig = {}
                local eqMap = {}
                local ok2, eq = pcall(function() return t.EquipmentSpecs end)
                if ok2 and eq then
                    pcall(function()
                        eq:ForEach(function(i2, e2)
                            local ok3, e = pcall(function() return e2:get() end)
                            if ok3 and e then
                                local okid, id = pcall(function() return e.ItemDefId end)
                                if okid and id then
                                    sig[#sig + 1] = tostring(id)
                                    local d = itemdb[id]
                                    if d and d.s and d.s[1] then
                                        eqMap[d.t] = { v = specScore(e, id), defId = id }
                                    end
                                end
                            end
                        end)
                    end)
                end
                list[#list + 1] = { index = Index, npc = nid, sig = table.concat(sig, ","), map = eqMap }
            end
        end)
    end)
    return list
end

-- read the selected character name from the team equip panel
local nameTextBlock = nil
local lastNameScan = -100
local function getEquipPanelName(tick)
    if nameTextBlock and nameTextBlock:IsValid() then
        local ok, txt = pcall(function() return nameTextBlock:GetText():ToString() end)
        if ok and type(txt) == "string" and txt ~= "" then return txt end
    end
    if tick - lastNameScan < 3 then return nil end
    lastNameScan = tick
    local texts = FindAllOf("TextBlock")
    if not texts then return nil end
    for _, t in ipairs(texts) do
        local okf, fn = pcall(function() return t:GetFullName() end)
        if okf and fn and fn:find("BPMV_Team_Equip_V3_C_2147479965", 1, true) and fn:find("TXT_Name", 1, true) then
            nameTextBlock = t
            local ok, txt = pcall(function() return t:GetText():ToString() end)
            if ok and type(txt) == "string" then return txt end
        end
    end
    return nil
end

local function findBagOwner()
    local grids = FindAllOf("BP_ItemGridWDT_C")
    if not grids then return nil end
    for _, g in ipairs(grids) do
        local okf, fn = pcall(function() return g:GetFullName() end)
        if okf and fn then
            local p = fn:match("^%S+ (.+)$") or fn
            if p:find("Transient", 1, true) and p:find("BPMV_JHBackpack_Basic_C_", 1, true) then
                local n = 0
                pcall(function() n = g.ListItems:GetArrayNum() end)
                if n > 0 then
                    local owner = p:match("(BPMV_JHBackpack_Basic_C_%d+)%.")
                    if owner then return owner end
                end
            end
        end
    end
    return nil
end

local marked = {}
local lastSummary = nil
local lastEquippedSig = nil
local lastTargetLog = nil
local didReset = false
local lastSigs = {}
local nameToIndex = {}
local lastKnownName = nil

local function resetAllCells()
    local cells = FindAllOf("BPEntry_Item_WDT_C")
    if not cells then return false end
    if not imgMap then rebuildImageMap() end
    local n = 0
    for _, c in ipairs(cells) do
        local okf, fn = pcall(function() return c:GetFullName() end)
        if okf and fn then
            local cpath = fn:match("^%S+ (.+)$") or fn
            if cpath:find("BPEntry_Item_WDT_C", 1, true) then
                n = n + 1
                local it = getImg(cpath, "IMG_Item")
                if it then pcall(function() it:SetRenderOpacity(1.0) end) end
                local nm = getImg(cpath, "IMG_NewMark")
                if nm then pcall(function() nm:SetVisibility(2) end) end
                local fc = getImg(cpath, "IMG_Focus")
                if fc then pcall(function() fc:SetVisibility(2) end) end
                local bg = nil
                pcall(function() bg = c.JHGPCBtn_ActiveBG end)
                if bg then pcall(function() bg:SetVisibility(1) end) end
            end
        end
    end
    return n > 0
end

local tick = 0

local function work()
    tick = tick + 1
    if not didReset then
        if not resetAllCells() then return end
        didReset = true
        Log("reset all cell visuals done")
    end
    local curName = getEquipPanelName(tick)
    if curName then curName = curName:match("^%s*(.-)%s*$") end
    if curName and curName ~= "" then lastKnownName = curName end
    local teamList = getTeamList()
    -- learn mapping fallback: equipment changed for member i while equip panel shows lastKnownName
    for _, m in ipairs(teamList) do
        local prev = lastSigs[m.index]
        if prev ~= nil and prev ~= m.sig and lastKnownName then
            nameToIndex[lastKnownName] = m.index
            Log("learned: " .. tostring(lastKnownName) .. " -> team[" .. tostring(m.index) .. "] npc" .. tostring(m.npc))
        end
        lastSigs[m.index] = m.sig
    end
    -- primary: match the equip-panel character name with team members' NPC names
    local target = nil
    if lastKnownName and lastKnownName ~= "" then
        for _, m in ipairs(teamList) do
            local nm = npcnames[m.npc or 0]
            if m.npc == 0 then nm = npcnames[1] end
            if nm == lastKnownName then target = m break end
        end
    end
    if not target then
        local targetIdx = nameToIndex[lastKnownName or ""] or 1
        for _, m in ipairs(teamList) do
            if m.index == targetIdx then target = m break end
        end
    end
    if not target and #teamList > 0 then target = teamList[1] end
    local owner = findBagOwner()
    if not owner or not target then return end
    local equipped = target.map

    local tlog = tostring(lastKnownName) .. " -> team[" .. tostring(target.index) .. "] npc" .. tostring(target.npc)
    if tlog ~= lastTargetLog then
        lastTargetLog = tlog
        Log("target: " .. tlog)
    end

    local cells = FindAllOf("BPEntry_Item_WDT_C")
    if not cells then return end
    local betterCount, total = 0, 0
    local betterList = {}
    local prefix = owner .. "."
    local needRebuild = false
    for _, c in ipairs(cells) do
        local okf, fn = pcall(function() return c:GetFullName() end)
        if okf and fn then
            local cpath = fn:match("^%S+ (.+)$") or fn
            if cpath:find(prefix, 1, true) then
                if not getImg(cpath, "IMG_Focus") then needRebuild = true end
                total = total + 1
                local spec = nil
                local okb, bd = pcall(function() return c.BindedDataObject end)
                if okb and bd then
                    local okg, it = pcall(function() return bd:get() end)
                    if okg then spec = it end
                end
                local defId = nil
                if spec then pcall(function() defId = spec.ItemDefId end) end
                local better = false
                local d = defId and itemdb[defId] or nil
                local score = nil
                if d and d.s and d.s[1] then
                    score = specScore(spec, defId)
                    local eq = equipped[d.t]
                    if WEAPON[d.t] then
                        if eq then better = (score > eq.v + 0.0001) end
                    else
                        if eq then better = (score > eq.v + 0.0001) else better = true end
                    end
                end
                local bg = nil
                pcall(function() bg = c.JHGPCBtn_ActiveBG end)
                if bg then
                    if better then
                        betterCount = betterCount + 1
                        betterList[#betterList + 1] = tostring(defId) .. ":" .. tostring(d.t) .. ":" .. string.format("%.1f", score)
                        local fc = getImg(cpath, "IMG_Focus")
                        if fc then
                            local cur = nil
                            pcall(function() cur = fc.Visibility end)
                            if cur ~= 0 then pcall(function() fc:SetVisibility(0) end) end
                        end
                        marked[cpath] = true
                    elseif marked[cpath] then
                        local fc = getImg(cpath, "IMG_Focus")
                        if fc then
                            local cur = nil
                            pcall(function() cur = fc.Visibility end)
                            if cur ~= 2 then pcall(function() fc:SetVisibility(2) end) end
                        end
                        marked[cpath] = nil
                    end
                end
            end
        end
    end
    if needRebuild then
        rebuildImageMap()
    end
    local eparts = {}
    for t, e in pairs(equipped) do
        eparts[#eparts + 1] = t .. "=" .. string.format("%.1f", e.v) .. "(" .. tostring(e.defId) .. ")"
    end
    table.sort(eparts)
    local esig = table.concat(eparts, ", ")
    if esig ~= lastEquippedSig then
        lastEquippedSig = esig
        Log("equipped: " .. esig)
    end
    local summary = total .. "/" .. betterCount
    if summary ~= lastSummary then
        lastSummary = summary
        Log("cells=" .. total .. " better=" .. betterCount .. " [" .. table.concat(betterList, ", ") .. "]")
    end
end

LoopAsync(1000, function()
    ExecuteInGameThread(function()
        local ok, err = pcall(work)
        if not ok then Log("err: " .. tostring(err)) end
    end)
    return false
end)

local n = 0
for _ in pairs(itemdb) do n = n + 1 end
Log("BagHighlight standalone loaded (items=" .. n .. ")")
