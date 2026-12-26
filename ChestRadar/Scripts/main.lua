-- ============================================================================
-- ChestRadar — 宝箱雷达 / Chest Radar
-- 作者 / Author: elongou
-- 本 mod 免费分享，禁止倒卖！付费购买即是被倒卖，请立即申请退款并向平台举报。
-- This mod is FREE. NOT FOR SALE. If you paid for it, you were scammed — request a refund and report the seller.
-- ============================================================================
-- ChestRadar: READ-ONLY chest locator. No writes to any game object.
-- Filters out opened chests (mesh name contains "Open"). Writes results to radar.txt in this mod's folder.
local _ue_ok, UEHelpers = pcall(require, "UEHelpers")
if not _ue_ok or not UEHelpers then
    print("[ChestRadar] UEHelpers not found - please reinstall/update UE4SS (shared module missing). Mod disabled.\n")
    return
end

-- Resolve output path to this mod's folder (no hardcoded paths, works wherever the mod is installed)
local OUT = "radar.txt"
do
    local ok, info = pcall(function() return debug.getinfo(1, "S") end)
    local src = ok and info and info.source or ""
    src = tostring(src):gsub("^@", "")
    local dir = src:match("^(.*)[/\\]Scripts[/\\][^/\\]+$") or src:match("^(.*)[/\\][^/\\]+$")
    if dir and #dir > 0 then OUT = dir .. "/radar.txt" end
end
local INTERVAL = 1000
print("[ChestRadar] output: " .. OUT .. "\n")

-- Auto-launch the desktop overlay exe (if present) when the mod loads.
do
    local exe = OUT:gsub("radar%.txt$", "ChestRadarOverlay.exe")
    local f = io.open(exe, "rb")
    if f then
        f:close()
        local ok, err = pcall(os.execute, 'start "" "' .. exe .. '"')
        print("[ChestRadar] overlay launch: " .. tostring(ok) .. " " .. tostring(err) .. "\n")
    end
end

local CHEST_CLASSES = {
    "BP_GatherStaticMesh_BaoXiang_C", "BP_GatherStaticMesh_BaoXiang01_C",
    "BP_GatherStaticMesh_BaoXiang02_C", "BP_GatherStaticMesh_BaoXiang03_C",
    "BP_GatherStaticMesh_BaoXiang04_C", "BP_GatherStaticMesh_BaoXiang05_C",
    "BP_GatherStaticMesh_BaoXiang06_C", "BP_GatherStaticMesh_BaoXiang07_C",
    "BP_GatherStaticMesh_BaoXiang08_C", "BP_GatherStaticMesh_BaoXiang09_C",
    "BP_GatherStaticMesh_BaoXiang10_C", "BP_GatherStaticMesh_BaoXiang11_C",
    "BP_GatherStaticMesh_BaoXiang12_C", "BP_GatherStaticMesh_BaoXiang13_C",
    "BP_GatherStaticMesh_BaoXiang14_C", "BP_GatherStaticMesh_BaoXiang15_C",
    "BP_GatherStaticMesh_BaoXiang2_C", "BP_GatherStaticMesh_BaoXiang_1_C",
    "BP_GatherStaticMesh_BaoXiang_3_C",
}

local function getLoc(actor)
    local ok, loc = pcall(function() return actor:K2_GetActorLocation() end)
    if ok and loc then return loc.X, loc.Y, loc.Z end
    local ok2, loc2 = pcall(function() return actor:GetActorLocation() end)
    if ok2 and loc2 then return loc2.X, loc2.Y, loc2.Z end
    return nil
end

local function dirArrow(dx, dy)
    local a
    if math.atan2 then a = math.atan2(dy, dx) else a = math.atan(dy, dx) end
    a = a * 180 / math.pi
    local idx = math.floor((a + 22.5) / 45) % 8
    local arrows = { "→", "↗", "↑", "↖", "←", "↙", "↓", "↘" }
    return arrows[idx + 1]
end

-- build set of chest owner-names whose mesh is in "Open" state (already looted)
local function getOpenedOwners()
    local opened = {}
    local comps = FindAllOf("StaticMeshComponent")
    if not comps then return opened end
    for _, c in ipairs(comps) do
        local okf, fn = pcall(function() return c:GetFullName() end)
        if okf and fn and fn:find("BaoXiang", 1, true) then
            local oks, sm = pcall(function() return c.StaticMesh end)
            if oks and sm then
                local okm, smn = pcall(function() return sm:GetFullName() end)
                if okm and smn and smn:find("Open", 1, true) then
                    local owner = fn:match("([^%.]+)%.StaticMesh") or fn:match("([^%.]+)$")
                    if owner then opened[owner] = true end
                end
            end
        end
    end
    return opened
end

LoopAsync(INTERVAL, function()
    ExecuteInGameThread(function()
        local ok, err = pcall(function()
            local player = UEHelpers.GetPlayer()
            if not player then return end
            local px, py, pz = getLoc(player)
            if not px then return end
            local opened = getOpenedOwners()

            local boxes = {}
            for _, cn in ipairs(CHEST_CLASSES) do
                local okf, arr = pcall(FindAllOf, cn)
                if okf and arr then
                    for _, a in ipairs(arr) do
                        local okn, afn = pcall(function() return a:GetFullName() end)
                        local an = okn and afn and afn:match("([^%.]+)$") or nil
                        if an and opened[an] then
                            -- skip opened chest
                        else
                            local x, y, z = getLoc(a)
                            if x then
                                local dx, dy, dz = x - px, y - py, z - pz
                                boxes[#boxes + 1] = {
                                    d = math.sqrt(dx*dx+dy*dy+dz*dz), dx = dx, dy = dy, x = x, y = y, z = z
                                }
                            end
                        end
                    end
                end
            end
            table.sort(boxes, function(a, b) return a.d < b.d end)

            local lines = {}
            if #boxes > 0 then
                local b = boxes[1]
                local hdist = math.floor(math.sqrt(b.dx*b.dx + b.dy*b.dy))
                lines[1] = "NEAR=" .. hdist .. " " .. dirArrow(b.dy, b.dx) .. " COUNT=" .. #boxes
                    .. " DX=" .. math.floor(b.dx) .. " DY=" .. math.floor(b.dy)
            else
                lines[1] = "NEAR=- COUNT=0"
            end
            for i, b in ipairs(boxes) do
                if i <= 10 then
                    lines[#lines + 1] = string.format("#%d %.0f %.0f %.0f", i, b.d, b.x, b.y)
                end
            end
            local f = io.open(OUT, "w")
            if f then f:write(table.concat(lines, "\n")); f:close() end
        end)
        if not ok then
            local f = io.open(OUT, "w")
            if f then f:write("ERROR " .. tostring(err)); f:close() end
        end
    end)
    return false
end)
