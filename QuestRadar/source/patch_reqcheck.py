p = r"D:\Game\SteamLibrary\steamapps\common\Wandering Sword\Wandering_Sword\Binaries\Win64\ue4ss\Mods\QuestRadar\Scripts\main.lua"
s = open(p, encoding='utf-8').read()

# remove temporary probe block
start = s.find('do\n    local path = "D:/Game/SteamLibrary/steamapps/common/Wandering Sword/Wandering_Sword/Binaries/Win64/ue4ss/Mods/QuestRadar/probe.txt"')
if start >= 0:
    end = s.find('\nend\n', start) + len('\nend\n')
    s = s[:start] + s[end:]
    print('probe removed')
else:
    print('probe not found')

# add requirement checker before current_map
marker = '-- Current map display name'
checker = '''-- Generic request-requirement check. Only quest-state based rules are evaluated;
-- money/item rules are treated as satisfied (they rarely block dialogue).
local function reqs_ok(e, qm)
    for _, r in ipairs(e.reqs or {}) do
        if r.t == "PreQuest" then
            local ok, st = pcall(function() return qm:GetQuestStep(r.id) end)
            if not ok or st ~= 4 then return false end
        elseif r.t == "NoQuest" and r.id and r.id ~= 0 then
            local ok, st = pcall(function() return qm:GetQuestStep(r.id) end)
            if ok and st ~= 0 then return false end
        end
    end
    return true
end

'''
if marker in s:
    s = s.replace(marker, checker + marker, 1)
    print('reqs_ok added')
else:
    print('marker missing')

old = '                if oks and st == 0 then'
new = '                if oks and st == 0 and reqs_ok(e, qm) then'
assert old in s
s = s.replace(old, new, 1)
print('filter applied')
open(p, 'w', encoding='utf-8').write(s)
