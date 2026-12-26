-- ============================================================================
-- MJSZCourier — 名剑山庄驿站 / Mingjian Manor Courier Station
-- 作者 / Author: elongou
-- 本 mod 免费分享，禁止倒卖！付费购买即是被倒卖，请立即申请退款并向平台举报。
-- This mod is FREE. NOT FOR SALE. If you paid for it, you were scammed — request a refund and report the seller.
-- ============================================================================
-- MJSZCourier: 在原版驿站面板中注入可点击的「名剑山庄驿站」条目
-- 名剑山庄门口需要配套 pak：Content/Paks/MJSZ_Gate_P.pak
-- 无快捷键、无轮询；仅在驿站面板打开时一次性注入，鼠标左键点击条目时传送。

-- Resolve log path relative to this mod's folder (works wherever the mod is installed / renamed)
local LOG_PATH = "mjsz_courier.log"
do
    local ok, info = pcall(function() return debug.getinfo(1, "S") end)
    local src = ok and info and info.source or ""
    src = tostring(src):gsub("^@", "")
    local dir = src:match("^(.*)[/\\]Scripts[/\\][^/\\]+$") or src:match("^(.*)[/\\][^/\\]+$")
    if dir and #dir > 0 then LOG_PATH = dir .. "/mjsz_courier.log" end
end

local COST = 100
local TARGET_MAP_ID = 1005
local TARGET_LOCATION = { X = 4300, Y = 11990, Z = 588 }
local LABEL = "　　 名剑山庄驿站" -- 2 个全角空格 + 1 个半角空格，对齐原版文字起始位置

local function log(msg)
    pcall(function()
        local f = io.open(LOG_PATH, "a")
        if f then
            f:write("[MJSZ] " .. tostring(msg) .. "\n")
            f:close()
        end
    end)
end

local function fn(obj)
    if not obj then return "nil" end
    local ok, name = pcall(function() return obj:GetFullName() end)
    if ok then return tostring(name) end
    return "invalid"
end

local row = {
    vbox = nil,
    overlay = nil,
    btn = nil,
    btn_path = nil,
    busy = false,
}

local function get_money_text()
    local ok, result = pcall(function()
        local mf = StaticFindObject("/Script/JH.Default__ManagerFuncLib")
        if not mf then return "no ManagerFuncLib" end
        local mgr = mf:GetItemManager()
        if not mgr then return "no ItemManager" end
        return tostring(mgr:GetMoney())
    end)
    if ok then return result end
    return "error:" .. tostring(result)
end

-- 保留异步换图任务引用，避免被 GC 回收导致转场卡死
local scene_task = nil

local function change_scene(ctx)
    local ok, err = pcall(function()
        local task_cdo = StaticFindObject("/Script/JH.Default__AsyncTaskChangeSceneMap")
        if not task_cdo then error("no Default__AsyncTaskChangeSceneMap") end
        scene_task = task_cdo:ChangeSceneMapWithId(ctx, TARGET_MAP_ID,
            { X = TARGET_LOCATION.X, Y = TARGET_LOCATION.Y, Z = TARGET_LOCATION.Z },
            3, true, true, true, true)
    end)
    if not ok then
        log("change scene failed: " .. tostring(err))
        return false
    end
    log("change scene requested map=" .. tostring(TARGET_MAP_ID) .. " task=" .. fn(scene_task))
    return true
end

local function on_clicked()
    if row.busy then return end
    row.busy = true
    log("=== CLICKED MJSZ station ===")

    local panel = nil
    for _, p in ipairs(FindAllOf("BPVE_UI_CourierStationItemPanel_C") or {}) do
        if fn(p):find("Transient", 1, true) then panel = p break end
    end

    local before = get_money_text()
    log("money before: " .. tostring(before))
    local money_num = tonumber(before)
    if money_num and money_num < COST then
        log("not enough money, abort")
        row.busy = false
        return
    end

    local okd, errd = pcall(function()
        local ifl = StaticFindObject("/Script/JH.Default__ItemFuncLib")
        if not ifl then error("no Default__ItemFuncLib") end
        ifl:AddMoney(-COST)
    end)
    if not okd then
        log("deduct failed: " .. tostring(errd))
        row.busy = false
        return
    end
    log("deducted " .. tostring(COST) .. ", money after: " .. tostring(get_money_text()))

    local ctx = panel
    if panel then
        local okp, pc = pcall(function() return panel:GetOwningPlayer() end)
        if okp and pc then ctx = pc end
    end
    log("change scene ctx=" .. fn(ctx))

    row.btn = nil
    row.overlay = nil
    row.vbox = nil
    row.btn_path = nil

    local ok = change_scene(ctx)
    if not ok then
        log("teleport failed; panel left untouched")
    end
    row.busy = false
end

local function inject_into(vbox, panel)
    local count = vbox:GetChildrenCount()
    log("inject start children=" .. tostring(count))

    local orig = {}
    local existing = nil
    for i = 0, count - 1 do
        local ch = vbox:GetChildAt(i)
        local n = fn(ch)
        if n:find("BPVE_UI_CourierStationTitle_C ", 1, true) or n:find("BPVE_UI_CourierStationItem_C ", 1, true) then
            orig[#orig + 1] = ch
        elseif n:find(".NeoUIOverlayBase", 1, true) then
            existing = ch
            log("found existing custom overlay " .. n)
        else
            log("dropping old custom child " .. n)
        end
    end
    log("orig count=" .. tostring(#orig))

    if existing then
        local ovname = fn(existing)
        local btn, img, txt = nil, nil, nil
        for _, o in ipairs(FindAllOf("NeoUIButtonBase") or {}) do
            if fn(o):find(ovname, 1, true) then btn = o break end
        end
        for _, o in ipairs(FindAllOf("NeoUIImageBase") or {}) do
            if fn(o):find(ovname, 1, true) then img = o break end
        end
        for _, o in ipairs(FindAllOf("NeoUITextBlockBase") or {}) do
            if fn(o):find(ovname, 1, true) then txt = o break end
        end
        if btn then
            -- 原地修正外观：限制为原版宽度、透明全行点击层、背景铺满、文字居中
            pcall(function() local s = existing.Slot; s:SetHorizontalAlignment(1); s:SetVerticalAlignment(0) end)
            pcall(function() btn:SetRenderOpacity(0.0) end)
            pcall(function() local s = btn.Slot; s:SetHorizontalAlignment(0); s:SetVerticalAlignment(0) end)
            if img then
                pcall(function() local s = img.Slot; s:SetHorizontalAlignment(0); s:SetVerticalAlignment(0) end)
            end
            if txt then
                pcall(function() local s = txt.Slot; s:SetHorizontalAlignment(0); s:SetVerticalAlignment(2) end)
                local ktl = StaticFindObject("/Script/Engine.Default__KismetTextLibrary")
                if ktl then
                    local okft, ft = pcall(function() return ktl:Conv_StringToText(LABEL) end)
                    if okft and ft then pcall(function() txt:SetText(ft) end) end
                end
            end
            pcall(function() vbox:InvalidateLayoutAndVolatility() end)
            row.vbox = vbox
            row.overlay = existing
            row.btn = btn
            row.btn_path = fn(btn)
            log("rebound existing row with layout fix btn=" .. fn(btn))
            return true
        end
        log("existing overlay has no btn; removing and rebuilding")
        pcall(function() vbox:RemoveChild(existing) end)
        count = vbox:GetChildrenCount()
        orig = {}
        for i = 0, count - 1 do
            local ch = vbox:GetChildAt(i)
            local n = fn(ch)
            if n:find("BPVE_UI_CourierStationTitle_C ", 1, true) or n:find("BPVE_UI_CourierStationItem_C ", 1, true) then
                orig[#orig + 1] = ch
            end
        end
    end

    if #orig ~= 21 then
        log("unexpected orig count=" .. tostring(#orig) .. ", skip")
        return false
    end

    local origBtn, origTxt, origImg, origActive
    for _, o in ipairs(FindAllOf("NeoUIButtonBase") or {}) do
        local n = fn(o)
        if n:find("Transient", 1, true) and n:find("VE_FirstItem", 1, true) and n:find("BtnMain", 1, true) then origBtn = o end
    end
    for _, o in ipairs(FindAllOf("NeoUITextBlockBase") or {}) do
        local n = fn(o)
        if n:find("Transient", 1, true) and n:find("VE_FirstItem", 1, true) and n:find("IMG_Title", 1, true) then origTxt = o end
    end
    for _, o in ipairs(FindAllOf("NeoUIImageBase") or {}) do
        local n = fn(o)
        if n:find("Transient", 1, true) and n:find("VE_FirstItem", 1, true) then
            if n:find("NeoUIImageBase_34", 1, true) then origImg = o end
            if n:find("IMG_Active", 1, true) then origActive = o end
        end
    end
    log("origActive=" .. fn(origActive))
    if not (origBtn and origTxt and origImg) then
        log("missing original components btn=" .. tostring(origBtn) .. " txt=" .. tostring(origTxt) .. " img=" .. tostring(origImg))
        return false
    end

    local imgClass = StaticFindObject("/Script/NeoUI.NeoUIImageBase")
    local txtClass = StaticFindObject("/Script/NeoUI.NeoUITextBlockBase")
    local btnClass = StaticFindObject("/Script/NeoUI.NeoUIButtonBase")
    local ovClass = StaticFindObject("/Script/NeoUI.NeoUIOverlayBase")

    local okov, ov = pcall(StaticConstructObject, ovClass, vbox, 0, 0, 0)
    log("overlay ok=" .. tostring(okov) .. " " .. fn(ov))
    if not okov or not ov then return false end
    pcall(function() ov:SetVisibility(0) end)

    local function copy_brush(src)
        if not src then return nil end
        return {
            ImageSize = src.ImageSize,
            Margin = src.Margin,
            TintColor = src.TintColor,
            ResourceObject = src.ResourceObject,
            ResourceName = src.ResourceName,
            UVRegion = src.UVRegion,
            DrawAs = src.DrawAs,
            Tiling = src.Tiling,
            Mirroring = src.Mirroring,
            ImageType = src.ImageType,
        }
    end

    -- 1) 背景图（最底层）
    local oki, img = pcall(StaticConstructObject, imgClass, ov, 0, 0, 0)
    log("img ok=" .. tostring(oki) .. " " .. fn(img))
    if oki and img then
        pcall(function() img:SetBrush(origImg.Brush) end)
        pcall(function() img:SetColorAndOpacity(origImg.ColorAndOpacity) end)
        pcall(function() img:SetVisibility(3) end)
        pcall(function() ov:AddChildToOverlay(img) end)
        pcall(function() local s = img.Slot; s:SetHorizontalAlignment(0); s:SetVerticalAlignment(0) end)
    end

    -- 2) 点击层：正常态不绘制，悬停态使用原版金色高亮画刷
    local okb, btn = pcall(StaticConstructObject, btnClass, ov, 0, 0, 0)
    log("btn ok=" .. tostring(okb) .. " " .. fn(btn))
    if not okb or not btn then return false end
    local baseStyle = origBtn.WidgetStyle
    local normalBrush = baseStyle and baseStyle.Normal
    local hoverSource = nil
    if origActive then
        local okab, ab = pcall(function() return origActive.Brush end)
        if okab then hoverSource = ab end
    end
    log("activeBrush draw=" .. tostring(hoverSource and hoverSource.DrawAs) .. " res=" .. fn(hoverSource and hoverSource.ResourceObject)
        .. " size=" .. tostring(hoverSource and hoverSource.ImageSize and hoverSource.ImageSize.X)
        .. " normalDraw=" .. tostring(normalBrush and normalBrush.DrawAs) .. " normalRes=" .. fn(normalBrush and normalBrush.ResourceObject))
    if not hoverSource or hoverSource.DrawAs == 0 or not hoverSource.ResourceObject then
        local hb = baseStyle and baseStyle.Hovered
        log("fallback style hover draw=" .. tostring(hb and hb.DrawAs) .. " res=" .. fn(hb and hb.ResourceObject))
        if hb and hb.DrawAs ~= 0 and hb.ResourceObject then hoverSource = hb end
    end
    local okS, eS = pcall(function()
        local st = origBtn.WidgetStyle
        st.Normal.DrawAs = 0
        st.Disabled.DrawAs = 0
        if hoverSource then
            local nb = st.Normal
            nb.DrawAs = 0
            -- 直接复用原版按钮样式，仅替换悬停/按下画刷
            local hb = st.Hovered
            hb.ResourceObject = hoverSource.ResourceObject
            hb.ResourceName = hoverSource.ResourceName
            hb.ImageSize = hoverSource.ImageSize
            hb.DrawAs = hoverSource.DrawAs
            hb.Margin = hoverSource.Margin
            hb.TintColor = hoverSource.TintColor
            hb.UVRegion = hoverSource.UVRegion
            local pb = st.Pressed
            pb.ResourceObject = hoverSource.ResourceObject
            pb.ResourceName = hoverSource.ResourceName
            pb.ImageSize = hoverSource.ImageSize
            pb.DrawAs = hoverSource.DrawAs
            pb.Margin = hoverSource.Margin
            pb.TintColor = hoverSource.TintColor
            pb.UVRegion = hoverSource.UVRegion
        end
        btn:SetStyle(st)
    end)
    log("btn SetStyle(hover) ok=" .. tostring(okS) .. " " .. tostring(eS))
    local okR, nd = pcall(function() return btn.WidgetStyle.Normal.DrawAs end)
    local okR2, hr = pcall(function() return btn.WidgetStyle.Hovered.ResourceObject end)
    log("style after normalDraw=" .. tostring(okR and nd) .. " hoverRes=" .. fn(okR2 and hr))
    if not okS or not okR or nd ~= 0 or not okR2 or not hr then
        -- 兜底：保持原版外观不崩
        local okF = pcall(function() btn:SetStyle(origBtn.WidgetStyle) end)
        pcall(function() btn:SetRenderOpacity(0.0) end)
        log("hover fallback used=" .. tostring(okF))
    end
    pcall(function() btn:SetColorAndOpacity({ R = 1.0, G = 1.0, B = 1.0, A = 1.0 }) end)
    pcall(function() ov:AddChildToOverlay(btn) end)
    pcall(function() local s = btn.Slot; s:SetHorizontalAlignment(0); s:SetVerticalAlignment(0) end)

    -- 3) 文字（最上层）
    local okt, txt = pcall(StaticConstructObject, txtClass, ov, 0, 0, 0)
    log("txt ok=" .. tostring(okt) .. " " .. fn(txt))
    if okt and txt then
        local ktl = StaticFindObject("/Script/Engine.Default__KismetTextLibrary")
        local okft, ft = pcall(function() return ktl:Conv_StringToText(LABEL) end)
        if okft and ft then pcall(function() txt:SetText(ft) end) end
        pcall(function() txt:SetFont(origTxt.Font) end)
        pcall(function() txt:SetColorAndOpacity(origTxt.ColorAndOpacity) end)
        pcall(function() txt:SetJustification(0) end)
        pcall(function() txt:SetVisibility(3) end)
        pcall(function() ov:AddChildToOverlay(txt) end)
        pcall(function() local s = txt.Slot; s:SetHorizontalAlignment(0); s:SetVerticalAlignment(2) end)
    end

    -- 重建列表，把新行插在第一个区域标题（中原）之后
    pcall(function() vbox:ClearChildren() end)
    pcall(function() vbox:AddChildToVerticalBox(orig[1]) end)
    local okadd, eadd = pcall(function() vbox:AddChildToVerticalBox(ov) end)
    log("add overlay ok=" .. tostring(okadd) .. " " .. tostring(eadd))
    -- 让新增行保持原版 307x38 宽度，而不是被列表容器拉伸
    pcall(function() local s = ov.Slot; s:SetHorizontalAlignment(1); s:SetVerticalAlignment(0) end)
    for i = 2, #orig do
        pcall(function() vbox:AddChildToVerticalBox(orig[i]) end)
    end
    pcall(function() vbox:InvalidateLayoutAndVolatility() end)

    row.vbox = vbox
    row.overlay = ov
    row.btn = btn
    row.btn_path = fn(btn)
    log("injected row, children=" .. tostring(vbox:GetChildrenCount()))
    return true
end

local function try_inject_once()
    local panel = nil
    for _, p in ipairs(FindAllOf("BPVE_UI_CourierStationItemPanel_C") or {}) do
        if fn(p):find("Transient", 1, true) then panel = p break end
    end
    if not panel then
        log("try_inject: no panel")
        return false
    end
    local vbox = nil
    for _, o in ipairs(FindAllOf("NeoUIVerticalBox") or {}) do
        local n = fn(o)
        if n:find("Transient", 1, true) and n:find("UI_Panel.WidgetTree.CT_Content", 1, true) then vbox = o end
    end
    if not vbox then
        log("try_inject: no vbox")
        return false
    end
    local ok, res = pcall(inject_into, vbox, panel)
    if not ok then
        log("inject error: " .. tostring(res))
        return false
    end
    return res == true
end

local function schedule_inject(delay_ms)
    local wait = delay_ms or 1800
    log("schedule inject delay=" .. tostring(wait))
    ExecuteWithDelay(wait, function()
        ExecuteInGameThread(function()
            local ok, err = pcall(try_inject_once)
            log("delayed inject ok=" .. tostring(ok) .. " res=" .. tostring(err))
        end)
    end)
end

for _, path in ipairs({
    "/Script/JH.JHNeoUISubsystem:OpenCourierStation",
    "/Script/JH.JHNeoUISubsystem:OpenCourierStationByNPC",
}) do
    local ok, err = pcall(function()
        RegisterHook(path, function(self, id)
            log("hook fired " .. path)
            schedule_inject(1800)
        end)
    end)
    log("RegisterHook " .. path .. " ok=" .. tostring(ok) .. " err=" .. tostring(err))
end

-- 仅在鼠标左键按下时检查新增条目是否被悬停
local function on_mouse_left()
    if row.busy or not row.btn then return end
    ExecuteInGameThread(function()
        local b = row.btn
        if not b or row.busy then return end
        -- 先确认驿站面板仍然存在，避免访问已销毁的控件
        local panel_open = false
        for _, p in ipairs(FindAllOf("BPVE_UI_CourierStationItemPanel_C") or {}) do
            if fn(p):find("Transient", 1, true) then panel_open = true break end
        end
        if not panel_open then
            row.btn = nil
            row.overlay = nil
            row.vbox = nil
            row.btn_path = nil
            return
        end
        local okh, h = pcall(function() return b:IsHovered() end)
        if okh and h then
            log("left mouse click on MJSZ row")
            on_clicked()
        end
    end)
end

local bind_ok, bind_err = pcall(function()
    RegisterKeyBind(Key.LEFT_MOUSE_BUTTON, on_mouse_left)
end)
log("RegisterKeyBind LEFT_MOUSE_BUTTON ok=" .. tostring(bind_ok) .. " err=" .. tostring(bind_err))
log("MJSZCourier loaded")

-- 兜底：若脚本加载时面板已经打开，延迟后尝试一次
ExecuteWithDelay(2500, function()
    ExecuteInGameThread(function()
        local ok, err = pcall(try_inject_once)
        if ok and err then log("startup scan injected") end
    end)
end)