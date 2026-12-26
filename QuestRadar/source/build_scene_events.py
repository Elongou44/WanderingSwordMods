"""Generate scene_events.lua from game quest rows + cutscene assets (all maps).

Two sources, both data-driven:
1. Hidden main-story rows with blank name + CItem reward + matching LS_CG-<row>.
2. Hidden main-story cutscene rows driven by a map trigger (JumpStep -> row),
   e.g. 不风山 5605 天龙帮逃兵. These may have no CItem reward, so source 1 misses them.
Runtime state uses the game's own GetQuestStep(row) plus trigger PreQuest rows.
"""
import json
import os
import re

HERE = os.path.dirname(os.path.abspath(__file__))
SCENE = os.path.join(HERE, "_scene_tmp")
PAKLIST = os.path.join(HERE, "..", "_chest", "paklist.txt")
PAK = r"D:\Game\SteamLibrary\steamapps\common\Wandering Sword\Wandering_Sword\Content\Paks\Wandering_Sword-WindowsNoEditor.pak"
_ls_pak = None

def load_ls_uasset(rid, ls_map):
    """Return LS_CG-<rid>.uasset bytes; lazily extract from the pak if the
    offline _scene_tmp cache does not contain it yet."""
    asset = os.path.join(SCENE, f"LS_CG-{rid}.uasset")
    if os.path.exists(asset):
        return open(asset, "rb").read()
    paths = ls_map.get(str(rid)) or []
    if not paths or not os.path.exists(PAK):
        return None
    global _ls_pak
    try:
        if _ls_pak is None:
            import repak
            _ls_pak = repak.PakBuilder().reader(PAK)
        pakpath = paths[0]
        data = _ls_pak.get(pakpath)
        os.makedirs(SCENE, exist_ok=True)
        open(asset, "wb").write(data)
        uexp = pakpath[:-7] + ".uexp" if pakpath.endswith(".uasset") else ""
        if uexp:
            try:
                ud = _ls_pak.get(uexp)
                open(os.path.join(SCENE, os.path.basename(uexp)), "wb").write(ud)
            except Exception:
                pass
        return data
    except Exception:
        return None
ITEM_NAMES = {"13507": "冷月的玉佩"}
# Optional foreshadowing scenes that the game leaves open forever: once the
# hinted plot has happened, hide the event instead of showing it as available.
SCENE_CLOSE = {
    # 辗转之夜·后续：提示“去桃花林找冷无情”；「再遇无情(12575)」完成即已找到并使其入队。
    18591: [{"t": "PreQuest", "id": 12575, "num": 4}],
    # 王宸·送马后续（15302）：完成时蓝图 JumpStep 15301#4 并移除 15302 状态，
    # 所以完成标记要用 15301#4，而不是查不到的 15302#4。
    15302: [{"t": "PreQuest", "id": 15301, "num": 4}],
    # 双生荼蘼·后续（18580）：武当提示去蔓阴林；真正后续是「伤魂何处？」12700，
    # 完成后隐藏（18580 自身完成由 hidden_root 状态自动隐藏）。
    18580: [{"t": "PreQuest", "id": 12700, "num": 4}],
    # 元松墓前追悼（18680/18681）：完成后隐藏，避免旧存档仍显示可接/未达。
    18680: [{"t": "PreQuest", "id": 18680, "num": 4}],
    # 故人·下山寻莫问（12437）：触发后自动完成并指引去谭城，完成后隐藏。
    12437: [{"t": "PreQuest", "id": 12437, "num": 4}],
    # 程钰·隐藏剧情（武当 18616）：程万清死后回武当的一次性对话；
    # 主线进入「晋升执法弟子」后程钰已不在武当该位置，触发盒却仍开着。
    18616: [{"t": "PreQuest", "id": 5850, "num": 1}],
    # 无名岛冷无情下棋：攻略注明需“没做过新南疆”；主线「南疆之行」(5860) 开始后不再触发。
    32070: [{"t": "PreQuest", "id": 5860, "num": 1}],
}
# 无名岛家园的彩蛋触发盒大多只校验“已招募/在队”的少数条件，更多队伍条件写在
# 关卡/NPC 激活逻辑里（例如 32034 龙蟒实际要求商葶苧+娜乌+荀杳杳三人同队，
# 32083 莲芯躺椅要求莲芯在队且已完成 32072 商葶苧摇椅）。这些人工核对自攻略
# 与剧情对话的条件在此补齐，避免把触发不了的事件显示成“可接”。
SCENE_EXTRA_REQS = {
    32044: [{"t": "TeamMember", "id": 12010, "num": 1, "label": "荀杳杳在队"}],
    32061: [{"t": "TeamMember", "id": 8500, "num": 1, "label": "江小彤在队"}],
    32065: [{"t": "PreQuest", "id": 28775, "num": 4, "label": "完成【碧海仙踪】暮霞双锦（海上救百晓生事件）"},
            {"t": "TeamMember", "id": 11708, "num": 1, "label": "司马铃在队"},
            {"t": "TeamMember", "id": 19830, "num": 1, "label": "步微月在队"}],
    32095: [{"t": "TeamMember", "id": 12010, "num": 1, "label": "荀杳杳在队"}],
    32097: [{"t": "TeamMember", "id": 12010, "num": 1, "label": "荀杳杳在队"}],
    32083: [{"t": "TeamMember", "id": 19714, "num": 1, "label": "莲芯在队"},
            {"t": "NoQuest", "id": 5860, "num": 4, "label": "尚未完成主线【南疆之行】（新南疆后关闭）"}],
    32084: [{"t": "TeamMember", "id": 19714, "num": 1, "label": "莲芯在队"},
            {"t": "PreQuest", "id": 32072, "num": 4, "label": "完成无名岛「商葶苧·隐藏剧情（二）」摇椅剧情"}],
    32034: [{"t": "PreQuest", "id": 5860, "num": 4, "label": "完成主线「南疆之行」"},
            {"t": "TeamMember", "id": 8506, "num": 1, "label": "娜乌在队"},
            {"t": "TeamMember", "id": 12010, "num": 1, "label": "荀杳杳在队"}],
    32019: [{"t": "TeamMember", "id": 17005, "num": 1, "label": "欧阳雪在队"}],
    32023: [{"t": "TeamMember", "id": 17005, "num": 1, "label": "欧阳雪在队"},
            {"t": "TeamMember", "id": 19706, "num": 1, "label": "段朝晨在队"}],
    32063: [{"t": "TeamMember", "id": 8506, "num": 1, "label": "娜乌在队"}],
    32072: [{"t": "TeamMember", "id": 19830, "num": 1, "label": "步微月在队"}],
    # 道玄·隐藏剧情(18760)的触发盒自带 PreQuest 18760#1，实际由清霄后续
    # 最后一步 18759 的蓝图 JumpStep 打开；不能当成无条件常驻事件。
    18760: [{"t": "PreQuest", "id": 18759, "num": 4,
             "label": "完成武当派「清霄与莫离回忆往事」"}],
    # 武当·清霄与莫离回忆往事（18751）：触发盒只校验早期前置 17512#4，
    # 真实进度是主线【玉龙吟】尾声（峋谷关送别吕仙儿后、前往天山前）。
    18751: [{"t": "PreQuest", "id": 24020, "num": 1,
             "label": "主线【玉龙吟】进行中"},
            {"t": "PreQuest", "id": 24088, "num": 4,
             "label": "完成主线【玉龙吟】「吕仙儿的志向」（在峋谷关送别吕仙儿）"},
            {"t": "NoQuest", "id": 24020, "num": 4,
             "label": "尚未完成主线【玉龙吟】（进入天山后关闭）"}],
    # 名剑山庄旧灯回忆(18962)：进莫邪阁（欧阳雪闺房）旧灯处的隐藏回忆，
    # 需已逛过姑苏灯会（灯会支线 11461），否则提前进房不应显示可接。
    18962: [{"t": "PreQuest", "id": 11461, "num": 4,
             "label": "完成【姑苏灯会】"}],
    # 洛村王宸赠马（15302）：触发盒实际靠主线 5172 完成后的隐藏标记 15301#4 开启，
    # 玩家可读前置直接写「将孩子们送回洛村」(5172#4) 完成；位置在洛村客栈内王宸身旁。
    15302: [{"t": "PreQuest", "id": 5172, "num": 4,
             "label": "完成主线「将孩子们送回洛村」"}],
}
# Trigger boxes whose only game guard is a negative party check (TeamMember NPC=0)
# need the story step that actually removes the NPC, otherwise the scene is listed
# as available before that companion has ever joined (e.g. 武当 17511 商葶苧离队后续).
TRIGGER_EXTRA_GATES = {
    17511: {"pre": 17521,
            "cond": "完成武当派「商葶苧·隐藏剧情」且商葶苧离队后，前往触发点自动触发"},
}
# Touch-only trigger rows whose game box only checks "this step not started"
# (NoQuest self#0), but whose real story gate is a prior quest. 18681 元松墓前追悼:
# trigger fires as soon as the staircase box is touched; guide and story require
# 元风日常「搜集猴儿酒」(14105) completed first.
TOUCH_TRIGGER_EXTRA_REQS = {
    18681: [{"t": "PreQuest", "id": 14105, "num": 4,
             "label": "完成元风日常「搜集猴儿酒」"}],
}
# Display-name overrides only; trigger/conditions are still taken from game data.
SCENE_NAMES = {
    18580: ("双生荼蘼·后续", "场景事件"),
    12437: ("故人·下山寻莫问", "清虚道长"),
    18680: ("元松墓前追悼·隐藏剧情", "武当弟子"),
    12920: ("查牢房·隐藏剧情", "场景事件"),
    18543: ("同情心·归宿后续（柳生还钱）", "场景事件"),
    8085: ("燕未还·凤凰洞后续", "场景事件"),
    17004: ("商葶苧·竹海隐藏剧情（燕未还不在队）", "商葶苧"),
    18903: ("商葶苧医治李大虎", "商葶苧"),
    18904: ("陈老头·后续剧情（询问大虎病情）", "陈老头"),
    18906: ("陈老头·后续剧情（大虎痊愈）", "陈老头"),
    18961: ("葬龙谷·故人回忆", "场景事件"),
    18962: ("名剑山庄·旧灯回忆", "场景事件"),
    18751: ("武当·清霄与莫离回忆往事", "清霄道长"),
    20008: ("元启断剑·隐藏剧情", "叶飞"),
    32029: ("段朝晨·刀穗栗子", "段朝晨"),
    32044: ("荀杳杳·隐藏剧情（洗澡）", "荀杳杳"),
    32095: ("荀杳杳·隐藏剧情（唱戏）", "荀杳杳"),
    32097: ("荀杳杳·隐藏剧情（喂乌鸦）", "荀杳杳"),
    32086: ("孔亮·野猪事件", "孔亮"),
    15302: ("王宸·送马后续", "小二-王宸"),
    17505: ("商葶苧·邀请医治莫离", "商葶苧"),
    31306: ("和璞山庄·慕家弟子切磋", "慕家弟子"),
    32083: ("莲芯·隐藏剧情", "莲芯"),
    32084: ("莲芯·隐藏剧情（二）", "莲芯"),
}
# Explicit map overrides for cases where the NPC stands on several maps and
# quest row data carries no map alias (e.g. 17505 商葶苧在竹海).
SCENE_MAPS = {
    17505: "竹海",
}
# World-map trigger boxes placed at a map entrance: the cutscene actually fires
# when the player enters that map from the world map (e.g. 20301 厂卫动作·后续
# at 峋谷关入口), so group it under the destination map instead of 世界地图.
WORLD_ENTRANCE_MAP = {
    "JHTriggerBox15101-1": "平康城",
    "JHTriggerBox17021": "武当派",
    "JHTriggerBox17501": "武当派",
    "JHTriggerBox18591": "武当派",
    "JHTriggerBox18631": "天水城",
    "JHTriggerBox18703": "城隍庙",
    "JHTriggerBox18716": "阎浮镇",
    "JHTriggerBox20301": "峋谷关",
    "JHTriggerBox21500": "武当派",
    "JHTriggerBox29110": "梧桐村",
    "JHTriggerBox32014": "无名岛",
    "JHTriggerBox8085": "凤凰洞",
}
WORLD_ENTRANCE_CONDS = {
    "JHTriggerBox20301": "完成「厂卫动作」后，进入峋谷关时自动触发（大地图峋谷关入口处）",
    "JHTriggerBox21500": "完成「前往山门」后，进入武当派时自动触发（继续「决战长生殿」主线，大地图武当派入口处）",
    "JHTriggerBox18591": "完成「辗转之夜」后，进入武当派时自动触发（大地图武当派入口处；后续线索指向桃花林）",
    "JHTriggerBox18631": "完成「百善未及一恶」后，进入天水城时自动触发（大地图天水城入口处）",
    "JHTriggerBox29110": "进入梧桐村时自动触发（大地图梧桐村入口处）",
    "JHTriggerBox15101-1": "完成「葬龙谷之变」后，进入平康城时自动触发（大地图平康城入口处）",
    "JHTriggerBox17021": "完成「人面蛛」后，进入武当派时自动触发（大地图武当派入口处）",
    "JHTriggerBox17501": "完成「前往山门」后，进入武当派时自动触发（大地图武当派入口处）",
    "JHTriggerBox18703": "完成「少林剑决」后，进入城隍庙时自动触发（大地图城隍庙入口处）",
    "JHTriggerBox18716": "对应任务阶段内，进入阎浮镇时自动触发（大地图阎浮镇入口处）",
}

# Player-facing condition overrides for trigger steps whose automatic clue comes
# from missing/wrong dialogue (existence/conditions themselves stay auto-generated).
SCENE_CONDS = {
    18543: "在阎浮镇吴家听到争执并选择「还是算了」后，回到吴家屋前触发点自动触发：柳生转交吴婆婆留下的钱袋",
    8085: "完成「碧波门修养」离开碧波门后、进入五仙岭前，前往凤凰洞自动触发过场；之后可去梧桐村邀请燕未还入队",
    18903: "完成主线「战后余波」后，前往辽城触发点自动触发（商葶苧医治李大虎过场）",
    18961: "前往葬龙谷谷口触发点自动触发：宇文逸触景回忆二虎、小姜、秋月等故人",
    18962: "完成姑苏灯会后，进入名剑山庄莫邪阁（欧阳雪闺房），走到柜子上的旧灯前自动触发（就在一楼柜子处，不用上二楼；纯回忆对话，触发范围很小）",
    18751: "主线【玉龙吟】尾声，在峋谷关送别吕仙儿（完成「吕仙儿的志向」）后、前往天山决战前，回武当派·祖师殿上方莫离休养处找清霄道长与莫离，自动触发回忆往事过场（进入天山后关闭）",
    20008: "前往武当派弟子房调查断剑触发点自动触发（元启留下的断剑与剑术笔记；叶飞在队时会讲解笔记）",
    32029: "与段朝晨相关的后日谈：前往无名岛触发点自动触发（刀穗上挂着栗子的对话）",
    32019: "欧阳雪在队且完成「前往山门」后，前往无名岛海边触发欧阳雪单人后日谈",
    32023: "欧阳雪、段朝晨在队且完成「前往山门」后，前往无名岛欧阳雪小屋触发两人弹琴后日谈",
    32034: "商葶苧、娜乌、荀杳杳在队时，前往无名岛擂台右侧池子自动触发（龙蟒剧情，需新南疆结束）",
    32044: "荀杳杳在队时，前往无名岛荀杳杳屋右后方林中密道触发（纯对话）",
    32061: "江小彤在队时，前往无名岛触发点自动触发（江小彤后日谈）",
    32065: "完成【碧海仙踪】暮霞双锦（出海救百晓生的海上事件）后，在无名岛上官虹屋外触发（需上官虹、司马铃、步微月在队；纯剧情；若刚触发过上官虹小剧场需先离开无名岛一次再回；错过暮霞双锦则不再触发）",
    32070: "冷无情在队且尚未开始主线「南疆之行」时，进入无名岛冷无情屋子触发下棋剧情（做过新南疆后不再触发）",
    32083: "莲芯在队且尚未完成主线【南疆之行】前，在无名岛莲芯住处与莲芯对话触发（新南疆结束后关闭，错过不补）",
    32084: "莲芯在队且已完成无名岛「商葶苧·隐藏剧情（二）」（摇椅剧情）后，前往无名岛莲芯住处附近自动触发（莲芯躺椅剧情）",
    32086: "前往无名岛触发点自动触发（孔亮、武大力与野猪相关的后日谈）",
    32095: "荀杳杳在队时，前往无名岛荀杳杳屋前触发（唱戏，获雾雨灵茶×5）",
    32097: "荀杳杳在队时，前往无名岛荀杳杳屋前触发（喂乌鸦，获羊脂净瓶；连续触发同一人物小剧场需离开无名岛一次再回）",
    18760: "完成武当派「清霄与莫离回忆往事」后，前往武当派后山触发道玄隐藏剧情",
    18662: "完成前置剧情后，在世界地图【蝴蝶村往西、碧波门往北】之间的野地经过自动触发（世界地图坐标约 -24630,-20410）",
        32014: "完成「峋谷事终」后，进入无名岛时自动触发（大地图无名岛入口处）",
    15302: "完成主线「将孩子们送回洛村」（庆功宴）后，到洛村客栈内走到店小二王宸身旁自动触发（赠马感谢救回孩子；触发范围小）",
    18580: "完成主线「宴终人散」（天水祝寿结束）后，从武当派西侧出口（往世界地图/蔓阴林方向的山道口）经过时自动触发：看到又一株双生荼蘼，提示再访蔓阴林",
    18680: "完成元风日常「搜集猴儿酒」并回报后，走到武当派道玄往清霄方向的楼梯/后山山路，接近武当弟子自动触发（选择「去」同去元松墓前追悼）",
    12437: "向清虚打听莫问师兄后，走到三清殿道玄右侧台阶往下（自动触发内心独白，随后前往谭城找莫问）",
    17505: "完成支线「药圣之约」后、主线「晋升执法弟子」开始前，在竹海与商葶苧对话触发（可邀请商葶苧医治莫离/欧阳雪；冷无情暗伤相关对话亦在此）",
    31306: "在和璞山庄与慕家弟子对话触发（可指教其几招剑法；完成后不再显示）",
}
# Confirmed hidden events that the automatic passes cannot classify:
# - roots never marked finished by CQuestStep (12211 木剑, 17602 玄阳龙骨铸剑);
# - one-step trigger roots that unlock a separate named side quest (32501 海上丝绸);
# - NPC/dialogue follow-ups whose prior gate is an unnamed hidden-story step (17631 铁蛋, 31250 慕艾).
# Conditions come from the trigger's RequirementActionSettings or the step's PreQuest in quest_full.
MANUAL_SCENES = [
    {
        # 燕未还入队是梧桐村的 NPC 对话菜单交互，游戏里没有对应任务行；
        # 挂在 8085 完成后，用 repeatable 让 8085 已完成时仍可判定可接，
        # 入队后由 close_reqs（TeamMember 12011=1）隐藏。
        "id": "scene_hint_8085_梧桐村_燕未还入队", "row": 8085, "hidden_root": 8080,
        "name": "燕未还·邀请入队", "giver": "燕未还", "map": "梧桐村",
        "cond": "完成凤凰洞「燕未还·凤凰洞后续」后，前往梧桐村与燕未还对话并选择邀请其入队",
        "repeatable": True,
        "reqs": [
            {"t": "PreQuest", "id": 8085, "num": 4, "label": "完成凤凰洞「燕未还·凤凰洞后续」"},
            {"t": "TeamMember", "id": 12011, "num": 0, "label": "燕未还尚未入队"},
        ],
        "close_reqs": [{"t": "TeamMember", "id": 12011, "num": 1}],
        "prov": {"rule": "manual_companion_invite_hint", "anchor_row": 8085,
                 "npc": 12011, "title_source": "manual_override"},
    },
    {
        "id": "scene_step_12212_梧桐村", "row": 12212, "hidden_root": 12211,
        "name": "小彤的木剑·隐藏剧情", "giver": "场景事件", "map": "梧桐村",
        "cond": "完成主线「洛村寻人」后回到梧桐村，进入小彤家附近触发点自动触发，捡到小彤的木剑",
        "reqs": [
            {"t": "PreQuest", "id": 5151, "num": 4, "label": "完成主线「洛村寻人」"},
            {"t": "NoQuest", "id": 12212, "num": 4},
        ],
        "close_reqs": [{"t": "PreQuest", "id": 12212, "num": 4}],
        "prov": {"rule": "manual_hidden_scene", "hidden_root": 12211, "trigger_step": 12212,
                 "trigger_actor": "JHTriggerBox", "trigger_map": "JiangNan/Map25/LV_25_S2",
                 "title_source": "manual_override"},
    },
    {
        "id": "scene_step_32501_仙人渡", "row": 32501, "hidden_root": 32501,
        "name": "海上丝绸·触发剧情", "giver": "场景事件", "map": "仙人渡",
        "cond": "完成「东海明珠」到达仙人渡后，走到渡内触发点自动触发，接取支线「海上丝绸」",
        "reqs": [
            {"t": "PreQuest", "id": 28086, "num": 4, "label": "完成主线「东海明珠」"},
            {"t": "NoQuest", "id": 32501, "num": 4},
        ],
        "close_reqs": [{"t": "PreQuest", "id": 32501, "num": 4}],
        "prov": {"rule": "manual_hidden_scene", "hidden_root": 32501, "trigger_step": 32501,
                 "trigger_actor": "JHTriggerBox32501", "trigger_map": "JiangNan/Map64_Xianrendu/LV_64_XRD_S",
                 "title_source": "manual_override"},
    },
    {
        "id": "scene_step_17603_甘泉村", "row": 17603, "hidden_root": 17602,
        "name": "玄阳龙骨·铸剑事件", "giver": "欧阳海", "map": "甘泉村",
        "cond": "完成「甘泉村庆功」后，携玄阳龙骨到甘泉村找欧阳海触发铸剑剧情（可自选武器类型）",
        "reqs": [
            {"t": "PreQuest", "id": 13284, "num": 4, "label": "完成「甘泉村庆功」"},
            {"t": "NoQuest", "id": 17603, "num": 4},
        ],
        "close_reqs": [{"t": "PreQuest", "id": 17603, "num": 4}],
        "prov": {"rule": "manual_hidden_scene", "hidden_root": 17602, "trigger_step": 17603,
                 "trigger_actor": "JHTriggerBox17603", "trigger_map": "ShuZhong/Map401/LV_401_S1",
                 "title_source": "manual_override"},
    },
    {
        "id": "scene_step_17631_talk", "row": 17631, "hidden_root": 17630,
        "name": "异种金蝎后续·隐藏剧情", "giver": "铁蛋", "map": "清河村", "npc": 10701,
        "cond": "完成异种金蝎清河村除蝎剧情后，回清河村找铁蛋对话触发（铁蛋请求跟随）",
        "reqs": [
            {"t": "PreQuest", "id": 16069, "num": 4, "label": "完成「异种金蝎」清河村除蝎剧情"},
            {"t": "NoQuest", "id": 17630, "num": 4},
            {"t": "NoQuest", "id": 17631, "num": 4},
        ],
        "close_reqs": [{"t": "PreQuest", "id": 17630, "num": 4},
                       {"t": "PreQuest", "id": 17631, "num": 4}],
        "prov": {"rule": "manual_hidden_scene", "hidden_root": 17630, "talk_step": 17631,
                 "title_source": "manual_override"},
    },
    {
        "id": "scene_step_17634_talk", "row": 17634, "hidden_root": 17633,
        "name": "铁蛋·再次邀请入队", "giver": "铁蛋", "map": "清河村", "npc": 10701,
        "cond": "完成铁蛋首次邀请剧情且铁蛋未入队时，回清河村再次与铁蛋对话可邀请其入队",
        "reqs": [
            {"t": "PreQuest", "id": 17631, "num": 4, "label": "完成「铁蛋·后续剧情」"},
            {"t": "TeamMember", "id": 10701, "num": 0, "label": "铁蛋不在队时"},
            {"t": "NoQuest", "id": 17633, "num": 4},
            {"t": "NoQuest", "id": 17634, "num": 4},
            {"t": "NoQuest", "id": 17635, "num": 4},
        ],
        "close_reqs": [{"t": "PreQuest", "id": 17633, "num": 4},
                       {"t": "PreQuest", "id": 17634, "num": 4}],
        "prov": {"rule": "manual_hidden_scene", "hidden_root": 17633, "talk_step": 17634,
                 "title_source": "manual_override"},
    },
    {
        "id": "scene_step_31250_talk", "row": 31250, "hidden_root": 31250,
        "name": "和璞山庄考校后续", "giver": "慕艾", "map": "和璞山庄", "npc": 19955,
        "cond": "通过和璞山庄慕智的考校后，与慕艾对话继续答题考校",
        "reqs": [
            {"t": "PreQuest", "id": 31171, "num": 4, "label": "通过和璞山庄慕智的考校"},
            {"t": "NoQuest", "id": 31250, "num": 4},
        ],
        "close_reqs": [{"t": "PreQuest", "id": 31250, "num": 4}],
        "prov": {"rule": "manual_hidden_scene", "hidden_root": 31250, "talk_step": 31251,
                 "title_source": "manual_override"},
    },
]
MAIN_NAMES = {
    "宇文逸", "旁白", "床", "莫问", "元启", "莫弃", "欧阳雪", "瑶姬", "冷鹰",
    "羊", "秃鹫", "黑熊", "兔子", "麻雀", "蛇蛋",
}


def lua_str(s):
    return '"' + str(s).replace("\\", "\\\\").replace('"', '\\"') + '"'


def lua_reqs(reqs):
    out = []
    for r in reqs:
        extra = ""
        if r.get("label"):
            extra = ",label=" + lua_str(r["label"])
        out.append("{t=%s,id=%d,num=%s%s}" % (
            lua_str(r["t"]), int(r["id"]), ("%d" % int(r["num"])), extra
        ))
    return "{" + ",".join(out) + "}"


def scene_cond_text(auto_clue):
    clue_clean = re.sub(r"[\s，。、,.:：；;“”‘’「」『』（）()…·—\-]+", "", auto_clue or "")
    if auto_clue and clue_clean:
        if auto_clue.startswith(("完成", "击杀", "队伍", "调查")):
            return auto_clue
        return "进入触发区域自动触发（线索：%s）" % auto_clue
    return "对应任务阶段内前往触发点自动触发（可错过的隐藏剧情）"


def main():
    q = json.load(open(os.path.join(HERE, "quest_full.json"), encoding="utf-8"))
    npcs = json.load(open(os.path.join(HERE, "npc_table.json"), encoding="utf-8"))
    mapnames = json.load(open(os.path.join(HERE, "mapnames.json"), encoding="utf-8"))
    triggers = json.load(open(os.path.join(HERE, "map_triggers.json"), encoding="utf-8"))
    bp_logic_path = os.path.join(HERE, "quest_blueprint_logic.json")
    bp_logic = json.load(open(bp_logic_path, encoding="utf-8")) if os.path.exists(bp_logic_path) else {}

    # Rows jumped/completed directly by another quest step, dialogue option, or
    # quest blueprint are internal automatic cutscenes, not standalone map events.
    auto_targets = set()
    for _sv in q.values():
        if not isinstance(_sv, dict):
            continue
        _acts = list(_sv.get("finished_actions") or [])
        for _lst in (_sv.get("opt_actions") or []):
            _acts.extend(_lst or [])
        for _a in _acts:
            if isinstance(_a, dict) and str(_a.get("type", "")).split("::")[-1] in ("JumpStep", "CQuestStep"):
                _id = int(_a.get("id") or 0)
                if _id:
                    auto_targets.add(_id)
    for _bv in bp_logic.values():
        for _j in (_bv.get("jumps") or []):
            _args = _j.get("args") or []
            if _args and isinstance(_args[0], (int, float)):
                auto_targets.add(int(_args[0]))

    # Trigger boxes with no requirement at all are the entry point of a hidden chain
    # (e.g. JHTriggerBox28081 starts 28080 -> 28082 入府一叙 when the player walks in).
    # Record them so the first player-facing step of that chain can be marked available.
    free_entry_steps = set()
    for _tr in triggers:
        _props = _tr.get("props") or {}
        _m = re.search(r"(\d+)$", str(_tr.get("actor") or ""))
        for _field in ("RequirementActionSettings", "出来条件和执行"):
            _val = _props.get(_field)
            if isinstance(_val, dict):
                _val = [_val]
            if not isinstance(_val, list):
                continue
            for _ras in _val:
                if not isinstance(_ras, dict):
                    continue
                _reqs = [r for r in (_ras.get("Requirements") or [])
                         if isinstance(r, dict) and r.get("Type") and r.get("Id")]
                _acts = [a for a in (_ras.get("Actions") or []) if isinstance(a, dict)]
                if _reqs:
                    continue
                if _acts:
                    for _a in _acts:
                        if str(_a.get("Type", "")).endswith("JumpStep") and float(_a.get("Num") or 0) == 1 and int(_a.get("Id") or 0):
                            free_entry_steps.add(int(_a.get("Id")))
                elif _m:
                    free_entry_steps.add(int(_m.group(1)))
    def _owner_root(x):
        cur = int(x or 0)
        seen = set()
        while cur and cur not in seen:
            seen.add(cur)
            v = q.get(str(cur)) or {}
            ow = int(v.get("owner") or 0)
            if not ow:
                return cur
            cur = ow
        return cur

    self_touch_steps = set()
    start_step_steps = set()
    for _tr in triggers:
        _m = re.search(r"(\d+)$", str(_tr.get("actor") or ""))
        for _field in ("RequirementActionSettings", "出来条件和执行"):
            _val = (_tr.get("props") or {}).get(_field)
            if isinstance(_val, dict):
                _val = [_val]
            if not isinstance(_val, list):
                continue
            for _ras in _val:
                if not isinstance(_ras, dict):
                    continue
                _reqs = [r for r in (_ras.get("Requirements") or [])
                         if isinstance(r, dict) and r.get("Type") and r.get("Id")]
                if len(_reqs) != 1:
                    continue
                _rt = str(_reqs[0].get("Type", "")).split("::")[-1]
                _rid = int(_reqs[0].get("Id") or 0)
                _rnum = float(_reqs[0].get("Num") or 0)
                for _a in (_ras.get("Actions") or []):
                    if not isinstance(_a, dict) or not str(_a.get("Type", "")).endswith("JumpStep"):
                        continue
                    _aid = int(_a.get("Id") or 0)
                    _anum = float(_a.get("Num") or 0)
                    # 1) 触碰即完成：NoQuest(自身或所属隐藏根,0) -> JumpStep(自身,4)
                    # 2) PreQuest(自身,0) 是“步程序号>=0”恒真，同样等价于触碰完成
                    if (_anum == 4 and _rt == "NoQuest" and _rnum == 0
                            and (_rid == _aid or _rid == _owner_root(_aid))):
                        self_touch_steps.add(_aid)
                    # 3) 触碰即开启：NoQuest(自身,0) -> JumpStep(自身,1)
                    elif (_anum == 1 and _rt == "NoQuest" and _rnum == 0 and _rid == _aid):
                        start_step_steps.add(_aid)
                    elif (_anum == 4 and _rt == "PreQuest" and _rnum == 0 and _rid == _aid):
                        self_touch_steps.add(_aid)
    loc_path = os.path.join(HERE, "loc_quests.json")
    loc = json.load(open(loc_path, encoding="utf-8")) if os.path.exists(loc_path) else {}
    npc_name_by_id = {}
    npc_ids_by_name = {}
    for v in npcs.values():
        if isinstance(v, dict) and v.get("Id") is not None and v.get("Name"):
            npc_name_by_id[int(v["Id"])] = str(v["Name"])
            npc_ids_by_name.setdefault(str(v["Name"]), []).append(int(v["Id"]))
    res_cn = {}
    res_names = {}
    for v in npcs.values():
        if isinstance(v, dict) and v.get("ResourceName") and v.get("Name"):
            res = v["ResourceName"]
            res_names.setdefault(res, set()).add(v["Name"])
            if res not in ("None", "Hero") and v["Name"] not in ("宇文逸", "旁白", "床"):
                res_cn.setdefault(res, v["Name"])
    pak = [x.strip() for x in open(PAKLIST, encoding="utf-8", errors="ignore")]
    ls_map = {}
    umaps = []
    for p in pak:
        if p.endswith(".uasset") and "/LS_CG-" in p:
            m = re.search(r"LS_CG-([0-9A-Za-z_]+)\.uasset$", p)
            if m:
                ls_map.setdefault(m.group(1), []).append(p)
        if p.endswith(".umap") and "/Maps/" in p:
            umaps.append(p)

    def folder_map(folder):
        if not folder:
            return None
        pref = folder if folder.endswith("/") else folder + "/"
        for u in umaps:
            if u.startswith(pref):
                base = os.path.basename(u)[:-5]
                if base in mapnames:
                    return mapnames[base]
        return None

    # Sublevel map asset (e.g. Map_TianLongBang7) -> display map name via the
    # persistent LV_*.umap that references it (e.g. LV_TLB_P -> 不风山).
    sub_to_disp = {}
    if os.path.isdir(SCENE):
        for fn in os.listdir(SCENE):
            if not (fn.startswith("LV_") and fn.endswith(".umap")):
                continue
            base = fn[:-5]
            if base not in mapnames:
                continue
            raw = open(os.path.join(SCENE, fn), "rb").read()
            for m in re.finditer(rb"Map_[A-Za-z0-9_]+", raw):
                sub_to_disp.setdefault(m.group().decode("latin1"), mapnames[base])

    def trigger_map_name(path):
        path = path or ""
        if path.startswith("World/") or "/World/" in path:
            return "世界地图"
        seg = path.split("/")[-1]
        nm = mapnames.get(seg) or sub_to_disp.get(seg)
        if nm:
            return nm
        # Sublevels like LV_ShaoLinSi_S10 are referenced directly by a persistent
        # LV_*.umap (e.g. LV_ShaoLinSi_P7 = 少林后殿). Resolve that reference before
        # falling back to folder guessing, which otherwise picks an unrelated map.
        if seg.startswith("LV_") and os.path.isdir(SCENE):
            needle = seg.encode("latin1")
            for fn in sorted(os.listdir(SCENE)):
                if not (fn.startswith("LV_") and fn.endswith(".umap")):
                    continue
                base = fn[:-5]
                if base not in mapnames:
                    continue
                if needle in open(os.path.join(SCENE, fn), "rb").read():
                    return mapnames[base]
        # Trigger paths are relative to Content/JH/Maps; resolve the sublevel's
        # folder to its persistent LV_*.umap (works even when no Quest asset exists).
        d = path.rsplit("/", 1)[0] if "/" in path else ""
        if d:
            return folder_map("Wandering_Sword/Content/JH/Maps/" + d + "/")
        return None

    # Map trigger JumpStep actions: row -> first trigger's requirements/map.
    trig_link = {}
    for tr in triggers:
        props = tr.get("props") or {}
        ras_list = []
        for field in ("RequirementActionSettings", "出来条件和执行"):
            val = props.get(field)
            if isinstance(val, dict):
                val = [val]
            if isinstance(val, list):
                ras_list.extend(val)
        for ras in ras_list:
            if not isinstance(ras, dict):
                continue
            reqs = []
            for r in ras.get("Requirements") or []:
                if isinstance(r, dict) and r.get("Type") and r.get("Id"):
                    reqs.append({
                        "t": str(r["Type"]).split("::")[-1],
                        "id": int(r["Id"]),
                        "num": int(r.get("Num") or 0),
                    })
            for a in ras.get("Actions") or []:
                if isinstance(a, dict) and str(a.get("Type", "")).endswith("JumpStep"):
                    rid = str(int(a.get("Id") or 0))
                    _num = int(a.get("Num") or 0)
                    # Trigger boxes also open/complete steps with JumpStep 1 or 0
                    # (e.g. 无名岛 32082/32084 optional cutscenes); prefer a #4
                    # completion trigger when the same step has several boxes.
                    _prev = trig_link.get(rid)
                    if _prev is None or (_prev.get("num") != 4 and _num == 4):
                        trig_link[rid] = {"reqs": reqs, "map": trigger_map_name(tr.get("map")),
                              "map_path": tr.get("map"), "actor": tr.get("actor"), "num": _num}

    def top_root(row):
        cur = row
        seen = set()
        while True:
            oid = str(int(cur.get("owner") or 0))
            if oid == "0" or oid not in q or oid in seen:
                break
            seen.add(oid)
            cur = q[oid]
        return cur.get("name") or ""

    def root_id_of(row):
        cur = int(row or 0)
        seen = set()
        while cur and cur not in seen:
            seen.add(cur)
            own = int((q.get(str(cur)) or {}).get("owner") or 0)
            if not own or str(own) not in q:
                return cur
            cur = own
        return cur

    def is_named_event_root(root_name):
        return bool(re.match(r"^【(支线|门派日常|碧海仙踪|姑苏灯会|紧急任务)】", root_name or ""))

    events = []
    group_seen = set()

    def cast_chars(raw, unique_only=False):
        chars = []
        for res, names in res_names.items():
            if len(res) < 4 or res.encode() not in raw:
                continue
            if unique_only:
                if len(names) != 1:
                    continue
                cn = next(iter(names))
                if cn in MAIN_NAMES or len(cn) < 2:
                    continue
            else:
                cn = res_cn.get(res)
                if not cn:
                    continue
            if cn not in chars:
                chars.append(cn)
        return chars

    for rid, v in sorted(q.items(), key=lambda kv: int(kv[0])):
        if v.get("type") != 1 or v.get("name") or v.get("desc"):
            continue
        actions = v.get("finished_actions") or []
        item_ids = [str(a.get("id")) for a in actions if a.get("type") == "CItem"]
        trigger = trig_link.get(rid)
        if not item_ids and not trigger:
            continue
        if rid not in ls_map:
            continue
        pakpath = ls_map[rid][0]
        folder = pakpath.split("/Quest/", 1)[0] + "/"
        map_name = (trigger or {}).get("map") or folder_map(folder)
        if not map_name:
            continue
        asset = os.path.join(SCENE, f"LS_CG-{rid}.uasset")
        if not os.path.exists(asset):
            continue
        raw = open(asset, "rb").read()
        owner = q.get(str(v.get("owner"))) or {}
        owner_full = (owner.get("name") or "").strip()
        if not owner_full:
            owner_full = (top_root(v) or "").strip()
        owner_name = re.sub(r"^【[^】]+】", "", owner_full).strip()

        if trigger and not item_ids:
            # 主线 Primary 步骤是主线流程中必经的过场，已由主线规则展示；
            # 不能再当成可错过的独立隐藏剧情。
            if str(v.get("class") or "").endswith("Primary"):
                continue
            # Skip trigger boxes that merely advance their own active stage
            # (PreQuest self). A NoQuest self guard is the opposite: it lets an
            # optional cutscene fire once before that step starts (e.g. 无名岛 32082).
            if any(r["id"] == int(rid) and r["t"] == "PreQuest" for r in trigger.get("reqs") or []):
                continue
            # Side/daily tasks are already tracked by their own root rules; their
            # internal hidden steps would just duplicate that entry.
            if is_named_event_root(top_root(v)):
                continue
            chars = cast_chars(raw, unique_only=True)
            team_gates = []
            for r in trigger.get("reqs") or []:
                if r["t"] not in ("TeamMember", "InTeam") or int(r.get("num") or 1) == 0:
                    continue
                nn = npc_name_by_id.get(int(r["id"]))
                if not nn:
                    continue
                if nn not in team_gates:
                    team_gates.append(nn)
                if not chars and nn not in MAIN_NAMES and nn not in chars:
                    chars.append(nn)
            hidden_root_fallback = None
            if chars:
                giver = "·".join(chars[:2])
                name = chars[0] + "·隐藏剧情"
                if team_gates:
                    cond_text = "%s在队，前往%s触发点自动触发" % ("、".join(team_gates[:2]), map_name)
                else:
                    cond_text = "对应任务阶段内前往触发点自动触发（可错过的隐藏剧情）"
            else:
                # Some real follow-up cutscenes have no uniquely-named side NPC in
                # the LS_CG asset (e.g. 姑苏 17061 行凶者·后续剧情: 莲芯/王石头 both
                # map to multiple resource names). Keep them when they are driven by
                # an unnamed hidden root right after a named side quest step; mainline
                # bookkeeping characters still won't produce standalone events.
                if (top_root(v) or "").strip():
                    continue
                side_root = None
                for r in trigger.get("reqs") or []:
                    if r["t"] == "PreQuest" and r["num"] == 4:
                        cand = root_id_of(r["id"])
                        cname = (q.get(str(cand)) or {}).get("name") or ""
                        if cname.startswith("【支线】") or cname.startswith("【紧急任务】"):
                            side_root = cand
                            break
                if not side_root:
                    continue
                # Only a single-step hidden root (one LS_CG cutscene, no other
                # dialogue steps) — multi-step hidden chains are handled by the
                # trigger_driven_hidden_root pass below with their own dialogue names.
                hr_cand = root_id_of(rid)
                hr_kids = [k for k, vv in q.items() if int((vv or {}).get("owner") or 0) == hr_cand]
                if len(hr_kids) != 1:
                    continue
                side_name = re.sub(r"^【[^】]+】", "", q[str(side_root)]["name"]).strip()
                name = side_name + "·后续剧情"
                giver = "场景事件"
                cond_text = f"完成「{side_name}」后，前往{map_name}触发点自动触发"
                hidden_root_fallback = hr_cand
            # A trigger box nested inside a named quest chain can carry only a
            # self guard (NoQuest step#0) when the game itself gates the area or
            # step through the parent quest. Without a root gate the mod lists it
            # as available from the start, e.g. 十万大山 7158 犀牛 belongs to main
            # quest 7140 无角之龙. Require the owning root to be active instead.
            root_owner = root_id_of(rid)
            root_row = q.get(str(root_owner)) or {}
            root_full = (root_row.get("name") or "").strip()
            root_disp = re.sub(r"^【[^】]+】", "", root_full).strip()
            has_positive_gate = False
            for r in trigger.get("reqs") or []:
                if r["t"] in ("PreQuest", "HasQuest", "Friendliness", "Item"):
                    if r["t"] != "PreQuest" or (r.get("num") or 0) > 0:
                        has_positive_gate = True
                if r["t"] in ("TeamMember", "InTeam") and int(r.get("num") or 1) != 0:
                    has_positive_gate = True
            root_gate = root_disp and not has_positive_gate and root_owner != int(rid)
            if root_gate:
                prefix = "主线" if root_full.startswith("【主线】") else ""
                cond_text = f"{prefix}「{root_disp}」进行中时，前往{map_name}触发点自动触发"
            key = (v.get("owner"), map_name, giver)
            if key in group_seen:
                continue
            group_seen.add(key)
            reqs = [dict(r) for r in trigger.get("reqs") or []]
            # PreQuest #1 in triggers means "stage active"; explicitly exclude the
            # completed stage so a missed scene does not reappear as available.
            for r in list(reqs):
                if r["t"] == "PreQuest" and r["num"] == 1:
                    reqs.append({"t": "NoQuest", "id": r["id"], "num": 4})
            if hidden_root_fallback:
                reqs.append({"t": "NoQuest", "id": int(hidden_root_fallback), "num": 4})
            if root_gate:
                reqs.insert(0, {"t": "HasQuest", "id": int(root_owner), "num": 1})
                reqs.append({"t": "NoQuest", "id": int(root_owner), "num": 4})
            extra = TRIGGER_EXTRA_GATES.get(int(rid))
            if extra:
                reqs.insert(0, {"t": "PreQuest", "id": int(extra["pre"]), "num": 4})
                cond_text = extra["cond"]
            if int(rid) in SCENE_CONDS:
                cond_text = SCENE_CONDS[int(rid)]
            if int(rid) in SCENE_NAMES:
                name, giver = SCENE_NAMES[int(rid)]
            for _er in SCENE_EXTRA_REQS.get(int(rid), []):
                if not any(r.get("t") == _er.get("t") and int(r.get("id") or 0) == int(_er.get("id") or 0)
                           and int(r.get("num") or 0) == int(_er.get("num") or 0) for r in reqs):
                    reqs.append(dict(_er))
            reqs.append({"t": "NoQuest", "id": int(rid), "num": 4})
            prov = {"rule": "trigger_optional_cutscene", "trigger_step": int(rid),
                    "trigger_actor": trigger.get("actor"), "trigger_map": trigger.get("map_path")}
            if hidden_root_fallback:
                prov["hidden_root"] = int(hidden_root_fallback)
            events.append({
                "id": f"scene_step_{rid}", "row": int(rid), "name": name,
                "giver": giver, "map": map_name, "source": "scene",
                "cond": cond_text,
                "reqs": reqs,
                "prov": prov,
            })
            continue

        # Some trigger boxes (e.g. JHTriggerBox9410) carry Requirements but no
        # Actions in the extracted table; resolve them by actor-name suffix so a
        # real map event still gets its real gate.
        if not trigger:
            for _tr in triggers:
                if not str(_tr.get("actor") or "").endswith(str(rid)):
                    continue
                _props = _tr.get("props") or {}
                _tq = []
                for _field in ("RequirementActionSettings", "出来条件和执行"):
                    _val = _props.get(_field)
                    if isinstance(_val, dict):
                        _val = [_val]
                    for _ras in _val or []:
                        if not isinstance(_ras, dict):
                            continue
                        for _r in _ras.get("Requirements") or []:
                            if isinstance(_r, dict) and _r.get("Type") and _r.get("Id"):
                                _tq.append({"t": str(_r["Type"]).split("::")[-1],
                                            "id": int(_r["Id"]), "num": int(_r.get("Num") or 0)})
                if _tq:
                    trigger = {"reqs": _tq, "map": trigger_map_name(_tr.get("map")),
                               "map_path": _tr.get("map"), "actor": _tr.get("actor")}
                    break

        # Internal cutscene steps (jumped to by another quest step / dialogue
        # option / blueprint) and daily-quest internals are never standalone
        # optional map events. Emitting them creates permanent 未达 entries
        # that have no player-satisfiable condition.
        if int(rid) in auto_targets:
            continue
        if owner_full.startswith("【门派日常】"):
            continue

        chars = cast_chars(raw)
        item = item_ids[0]
        if item in ITEM_NAMES:
            name = ITEM_NAMES[item]
        elif owner_name:
            name = owner_name + "·隐藏场景"
        else:
            name = "隐藏场景事件"
        giver = "·".join(chars[:2]) if chars else "场景事件"
        # No trigger requirement rows are available for item-only cutscenes. Name the
        # owning quest/chapter so the blocked entry still says which story stage
        # unlocks this scene instead of a generic "advance the main story" line.
        owner_full = (owner.get("name") or "").strip()
        if not owner_full:
            owner_full = (top_root(v) or "").strip()
        if not owner_name and owner_full:
            owner_name = re.sub(r"^【[^】]+】", "", owner_full).strip()
        if owner_name and owner_full.startswith("【主线】"):
            fallback_cond = f"推进主线「{owner_name}」至对应阶段后，到{map_name}触发点自动触发"
        elif owner_name and owner_full.startswith("【支线】"):
            fallback_cond = f"推进支线「{owner_name}」至对应阶段后，到{map_name}触发点自动触发"
        elif owner_name and owner_full.startswith("【门派日常】"):
            fallback_cond = f"推进门派日常「{owner_name}」至对应阶段后，到{map_name}触发点自动触发"
        elif owner_name:
            fallback_cond = f"推进「{owner_name}」至对应阶段后，到{map_name}触发点自动触发"
        else:
            fallback_cond = f"推进对应主线剧情至对应阶段后，到{map_name}触发点自动触发"
        # No trigger requirement rows are available for item-only cutscenes.
        # Item cutscene rows can still have a map trigger (e.g. 12214 梧桐村,
        # 5438 冷月的玉佩); keep its real requirements instead of showing them
        # as permanently 未达.
        item_reqs = [dict(r) for r in (trigger or {}).get("reqs") or []]
        item_reqs = [r for r in item_reqs
                     if not (r["t"] == "NoQuest" and r["id"] == int(rid) and r["num"] == 0)]
        # If the only condition is a self-guard on the map trigger, gate the scene by
        # its owning chapter window (e.g. 9410 围攻不风山) so it cannot show from the
        # start of the game or after the chapter is over.
        _has_external = any(not (r["t"] == "NoQuest" and r["id"] == int(rid)) for r in item_reqs)
        if not _has_external:
            _top = str(rid)
            _seen = set()
            while _top not in _seen and str(int((q.get(_top) or {}).get("owner") or 0)) != "0":
                _seen.add(_top)
                _top = str(int(q[_top]["owner"]))
            _toprow = q.get(_top) or {}
            if _top != str(rid) and (_toprow.get("name") or "").strip():
                _tn = re.sub(r"^【[^】]+】", "", _toprow.get("name") or "").strip()
                item_reqs.append({"t": "PreQuest", "id": int(_top), "num": 1})
                item_reqs.append({"t": "NoQuest", "id": int(_top), "num": 4})
                if _toprow.get("name", "").startswith("【主线】"):
                    fallback_cond = f"进行主线「{_tn}」期间，到{map_name}触发点自动触发"
                elif _toprow.get("name", "").startswith("【支线】"):
                    fallback_cond = f"进行支线「{_tn}」期间，到{map_name}触发点自动触发"
        if not item_reqs:
            # No trigger, no reachable gate -> internal cutscene, not a map event.
            continue
        # Convert PreQuest#1 active windows to explicit close conditions.
        for r in list(item_reqs):
            if r["t"] == "PreQuest" and r["num"] == 1 and not any(
                    x["t"] == "NoQuest" and x["id"] == r["id"] and x["num"] == 4 for x in item_reqs):
                item_reqs.append({"t": "NoQuest", "id": r["id"], "num": 4})
        if not any(x["t"] == "NoQuest" and x["id"] == int(rid) and x["num"] == 4 for x in item_reqs):
            item_reqs.append({"t": "NoQuest", "id": int(rid), "num": 4})
        events.append({
            "id": f"scene_step_{rid}", "row": int(rid), "name": name,
            "giver": giver, "map": map_name, "source": "scene",
            "cond": fallback_cond,
            "reqs": item_reqs,
            "prov": {"rule": "item_cutscene", "trigger_step": int(rid),
                     "trigger_actor": (trigger or {}).get("actor"),
                     "trigger_map": (trigger or {}).get("map_path")},
        })

    # Source 3: trigger-box driven hidden dialogue scenes whose blueprint has no LS_CG asset.
    # Example: 武当 18680 元松墓前追悼 (trigger JHTriggerBox18681 -> JumpStep 18682#4).
    # Structure verified from game data: hidden root -> linear chain -> complete root,
    # entry is an external PreQuest#4 gate, target child has a Quest_<row> blueprint.
    manifest_path = os.path.join(HERE, "quest_assets_manifest.json")
    manifest = {}
    if os.path.exists(manifest_path):
        manifest = json.load(open(manifest_path, encoding="utf-8"))

    def blueprint_finishes_chain(chain_rows):
        """True when any chain step's cooked Quest blueprint explicitly finishes."""
        for c in chain_rows:
            vv = bp_logic.get(str(c)) or {}
            for call in vv.get("calls") or []:
                if call.get("fn") == "FinishQuest":
                    return True
        return False
    kids = {}
    for k, v in q.items():
        ow = str(int(v.get("owner") or 0))
        if ow != "0":
            kids.setdefault(ow, []).append(str(int(k)))
    for v in kids.values():
        v.sort()

    def root_of(k):
        cur = str(int(k))
        seen = set()
        while cur in q and cur not in seen:
            seen.add(cur)
            ow = str(int(q[cur].get("owner") or 0))
            if ow == "0":
                return cur
            cur = ow
        return cur

    def chain_of(root):
        out, stack = {root}, [root]
        while stack:
            x = stack.pop()
            for c in kids.get(x, []):
                if c not in out:
                    out.add(c)
                    stack.append(c)
        return out

    SPEAKER_IGNORE = {"宇文逸", "旁白", ""}

    def clean_quest_name(name):
        return re.sub(r"^【[^】]*】", "", str(name or "").strip())

    def meaningful_text(t):
        return bool(re.sub(r"[^\w\u4e00-\u9fff]", "", str(t or "")))

    def quest_label(qid):
        # Internal step rows often have no name; resolve to the nearest named
        # ancestor so conditions say 「品剑大会」/「龙蛇不辨」 instead of staying vague.
        cur = str(int(qid or 0))
        seen = set()
        while cur in q and cur not in seen:
            seen.add(cur)
            v = q[cur]
            nm = clean_quest_name(v.get("name") or loc.get(f"{cur}_Name") or "")
            if nm:
                return nm
            ow = int(v.get("owner") or 0)
            if not ow:
                break
            cur = str(ow)
        return ""

    def req_gate_prefix(reqs, self_id=0):
        parts, seen, skipped = [], set(), set()
        for r in reqs or []:
            t, rid = str(r.get("t") or ""), int(r.get("id") or 0)
            num = float(r.get("num") or 0)
            if rid == int(self_id or 0):
                continue
            if t in ("TeamMember", "InTeam"):
                nn = npc_name_by_id.get(rid)
                if nn and rid not in skipped:
                    in_team = (1 if r.get("num") is None else num) != 0
                    parts.append("%s%s" % (nn, "在队" if in_team else "不在队"))
                    skipped.add(rid)
                continue
            if t == "Friendliness":
                nn = npc_name_by_id.get(rid)
                if nn and rid not in skipped:
                    parts.append("%s好感≥%g" % (nn, num))
                    skipped.add(rid)
                continue
            if t == "Item":
                if rid not in skipped:
                    parts.append(r.get("label") or "持有指定信物")
                    skipped.add(rid)
                continue
            nm = quest_label(rid)
            if t == "PreQuest" and num >= 4 and rid not in skipped:
                lbl = r.get("label") or ""
                if nm:
                    parts.append("完成「%s」后" % nm); skipped.add(rid)
                elif lbl:
                    parts.append(lbl if lbl.endswith("后") else lbl + "后"); skipped.add(rid)
            elif t == "PreQuest" and num >= 1 and rid not in skipped:
                if nm:
                    parts.append("进行「%s」期间" % nm); skipped.add(rid)
            elif t == "NoQuest" and num == 0 and rid not in skipped:
                if nm:
                    parts.append("在「%s」开始前" % nm); skipped.add(rid)
            elif t == "HasQuest" and rid not in skipped:
                if nm:
                    parts.append("已接「%s」" % nm); skipped.add(rid)
        out = []
        for p in parts:
            if p not in seen:
                seen.add(p); out.append(p)
        return "，".join(out[:2])

    def reqs_cond_text(reqs, map_name, self_id=0):
        """Derive a readable scene condition from its trigger/quest reqs.
        e.g. PreQuest X#1 + NoQuest X#4 -> 进行「X」期间，前往地图触发点自动触发."""
        gate = req_gate_prefix(reqs, self_id)
        if not gate:
            return ""
        return gate + "，前往%s触发点自动触发" % map_name

    def parse_dialog_line(text):
        m = re.match(r"^\s*\d+\s*-\s*(.+?)\s*\$@\$\s*(.*)$", str(text or ""), re.S)
        if not m:
            return None
        sp = m.group(1).strip()
        tx = re.sub(r"<[^>]+>", "", m.group(2)).strip()
        tx = re.sub(r"\s+", "", tx)
        return (sp, tx) if tx else None

    def loc_dialog_lines(qids):
        out = []
        for qid in qids:
            pref = str(qid) + "_"
            keys = [k for k in loc if k.startswith(pref) and "Dlgs" in k]
            def sk(k):
                m = re.search(r"Index(\d+)", k)
                return (k.split("_", 1)[1], int(m.group(1)) if m else 0)
            for k in sorted(keys, key=sk):
                p = parse_dialog_line(loc.get(k))
                if p:
                    out.append(p)
        return out

    def short_clue(text, limit=16):
        t = re.sub(r"<[^>]+>", "", str(text or "")).strip()
        t = re.sub(r"^[（(][^）)]*[）)]\s*", "", t)
        parts = [x.strip("，,；;：: ") for x in re.split(r"[。！？!?…\n]", t)]
        parts = [x for x in parts if x]
        for part in parts:
            if len(part) >= 6:
                return part[:limit]
        if parts:
            return max(parts, key=len)[:limit]
        return t[:limit]

    def outcome_root_of(chain):
        """Named quest root started by a hidden chain's JumpStep action.

        Example: 兵祸之乱后的 17155/17156 场景会在 17157~17159 结束时
        JumpStep 17182#1，也就是开启「石赫遇刺」(17180)。这类场景其实是
        可见任务的触发动画，应该归到该任务本身，而不是另起一个“后续剧情”。
        """
        cids = {int(c) for c in chain}
        for cid in sorted(cids):
            cv = q.get(str(cid)) or {}
            for a in cv.get("finished_actions") or []:
                if str(a.get("type") or "") != "JumpStep":
                    continue
                tid = int(a.get("id") or 0)
                if not tid:
                    continue
                tr = int(root_of(str(tid)))
                if tr and tr not in cids:
                    nm = clean_quest_name((q.get(str(tr)) or {}).get("name"))
                    if nm:
                        return tr
        return 0

    def auto_scene_title(root_id, step_id, map_name, ext_reqs, chain):
        # 1) The triggered step's own name is authoritative. A named row elsewhere
        # in the same hidden chain must NOT title this trigger when that row is
        # itself a separate trigger target (e.g. 11940 in 姑苏 vs 11943 in 莲心湖):
        # otherwise a cleanup/continuation trigger inherits another map's title.
        for cid in sorted(chain, key=lambda x: int(x)):
            if int(cid) == int(root_id):
                continue
            nm = clean_quest_name((q.get(str(cid)) or {}).get("name"))
            if not nm:
                continue
            if int(cid) == int(step_id):
                return nm + "·隐藏剧情", None, "step_name:%d" % int(cid)
            if int(cid) in trig_by_step:
                continue
            return nm + "·隐藏剧情", None, "chain_name:%d" % int(cid)
        step_lines = loc_dialog_lines([step_id]) if step_id else []
        all_lines = loc_dialog_lines(sorted(chain, key=lambda x: int(x)))
        step_sp = [(sp, tx) for sp, tx in step_lines if sp not in SPEAKER_IGNORE]
        all_sp = [(sp, tx) for sp, tx in all_lines if sp not in SPEAKER_IGNORE]
        chosen = step_sp or all_sp
        if chosen:
            sp = chosen[0][0]
            clue = next((tx for sp2, tx in chosen if sp2 == sp and tx), "")
            title = sp + "·隐藏剧情"
            src = ("step_dialogue:" if step_sp else "chain_dialogue:") + sp
            if clue:
                return title, short_clue(clue), src
            return title, None, src
        # 1.5) A hidden cutscene chain that jumps into a named quest root is that
        # task's opening scene; title it after the task that actually starts.
        out_root = outcome_root_of(chain)
        if out_root:
            out_nm = clean_quest_name((q.get(str(out_root)) or {}).get("name"))
            gate_nm = None
            gate_is_same_root = False
            for r in ext_reqs or []:
                if r.get("t") == "PreQuest" and float(r.get("num") or 0) == 4:
                    gid = int(r["id"])
                    gate_nm = clean_quest_name((q.get(str(gid)) or {}).get("name"))
                    if not gate_nm:
                        gate_nm = clean_quest_name((q.get(str(root_of(str(gid)))) or {}).get("name"))
                    # 如果入口 PreQuest 本身就属于这个 outcome_root（如 21500：
                    # 决战长生殿 8875「前往山门」→ 世界地图过场 → 8881），
                    # 那它只是该主线的中途/后续过场，不是“开场”。
                    gate_is_same_root = int(root_of(str(gid))) == int(out_root)
                    break
            if gate_nm and gate_is_same_root:
                cond = "完成「%s」后前往%s触发（继续「%s」主线）" % (gate_nm, map_name, out_nm)
                return out_nm + "·后续剧情", cond, "outcome_root:%d" % out_root
            if gate_nm:
                cond = "完成「%s」后前往%s触发（开启「%s」）" % (gate_nm, map_name, out_nm)
            else:
                cond = "前往%s触发（开启「%s」）" % (map_name, out_nm)
            return out_nm + "·开场剧情", cond, "outcome_root:%d" % out_root
        # 2) external named PreQuest: show it as a follow-up scene.
        # Use the exact required row's name (not its root chapter) and, when the
        # game highlights a place (<Y>..</>), surface it as the clue.
        for r in ext_reqs or []:
            if r.get("t") == "PreQuest" and float(r.get("num") or 0) == 4:
                rid = int(r["id"])
                row_nm = clean_quest_name((q.get(str(rid)) or {}).get("name"))
                tr = root_of(rid)
                nm = row_nm or clean_quest_name((q.get(str(tr)) or {}).get("name"))
                if nm:
                    places = []
                    for ck in sorted({int(c) for c in chain} | {rid}):
                        for lk, lv in loc.items():
                            if lk.startswith(str(ck) + "_") and "Dlgs" in lk:
                                places.extend(re.findall(r"<Y>(.*?)</>", str(lv or "")))
                    pool = [tx for _sp, tx in (step_lines or all_lines) if meaningful_text(tx)]
                    clue = None
                    if places:
                        clue = "、".join(dict.fromkeys(p.strip() for p in places if p.strip()))
                    elif pool:
                        clue = short_clue(pool[-1])
                    cond = "完成「%s」后触发" % nm
                    if clue:
                        cond += "（线索：%s）" % clue
                    return nm + "·后续剧情", cond, "external_prequest:%d" % rid
        # 3) step/chain dialogue without a non-player speaker: use the line as clue
        line_pool = step_lines or all_lines
        clues = [tx for _sp, tx in line_pool if tx]
        if clues:
            best = max(clues[:8], key=lambda x: min(len(x), 18))
            clue = short_clue(best)
            if clue:
                return "线索·" + clue, clue, "dialogue_clue"
        # 4) action-based descriptor when game text has no dialogue
        actions = []
        for cid in chain:
            cv = q.get(str(cid)) or {}
            actions.extend(cv.get("finished_actions") or [])
            actions.extend(cv.get("fin_req") or [])
        if any(str(a.get("type")) == "KillMonster" for a in actions):
            return "清剿场景怪物", "击杀场景内怪物后触发", "action:KillMonster"
        if any(str(a.get("type")) == "CItem" for a in actions):
            return "场景探索采集", "调查或采集场景物品后触发", "action:CItem"
        for a in actions:
            if str(a.get("type")) == "RTeam":
                nm = npc_name_by_id.get(int(a.get("id") or 0))
                if nm:
                    return nm + "·同伴离队事件", "队伍中的%s离队后触发" % nm, "action:RTeam:%d" % int(a.get("id") or 0)
        # 5) linked sibling NPC (e.g. an event completing a hidden root tied to one NPC)
        for a in actions:
            if str(a.get("type")) in ("CQuestStep", "FinishQuest") and int(a.get("id") or 0) > 0:
                target = str(int(a.get("id")))
                for cid in kids.get(target, []):
                    for r in (q.get(cid) or {}).get("req_npc") or []:
                        nm = npc_name_by_id.get(int(r))
                        if nm:
                            return nm + "相关事件", "完成%s相关对话后触发" % nm, "linked_npc:%d" % int(r)
        return map_name + "·特殊场景事件", None, "map_fallback"

    scene_rows = {ev["row"] for ev in events}
    for rid_s, link in sorted(trig_link.items(), key=lambda kv: int(kv[0])):
        rid = int(rid_s)
        if rid in scene_rows:
            continue
        v = q.get(rid_s)
        if not v or v.get("type") != 1 or v.get("name") or v.get("desc"):
            continue
        reqs = link.get("reqs") or []
        # Gate directly on a visible named quest step (PreQuest#4), not an internal
        # hidden row; avoids surfacing mainline bookkeeping triggers as events.
        named_gates = [
            r for r in reqs
            if r["t"] == "PreQuest" and r["num"] == 4
            and (q.get(str(int(r["id"]))) or {}).get("name")
        ]
        if not named_gates:
            continue
        assets = (manifest.get(str(rid)) or {}).get("assets") or []
        asset_path = next(
            (a for a in assets if a.endswith("/Quest/Quest_%d.uasset" % rid)), "")
        if not asset_path:
            continue
        # Trigger map paths often point to a sublevel (LV_xxx_S); resolve from
        # the quest asset's map folder when the sublevel isn't a persistent key.
        if not (link.get("map") or "").strip():
            folder = asset_path.split("/Quest/", 1)[0] + "/"
            link["map"] = folder_map(folder)
        if not (link.get("map") or "").strip():
            continue
        rid_root = root_of(rid)
        root_row = q.get(rid_root) or {}
        if rid_root == rid or root_row.get("name") or root_row.get("desc"):
            continue
        if int(rid_root) not in SCENE_NAMES:
            continue
        chain = chain_of(rid_root)
        if len(chain) > 6 or len(chain) < 2:
            continue
        # Linear hidden chain only (no branching choice)
        total_kids = sum(len(kids.get(x, [])) for x in chain)
        if total_kids != len(chain) - 1:
            continue
        if any(r["id"] in {int(x) for x in chain} for r in reqs):
            continue
        # must complete the hidden root itself
        completes = False
        has_item = False
        for x in chain:
            xv = q.get(x) or {}
            for fa in xv.get("finished_actions") or []:
                if fa.get("type") == "CItem":
                    has_item = True
                if (fa.get("type") in ("CQuestStep", "FinishQuest")
                        and int(fa.get("id") or 0) == int(rid_root)
                        and float(fa.get("num") or 0) == 4):
                    completes = True
        if not completes or has_item:
            continue
        map_name = link["map"]
        disp_name, giver = SCENE_NAMES.get(
            int(rid_root), ("隐藏剧情·" + map_name, "场景事件"))
        ev = {
            "id": f"scene_step_{rid}", "row": rid, "name": disp_name,
            "giver": giver, "map": map_name, "source": "scene",
            "cond": (SCENE_CONDS.get(int(rid))
                     or SCENE_CONDS.get(int(rid_root))
                     or "对应任务阶段内前往触发点自动触发（可错过的隐藏剧情）"),
            "close_reqs": (SCENE_CLOSE.get(int(rid))
                           or SCENE_CLOSE.get(int(rid_root)) or None),
            "reqs": [dict(r) for r in reqs],
            "prov": {"rule": "trigger_dialogue_asset", "hidden_root": int(rid_root),
                     "trigger_step": int(rid), "trigger_actor": link.get("actor"),
                     "trigger_map": link.get("map_path")},
        }
        for r in list(ev["reqs"]):
            if r["t"] == "PreQuest" and r["num"] == 1:
                ev["reqs"].append({"t": "NoQuest", "id": r["id"], "num": 4})
        ev["reqs"].append({"t": "NoQuest", "id": int(rid_root), "num": 4})
        events.append(ev)

    # Source 3a: unnamed talk/cutscene chains driven by trigger boxes named after
    # each step (JHTriggerBox<row>) that carry Requirements but no JumpStep
    # Actions. Example: 辽城 18900 — 18901 小豆子 / 18902 包氏 / 18904 陈伯后续
    # all open after 主线「战后余波」; 18903 is the 商葶苧医治李大虎 LS_CG
    # (trigger has no Requirements of its own, but shares the siblings' story
    # gate); 18905/18906 open once 18903 is done. The earlier passes require a
    # JumpStep link or a per-row LS_CG asset, so these dialogue-only steps and
    # the gated LS_CG step were all missed.
    _jump_rows = set()
    _talk_triggers = {}
    for _tr in triggers:
        _am = re.match(r"JHTriggerBox(\d+)(?:-\d+)?$", str(_tr.get("actor") or ""))
        if not _am:
            continue
        _rid = int(_am.group(1))
        _reqs = []
        _has_jump = False
        for _field in ("RequirementActionSettings", "出来条件和执行"):
            _val = (_tr.get("props") or {}).get(_field)
            if isinstance(_val, dict):
                _val = [_val]
            if not isinstance(_val, list):
                continue
            for _ras in _val:
                if not isinstance(_ras, dict):
                    continue
                for _r in _ras.get("Requirements") or []:
                    if isinstance(_r, dict) and _r.get("Type") and _r.get("Id"):
                        _reqs.append({"t": str(_r["Type"]).split("::")[-1],
                                      "id": int(_r["Id"]),
                                      "num": int(_r.get("Num") or 0)})
                for _a in _ras.get("Actions") or []:
                    if (isinstance(_a, dict)
                            and str(_a.get("Type", "")).split("::")[-1] == "JumpStep"):
                        _has_jump = True
        if _has_jump:
            _jump_rows.add(_rid)
            continue
        _disp = trigger_map_name(_tr.get("map"))
        if not _disp or _disp == "世界地图":
            continue
        _talk_triggers.setdefault(_rid, []).append({
            "actor": _tr.get("actor"), "map_path": _tr.get("map"),
            "map": _disp, "reqs": _reqs,
        })
    _done_rows = {int(ev["row"]) for ev in events if ev.get("row") is not None}
    _talk_by_root = {}
    for _rid_s, _tlist in _talk_triggers.items():
        _rid = int(_rid_s)
        _v = q.get(str(_rid)) or {}
        if not _v or str(_v.get("name") or "").strip() or str(_v.get("desc") or "").strip():
            continue
        _root = int(root_of(_rid))
        if _root == _rid:
            continue
        _rv = q.get(str(_root)) or {}
        if int(_rv.get("owner") or 0) != 0:
            continue
        if str(_rv.get("name") or "").strip() or str(_rv.get("desc") or "").strip():
            continue
        if "Secondary" not in str(_rv.get("class") or ""):
            continue
        _dlg = loc_dialog_lines([_rid])
        _has_cg = str(_rid) in ls_map
        if not _dlg and not _has_cg:
            continue
        _ti = max(_tlist, key=lambda x: len(x.get("reqs") or []))
        _talk_by_root.setdefault(_root, []).append({
            "rid": _rid, "dlg": _dlg, "has_cg": _has_cg, "ti": _ti,
        })
    for _root, _items in sorted(_talk_by_root.items()):
        if len(_items) < 3:
            continue
        _children = {int(x["rid"]) for x in _items}
        # Positive external gates shared by at least two dialogue steps identify a
        # story-gated village follow-up chain rather than unrelated map triggers.
        _gate_counts = {}
        for _it in _items:
            for _r in _it["ti"].get("reqs") or []:
                if _r["t"] == "PreQuest" and _r["num"] >= 4 and _r["id"] not in _children:
                    _k = (_r["t"], _r["id"], _r["num"])
                    _gate_counts.setdefault(_k, set()).add(_it["rid"])
        _shared = [k for k, rows in _gate_counts.items() if len(rows) >= 2]
        if not _shared:
            continue
        _follow_refs = {}
        for _it in _items:
            for _r in _it["ti"].get("reqs") or []:
                if (_r["t"] == "PreQuest" and _r["num"] >= 4
                        and _r["id"] in _children and _r["id"] != _it["rid"]):
                    _follow_refs.setdefault(_r["id"], set()).add(_it["rid"])
        _cg_milestones = [it for it in _items
                          if it["has_cg"] and not it["dlg"]
                          and it["rid"] in _follow_refs
                          and not any(r["t"] == "PreQuest" and r["num"] >= 4
                                      and r["id"] not in _children
                                      for r in it["ti"].get("reqs") or [])]
        if not _cg_milestones:
            continue
        _display = {}
        for _it in _items:
            _rid = _it["rid"]
            if _rid in SCENE_NAMES:
                _nm, _gv = SCENE_NAMES[_rid]
            else:
                _sp = next((sp for sp, _tx in _it["dlg"] if sp not in SPEAKER_IGNORE), "")
                if _sp:
                    _nm, _gv = _sp + "·后续剧情", _sp
                else:
                    _nm, _gv = _it["ti"]["map"] + "·特殊场景事件", "场景事件"
            _display[_rid] = (_nm, _gv)
        # Disambiguate repeated speakers inside the same unnamed chain.
        _name_groups = {}
        for _it in _items:
            _name_groups.setdefault(_display[_it["rid"]][0], []).append(_it["rid"])
        for _nm, _rids in _name_groups.items():
            if len(_rids) > 1:
                for _idx, _rid in enumerate(sorted(_rids)):
                    _display[_rid] = (_nm + "（%d）" % (_idx + 1), _display[_rid][1])
        _shared.sort(key=lambda k: (-len(_gate_counts[k]), k[0], k[1], k[2]))
        _default_gate = _shared[0]
        _milestone_ids = {it["rid"] for it in _cg_milestones}
        for _it in _items:
            _rid = _it["rid"]
            _map_name = _it["ti"]["map"]
            _raw_reqs = [dict(r) for r in _it["ti"].get("reqs") or []]
            # Drop self bookkeeping guards; keep external and sibling gates.
            _raw_reqs = [r for r in _raw_reqs
                         if not (r["t"] in ("PreQuest", "NoQuest")
                                 and r["id"] == _rid and r["num"] in (0, 1, 4))]
            if not any(r["t"] == "PreQuest" and r["num"] >= 4 for r in _raw_reqs):
                _raw_reqs.append({"t": _default_gate[0], "id": _default_gate[1],
                                  "num": _default_gate[2]})
            for _r in _raw_reqs:
                if (_r["t"] == "PreQuest" and _r["num"] >= 4
                        and _r["id"] in _milestone_ids):
                    _r["label"] = "完成「%s」后" % _display[_r["id"]][0]
            _nm, _gv = _display[_rid]
            _gate = req_gate_prefix(_raw_reqs, _rid)
            _cond = SCENE_CONDS.get(_rid) or (
                (_gate + "，前往%s触发点自动触发" % _map_name)
                if _gate else "前往%s触发点自动触发" % _map_name)
            _reqs_final = list(_raw_reqs)
            if not any(r["t"] == "NoQuest" and r["id"] == _rid and r["num"] == 4
                       for r in _reqs_final):
                _reqs_final.append({"t": "NoQuest", "id": _rid, "num": 4})
            events.append({
                "id": "scene_step_%d_talk" % _rid, "row": _rid,
                "name": _nm, "giver": _gv, "map": _map_name, "source": "scene",
                "cond": _cond, "reqs": _reqs_final,
                "prov": {"rule": "trigger_talk_chain", "root": _root,
                         "trigger_step": _rid,
                         "trigger_actor": _it["ti"].get("actor"),
                         "trigger_map": _it["ti"].get("map_path"),
                         "chain": sorted(_children),
                         "inherited_gate": _rid in _milestone_ids,
                         "title_source": ("manual_override" if _rid in SCENE_NAMES
                                          else "auto")},
            })
            _done_rows.add(_rid)

    # Source 4: self-guarded trigger cutscenes inside a secondary root.
    # A trigger box (e.g. WuDang 祖师殿) waits for child step 12437#1 and then
    # completes it (JumpStep 12437#4); the sibling row 12436 carries the real
    # external gate PreQuest 5739#4. These were excluded from event rules as
    # "self-chain guards", so surface them as map scene events instead.
    scene_rows = {ev["row"] for ev in events}
    for tr in triggers:
        props = tr.get("props") or {}
        for field in ("RequirementActionSettings", "出来条件和执行"):
            val = props.get(field)
            if isinstance(val, dict):
                val = [val]
            if not isinstance(val, list):
                continue
            for ras in val:
                if not isinstance(ras, dict):
                    continue
                reqs = [{
                    "t": str(r.get("Type", "")).split("::")[-1],
                    "id": int(r.get("Id") or 0),
                    "num": float(r.get("Num") or 0),
                } for r in ras.get("Requirements") or []
                    if isinstance(r, dict) and r.get("Type") and r.get("Id")]
                acts = [a for a in ras.get("Actions") or [] if isinstance(a, dict)]
                for a in acts:
                    if not str(a.get("Type", "")).endswith("JumpStep") or float(a.get("Num") or 0) != 4:
                        continue
                    aid = int(a.get("Id") or 0)
                    if aid in scene_rows:
                        continue
                    if not any(r["t"] == "PreQuest" and r["id"] == aid and r["num"] == 1 for r in reqs):
                        continue
                    row = q.get(str(aid)) or {}
                    rid_root = int(row.get("owner") or 0)
                    root_row = q.get(str(rid_root)) or {}
                    rname = str(root_row.get("name") or "")
                    if not root_row or root_row.get("req_npc"):
                        continue
                    # Only duplicate scene-only secondary roots (e.g. 【支线】故人1):
                    # two children, no talk/dialogue payload of their own.
                    if (not rname.startswith("【支线】") or not rname.endswith("1")
                            or len(kids.get(str(rid_root), [])) != 2
                            or root_row.get("request_dlgs")):
                        continue
                    gate_reqs = []
                    for c in kids.get(str(rid_root), []):
                        if int(c) == aid:
                            continue
                        for r in (q.get(c) or {}).get("req") or []:
                            t = str(r.get("type", "")).split("::")[-1]
                            if t in ("PreQuest", "NoQuest", "Friendliness", "TeamMember", "InTeam"):
                                gate_reqs.append({
                                    "t": t, "id": int(r.get("id") or 0),
                                    "num": float(r.get("num") or 0),
                                })
                    if not gate_reqs:
                        continue
                    assets = (manifest.get(str(aid)) or {}).get("assets") or []
                    asset_path = next(
                        (x for x in assets if x.endswith("/Quest/Quest_%d.uasset" % aid)), "")
                    if not asset_path:
                        continue
                    map_name = trigger_map_name(tr.get("map"))
                    if not map_name:
                        map_name = folder_map(asset_path.split("/Quest/", 1)[0] + "/")
                    if not map_name:
                        continue
                    disp_name, giver = SCENE_NAMES.get(
                        aid, (str(root_row.get("name") or "隐藏剧情").replace("【支线】", "")
                              + "·隐藏剧情", "场景事件"))
                    ev_reqs = gate_reqs + [
                        {"t": "NoQuest", "id": aid, "num": 4},
                        {"t": "NoQuest", "id": rid_root, "num": 4},
                    ]
                    events.append({
                        "id": f"scene_step_{aid}", "row": aid, "name": disp_name,
                        "giver": giver, "map": map_name, "source": "scene",
                        "cond": (SCENE_CONDS.get(aid)
                                 or SCENE_CONDS.get(int(rid_root))
                                 or "对应任务阶段内前往触发点自动触发（可错过的隐藏剧情）"),
                        "close_reqs": (SCENE_CLOSE.get(aid)
                                       or SCENE_CLOSE.get(int(rid_root)) or None),
                        "reqs": ev_reqs,
                        "prov": {"rule": "self_guarded_trigger", "hidden_root": int(rid_root),
                                 "trigger_step": int(aid), "trigger_actor": tr.get("actor"),
                                 "trigger_map": tr.get("map")},
                    })
                    scene_rows.add(aid)

    # Source 5: generic trigger-driven hidden cutscene roots with no visible name.
    # These roots are activated by the game at the right story stage; the game's
    # own GetQuestStep(root) tells us when the event is active, so gate on
    # HasQuest(root) + NoQuest(root#4) and never guess a local condition.
    trig_by_step = {}
    self_reset_steps = set()
    for tr in triggers:
        props = tr.get("props") or {}
        for field in ("RequirementActionSettings", "出来条件和执行"):
            val = props.get(field)
            if isinstance(val, dict):
                val = [val]
            if not isinstance(val, list):
                continue
            for ras in val:
                if not isinstance(ras, dict):
                    continue
                reqs = [{
                    "t": str(r.get("Type", "")).split("::")[-1],
                    "id": int(r.get("Id") or 0),
                    "num": float(r.get("Num") or 0),
                } for r in ras.get("Requirements") or []
                    if isinstance(r, dict) and r.get("Type") and r.get("Id")]
                for a in ras.get("Actions") or []:
                    if not isinstance(a, dict):
                        continue
                    if not str(a.get("Type", "")).endswith("JumpStep"):
                        continue
                    aid = int(a.get("Id") or 0)
                    if float(a.get("Num") or 0) == 0:
                        # Trigger box restarts this step from 0 (e.g. 仙猿山 28301/
                        # 28305/28309 再挑战猿舞), so a completed row is re-armable.
                        self_reset_steps.add(aid)
                    trig_by_step.setdefault(aid, []).append((tr, reqs))

    scene_rows = {ev["row"] for ev in events}
    roots = {}
    for k, v in q.items():
        if int(v.get("owner") or 0) != 0:
            continue
        if v.get("name") or v.get("desc") or v.get("req_npc"):
            continue
        roots[str(int(k))] = v
    for rid_s in sorted(roots, key=lambda x: int(x)):
        rid = int(rid_s)
        chain = {int(x) for x in chain_of(rid_s)}
        if len(chain) < 2 or len(chain) > 60:
            continue
        if any(c in scene_rows for c in chain):
            continue
        # A hidden chain that finishes an external named quest step (JumpStep
        # <quest>#4, e.g. 17221 姑苏船夫触发 -> 17222 完成 5863 前往名剑山庄) is
        # that quest's own stage-advance interaction, not a standalone hidden scene.
        _external_stage = False
        for c in chain:
            for _j in (bp_logic.get(str(c)) or {}).get("jumps") or []:
                _a = _j.get("args") or []
                if len(_a) >= 2 and isinstance(_a[0], (int, float)) and _a[0] and int(_a[1] or 0) == 4:
                    _tid = int(_a[0])
                    if _tid in chain:
                        continue
                    _rv = q.get(str(_owner_root(_tid))) or {}
                    if str(_rv.get("name") or "").strip():
                        _external_stage = True
                        break
            if _external_stage:
                break
        if _external_stage:
            continue
        steps = sorted(c for c in chain if c in trig_by_step)
        if not steps:
            continue
        # Prefer the trigger target's Quest blueprint; otherwise use any asset step
        # in the same chain (trigger may complete a simple step that jumps to it).
        row_id = None
        asset_path = ""
        for s in sorted(steps) + sorted(chain):
            assets = (manifest.get(str(s)) or {}).get("assets") or []
            ap = next((x for x in assets if x.endswith("/Quest/Quest_%d.uasset" % s)), "")
            if ap:
                row_id, asset_path = s, ap
                break
        if not row_id:
            # No Quest asset needed when the map trigger itself names the target
            # step and its folder resolves to the persistent map.
            row_id = steps[0] if steps else sorted(chain)[0]
        # Game table completion OR cooked Quest blueprint FinishQuest call.
        completes = False
        for c in chain:
            for fa in (q.get(str(c)) or {}).get("finished_actions") or []:
                if (fa.get("type") in ("CQuestStep", "FinishQuest")
                        and int(fa.get("id") or 0) == rid
                        and float(fa.get("num") or 0) == 4):
                    completes = True
        if not completes and blueprint_finishes_chain(chain):
            completes = True
        if not completes:
            continue
        # A hidden root may contain several sequential trigger steps (e.g. 12920
        # 甘泉村查牢房: 12921 / 12926 / 12933). Each trigger step is a separate
        # window; gating only the first would make the scene vanish once that step
        # completes while the root is still active.
        for s in steps:
            # Skip pure bookkeeping/cleanup markers: no player-facing text or
            # meaningful effect anywhere in the hidden chain (e.g. 11387 机关木人
            # "……", 18951 天水祝寿 cleanup, 12706/17061/17361/17581/23091/29171/15101/17021/28046).
            # They only silently finish a hidden root when the player crosses a
            # trigger, so showing them as 可接 is a guaranteed false positive.
            chain_ids = {int(c) for c in chain}
            chain_parents = set(chain_ids)
            for c in chain_ids:
                ow = int((q.get(str(c)) or {}).get("owner") or 0)
                if ow:
                    chain_parents.add(ow)
            has_text = False
            for c in chain_parents:
                if meaningful_text(loc.get(str(c) + "_Name")) or meaningful_text(loc.get(str(c) + "_Descript")):
                    has_text = True
                    break
            if not has_text and any(meaningful_text(tx) for _sp, tx in loc_dialog_lines(sorted(chain_parents))):
                has_text = True
            has_effect = False
            for c in chain_parents:
                cv = q.get(str(c)) or {}
                for a in (cv.get("finished_actions") or []) + (cv.get("fin_req") or []):
                    at = str(a.get("type") or "")
                    aid = int(a.get("id") or 0)
                    if at == "CQuestStep":
                        continue
                    if at == "JumpStep" and aid in chain_ids:
                        continue
                    has_effect = True
                    break
                if has_effect:
                    break
            if not has_text and not has_effect:
                continue
            # A hidden scene root can be activated directly by a map trigger with an
            # external PreQuest gate (e.g. 少林后殿 trigger: PreQuest 13080#4 ->
            # JumpStep 13311#4, root 13310 stays 0 until touched). In that case the
            # trigger is the entry point; gating on HasQuest(root) hides the scene
            # forever. Keep HasQuest only for self-guarded triggers whose root is
            # already active from story progression.
            per_map = {}
            _touch_only = s in self_touch_steps
            _start_only = s in start_step_steps
            for tr, reqs in trig_by_step[s]:
                mp = trigger_map_name(tr.get("map"))
                if not mp and asset_path:
                    mp = folder_map(asset_path.split("/Quest/", 1)[0] + "/")
                if not mp:
                    continue
                ext = []
                if not _touch_only and not _start_only:
                    for r in reqs:
                        # Drop only guards that refer to this trigger's own step.
                        # A PreQuest on a *previous sibling step* in the same hidden
                        # chain (e.g. 12681#4 -> 12682) is a real progression gate.
                        if r["id"] == s:
                            continue
                        if r["id"] in {int(c) for c in chain} and r["t"] != "PreQuest":
                            continue
                        if r["t"] in ("PreQuest", "NoQuest", "TeamMember", "InTeam", "Friendliness"):
                            ext.append(dict(r))
                # Any external PreQuest/NoQuest requirement is a real entry gate:
                # NoQuest gates (e.g. before 5202 starts) must be preserved too,
                # otherwise the event stays "available" after its window closes.
                has_pre_gate = any(r["t"] == "PreQuest" and (r.get("num") or 0) > 0 for r in ext)
                has_gate = has_pre_gate or any(r["t"] == "NoQuest" for r in ext)
                cur = per_map.get(mp)
                # Prefer a trigger with a real external PreQuest gate over a bare one.
                if cur is None or (has_pre_gate and not cur[0]):
                    per_map[mp] = (has_pre_gate, ext, s, tr.get("actor"), tr.get("map"))
            # A self-guarded global cleanup trigger (e.g. 11815 placed in 26 maps)
            # without any dialogue is bookkeeping, not a player-facing scene event.
            if (len(per_map) >= 5 and not any(v[0] for v in per_map.values())
                    and not loc_dialog_lines(sorted(chain, key=lambda x: int(x)))):
                continue
            def is_repeat_step(s):
                # A self-restarting trigger (JumpStep self#0) whose prompt asks "再挑战"
                # is a repeatable challenge, not a one-time story step.
                if s not in self_reset_steps:
                    return False
                for i in range(5):
                    txt = str(loc.get(f"{s}_RequestDlgs_Index{i}_Text") or "")
                    if any(k in txt for k in ("再挑战", "再次挑战", "重新挑战")):
                        return True
                return False
            for mp, (_has_pre, ext, hit_step, tr_actor, tr_map) in per_map.items():
                has_gate = _has_pre or any(r["t"] == "NoQuest" for r in ext)
                repeat_ev = is_repeat_step(s)
                out_root = outcome_root_of(chain)
                override_id = s if s in SCENE_NAMES else rid
                if override_id in SCENE_NAMES:
                    disp_name, giver = SCENE_NAMES[override_id]
                    auto_clue, title_source = None, "manual_override"
                else:
                    disp_name, auto_clue, title_source = auto_scene_title(rid, hit_step, mp, ext, chain)
                    giver = "场景事件"
                cond_text = (SCENE_CONDS.get(s) or SCENE_CONDS.get(rid)
                             or scene_cond_text(auto_clue))
                ev_reqs = []
                touch_only = _touch_only
                if has_gate:
                    ev_reqs = [dict(r) for r in ext]
                    if not any(r["t"] == "NoQuest" and r["id"] == rid for r in ev_reqs):
                        ev_reqs.append({"t": "NoQuest", "id": rid, "num": 4})
                    for r in list(ev_reqs):
                        if r["t"] == "PreQuest" and r["num"] == 1:
                            ev_reqs.append({"t": "NoQuest", "id": r["id"], "num": 4})
                        # Same-chain previous-step gate has no visible row name;
                        # give it a readable label instead of a bare "关联前置剧情".
                        if (r["t"] == "PreQuest" and r["id"] in {int(c) for c in chain}
                                and r["id"] != s and not r.get("label")
                                and not quest_label(r["id"])):
                            r["label"] = "完成本段前序剧情"
                    if not repeat_ev:
                        ev_reqs.append({"t": "NoQuest", "id": s, "num": 4})
                elif touch_only:
                    # Pure touch trigger: root stays 0 until the player crosses the
                    # box (e.g. 雾岛 李清浊 32731); do not require HasQuest(root).
                    # If the row has a known story gate (18681 元松追悼 -> 14105),
                    # add it so the event does not show 可接 early.
                    _touch_extra = TOUCH_TRIGGER_EXTRA_REQS.get(s) or []
                    ev_reqs = [dict(r) for r in _touch_extra]
                    if _touch_extra:
                        if not any(r["t"] == "NoQuest" and r["id"] == rid for r in ev_reqs):
                            ev_reqs.append({"t": "NoQuest", "id": rid, "num": 4})
                        ev_reqs.append({"t": "NoQuest", "id": s, "num": 4})
                else:
                    ev_reqs = [{"t": "HasQuest", "id": rid, "num": 1},
                               {"t": "NoQuest", "id": rid, "num": 4},
                               {"t": "NoQuest", "id": s, "num": 4}]
                    if not _start_only:
                        # Self PreQuest#1 = step already active; show as active
                        # scene rather than a permanently locked hidden row.
                        ev_reqs.insert(2, {"t": "PreQuest", "id": s, "num": 1})
                    for r in ext:
                        if r["t"] in ("TeamMember", "InTeam", "Friendliness"):
                            if r not in ev_reqs:
                                ev_reqs.append(dict(r))
                ev_npc = None
                if str(title_source or "").startswith("step_dialogue:"):
                    ids = npc_ids_by_name.get(str(title_source).split(":", 1)[1]) or []
                    if len(ids) == 1:
                        ev_npc = ids[0]
                events.append({
                    "id": f"scene_step_{s}_{mp}", "row": s,
                    "name": disp_name, "giver": giver, "map": mp,
                    "source": "scene",
                    "npc": ev_npc,
                    "cond": cond_text,
                    "entry_open": True if touch_only else None,
                    "repeatable": bool(repeat_ev) or None,
                    "outcome_root": out_root or None,
                    "close_reqs": (SCENE_CLOSE.get(s) or SCENE_CLOSE.get(rid) or None),
                    "reqs": ev_reqs,
                    "prov": {"rule": "trigger_driven_hidden_root", "hidden_root": rid,
                             "trigger_step": s, "trigger_actor": tr_actor,
                             "trigger_map": tr_map, "chain": sorted(chain, key=lambda x: int(x)),
                             "outcome_root": out_root or None,
                             "gates": ext + [dict(r) for r in ((TOUCH_TRIGGER_EXTRA_REQS.get(s) if touch_only else None) or [])],
                             "gate_mode": "touch_entry" if (touch_only and not has_gate and s not in TOUCH_TRIGGER_EXTRA_REQS) else ("external_gate" if (has_gate or (touch_only and s in TOUCH_TRIGGER_EXTRA_REQS)) else "hasquest_root"),
                             "title_source": title_source, "title_clue": auto_clue,
                             "speaker_npc": ev_npc},
                })
        for c in chain:
            scene_rows.add(int(c))

    def area_for_trigger(tr_path):
        if not tr_path or "/" not in tr_path:
            return None
        folder = "Wandering_Sword/Content/" + tr_path.rsplit("/", 1)[0] + "/"
        counts = {}
        for u in umaps:
            if u.startswith(folder):
                base = os.path.basename(u)[:-5]
                if base in mapnames:
                    nm = mapnames[base]
                    counts[nm] = counts.get(nm, 0) + 1
        if counts:
            return max(counts.items(), key=lambda kv: kv[1])[0]
        return None

    # Source 6: unnamed roots whose hidden follow-up is triggered by TALKING to
    # an NPC (req_npc), e.g. 17000 商葶苧 after 白帝剑器 / 16061 铁蛋 after 成功解毒 /
    # 20345 清虚道长 after 神丹解方. They are not map trigger boxes and have no
    # visible root name, so both the root scan and trigger passes miss them.
    # Only emit when the dialogue step's gate references something outside its
    # own hidden root (a real quest/companion gate) and the chain owns an LS_CG
    # asset so the map can be resolved from its folder.
    new_scene_rows = set()
    for root_s, rv in sorted(q.items(), key=lambda kv: int(kv[0])):
        if int(rv.get("owner") or 0) != 0 or str(rv.get("name") or "").strip():
            continue
        root_id = int(root_s)
        ch = {root_id}
        stack = [root_id]
        while stack:
            x = stack.pop()
            for c in kids.get(str(x), []):
                ci = int(c)
                if ci not in ch:
                    ch.add(ci)
                    stack.append(ci)
        if any(c in scene_rows for c in ch):
            continue
        emitted = set()
        for s in sorted(ch):
            sv = q.get(str(s)) or {}
            # Repeatable transport/service dialogue (finished action RQuest, e.g.
            # 11501/11502 船夫坐船) is not a story scene, even though a travel
            # cutscene asset exists.
            _acts = list(sv.get("finished_actions") or [])
            for _lst in (sv.get("opt_actions") or []):
                _acts.extend(_lst or [])
            if any(str(_a.get("type", "")).split("::")[-1] == "RQuest" for _a in _acts):
                continue
            npcs = [int(x) for x in (sv.get("req_npc") or []) if int(x or 0)]
            if not npcs:
                continue
            ext = []
            for r in sv.get("req") or []:
                t = str(r.get("type") or "").split("::")[-1]
                rid = int(r.get("id") or 0)
                if t not in ("PreQuest", "NoQuest", "TeamMember", "InTeam", "Friendliness"):
                    continue
                if rid in ch:  # same-root continuation gate, not the entry window
                    continue
                ext.append({"t": t, "id": rid, "num": float(r.get("num") or 0)})
            if not ext:
                continue
            # A lone TeamMember gate without any story-stage gate would be
            # permanently available from the first visit.  A story-stage window
            # can be a completed PreQuest, a Friendliness threshold, or a
            # NoQuest-before-main gate (e.g. 17004 商葶苧: 燕未还不在队 +
            # 需在「龙蛇不辨」开始前).
            if (not any(r["t"] == "PreQuest" and r["num"] >= 4 for r in ext)
                    and not any(r["t"] == "Friendliness" for r in ext)
                    and not any(r["t"] == "NoQuest" and r["num"] == 0 and quest_label(r["id"])
                                for r in ext)):
                continue
            # Resolve the map from the LS_CG asset: prefer the dialogue step's own
            # LS_CG, else any LS_CG in the same hidden chain (e.g. 16062 -> 16063).
            ls_step, ls_path = None, None
            cand_ids = [s] + sorted(ch - {s})
            for c in cand_ids:
                paths = ls_map.get(str(c)) or []
                if paths:
                    ls_step, ls_path = c, paths[0]
                    break
            if not ls_path:
                continue
            map_name = folder_map(ls_path.split("/Quest/", 1)[0] + "/")
            if not map_name:
                continue
            npc = npcs[0]
            nname = npc_name_by_id.get(npc) or ""
            if not nname:
                continue
            key = (npc, map_name)
            if key in emitted:
                continue
            emitted.add(key)
            has_prev_quest = any(r["t"] == "PreQuest" and r["num"] >= 4 for r in ext)
            suffix = "后续剧情" if has_prev_quest else "隐藏剧情"
            cond_parts = []
            for r in ext:
                if r["t"] == "PreQuest" and r["num"] >= 4:
                    lbl = quest_label(r["id"]) or ""
                    if lbl:
                        cond_parts.append("完成「%s」后" % lbl)
                elif r["t"] in ("TeamMember", "InTeam"):
                    other = npc_name_by_id.get(r["id"]) or str(r["id"])
                    cond_parts.append("%s%s" % (other, "在队" if int(r["num"] or 0) != 0 else "不在队时"))
                elif r["t"] == "Friendliness":
                    other = npc_name_by_id.get(r["id"]) or str(r["id"])
                    cond_parts.append("%s好感≥%g" % (other, r["num"]))
                elif r["t"] == "NoQuest" and r["num"] == 0:
                    lbl = quest_label(r["id"]) or ""
                    if lbl:
                        cond_parts.append("需在「%s」开始前" % lbl)
            cond_prefix = "，".join(cond_parts[:2])
            cond_text = (cond_prefix + "，与%s对话触发" % nname) if cond_prefix else ("与%s对话触发" % nname)
            cond_text = SCENE_CONDS.get(s) or cond_text
            ev_name = nname + "·" + suffix
            ev_giver = nname
            if s in SCENE_NAMES:
                ev_name, ev_giver = SCENE_NAMES[s]
            ev_reqs = [dict(r) for r in ext]
            ev_reqs.append({"t": "NoQuest", "id": root_id, "num": 4})
            ev_reqs.append({"t": "NoQuest", "id": s, "num": 4})
            events.append({
                "id": f"scene_step_{s}_talk", "row": s,
                "name": ev_name, "giver": ev_giver, "map": map_name,
                "source": "scene", "npc": npc,
                "cond": cond_text, "reqs": ev_reqs,
                "prov": {"rule": "npc_dialogue_hidden_scene", "hidden_root": root_id,
                         "talk_step": s, "ls_cg_step": ls_step,
                         "ls_cg_path": ls_path, "gates": ext},
            })
        if emitted:
            for c in ch:
                new_scene_rows.add(c)
    scene_rows |= new_scene_rows

    # Source 6b: named MAIN-STORY quest steps where TALKING to an NPC plays a
    # level-sequence cutscene and finishes the step (blueprint: PlaySequence +
    # FinishQuest), e.g. 8580 商葶苧 in 五仙教 inside 【主线】通幽暗沼, 8844 蓝孔雀 in
    # 五仙教 inside 【主线】决战长生殿, 5325/20459. They are normal quest rows (so the
    # unnamed-root passes skip them) but the player must remember to talk to the NPC
    # during a narrow mainline window; surface them as scene events with their real
    # PreQuest/NoQuest gates and hide them once the step or the root is finished.
    _ml_emitted = set()
    def _ml_folder_map(folder):
        if not folder:
            return None
        pref = str(folder).strip("/") + "/"
        counts, persistent = {}, []
        for _u in umaps:
            if not ("/" + pref in _u or _u.startswith(pref)):
                continue
            _base = os.path.basename(_u)[:-5]
            _nm = mapnames.get(_base)
            if not _nm:
                continue
            counts[_nm] = counts.get(_nm, 0) + 1
            if _base.endswith("_P"):
                persistent.append(_nm)
        if persistent:
            return persistent[0]
        if counts:
            return max(counts.items(), key=lambda kv: kv[1])[0]
        return None

    for _s, _sv in sorted(q.items(), key=lambda kv: int(kv[0])):
        try:
            _sid = int(_s)
        except Exception:
            continue
        if _sid in scene_rows:
            continue
        _npcs = [int(x) for x in (_sv.get("req_npc") or []) if int(x or 0)]
        if not _npcs:
            continue
        _ow = int(_sv.get("owner") or 0)
        if not _ow:
            continue
        _root = _ow
        _seen = set()
        while _root in q and int(q[_root].get("owner") or 0) != 0 and _root not in _seen:
            _seen.add(_root)
            _root = int(q[_root].get("owner") or 0)
        _rv = q.get(str(_root)) or {}
        _rname = str(_rv.get("name") or "").strip()
        if not _rname.startswith("【主线】"):
            continue
        _bpl = bp_logic.get(_s) or {}
        _fns = set()
        for _fl in (_bpl.get("funcs") or {}).values():
            for _f in (_fl or []):
                if isinstance(_f, dict) and _f.get("fn"):
                    _fns.add(_f["fn"])
        if "PlaySequence" not in _fns or "FinishQuest" not in _fns:
            continue
        _mf = (manifest.get(_s) or {}).get("folders") or []
        _map_name = _ml_folder_map(_mf[0]) if _mf else None
        if not _map_name:
            continue
        _ext = []
        for _r in _sv.get("req") or []:
            _t = str(_r.get("type") or "").split("::")[-1]
            _rid = int(_r.get("id") or 0)
            _num = float(_r.get("num") or 0)
            if _t not in ("PreQuest", "NoQuest", "TeamMember", "InTeam", "Friendliness", "Item"):
                continue
            if _rid == _sid:
                continue
            _ext.append({"t": _t, "id": _rid, "num": _num})
        if not _ext:
            continue
        if not any((_r["t"] == "PreQuest" and _r["num"] >= 1)
                   or (_r["t"] == "NoQuest" and _r["num"] == 0)
                   or _r["t"] == "Friendliness" for _r in _ext):
            continue
        _npc = _npcs[0]
        _nname = npc_name_by_id.get(_npc) or ""
        if not _nname:
            continue
        _key = (_npc, _map_name, _root)
        if _key in _ml_emitted:
            continue
        _ml_emitted.add(_key)
        _root_short = clean_quest_name(_rname) or _rname
        _gate = req_gate_prefix(_ext, _sid)
        _cond = ((_gate + "，与%s对话触发（主线「%s」）" % (_nname, _root_short)) if _gate
                 else ("与%s对话触发（主线「%s」）" % (_nname, _root_short)))
        _cond = SCENE_CONDS.get(_s) or _cond
        _ev_name = "%s·%s隐藏剧情（%s）" % (_nname, _map_name, _root_short)
        if _s in SCENE_NAMES:
            _ev_name, _ev_giver = SCENE_NAMES[_s]
        else:
            _ev_giver = _nname
        _reqs = [dict(r) for r in _ext]
        _reqs.append({"t": "NoQuest", "id": _sid, "num": 4})
        _reqs.append({"t": "NoQuest", "id": _root, "num": 4})
        events.append({
            "id": "scene_step_%d_talk" % _sid, "row": _sid,
            "name": _ev_name, "giver": _ev_giver, "map": _map_name,
            "source": "scene", "npc": _npc, "cond": _cond, "reqs": _reqs,
            "close_reqs": [{"t": "PreQuest", "id": _sid, "num": 4},
                           {"t": "PreQuest", "id": _root, "num": 4}],
            "prov": {"rule": "mainline_npc_cutscene", "root": _root,
                     "talk_step": _sid, "map_folder": _mf[0]},
        })
        scene_rows.add(_sid)

    # Source 6c: optional NPC follow-up talks that stay active AFTER the parent
    # quest is already completed.  Signature in quest data: a hidden step (blank
    # name/desc) with fin_npc + finishing dialogue, activated to step 1 by a
    # sibling whose action list ALSO sets the parent root to step 4 in the same
    # action block (e.g. 5574 兰儿 in 峋谷关 at the end of 【主线】重回辽城).
    # The normal named-quest list hides finished roots, so these lingering
    # post-quest talks were invisible in QuestRadar.  Map is inferred from the
    # intersection of the activator step's maps with the NPC's map candidates.
    _md_text = open(os.path.join(HERE, "mapdata.lua"), encoding="utf-8").read()
    def _lua_map_list(block_key):
        _m = re.search(r"\n  " + block_key + r" = \{\n(.*?)\n  \},", _md_text, re.S)
        _out = {}
        if not _m:
            return _out
        for _a, _b in re.findall(r"\[(\d+)\]\s*=\s*\{([^}]*)\}", _m.group(1)):
            _out[int(_a)] = re.findall(r'"([^"]*)"', _b)
        return _out
    _npc_maps = _lua_map_list("npcMaps")
    _npc_placed = _lua_map_list("npcPlaced")
    _quest_maps = _lua_map_list("questMaps")
    try:
        _rowmap = json.load(open(os.path.join(HERE, "rowmap.json"), encoding="utf-8"))
    except Exception:
        _rowmap = {}
    _post_activators = {}
    for _as, _av in q.items():
        if not isinstance(_av, dict):
            continue
        _alists = [list(_av.get("finished_actions") or [])]
        for _lst in (_av.get("opt_actions") or []):
            _alists.append(list(_lst or []))
        for _acts in _alists:
            _set1, _done_roots = set(), set()
            for _a in _acts:
                if not isinstance(_a, dict):
                    continue
                _t = str(_a.get("type", "")).split("::")[-1]
                if _t not in ("CQuestStep", "JumpStep"):
                    continue
                _aid, _anum = int(_a.get("id") or 0), float(_a.get("num") or 0)
                if _anum == 1:
                    _set1.add(_aid)
                elif _anum == 4:
                    _done_roots.add(_aid)
            if not _set1 or not _done_roots:
                continue
            for _sid in _set1:
                _sv = q.get(str(_sid))
                if not isinstance(_sv, dict):
                    continue
                _ow = int(_sv.get("owner") or 0)
                if _ow and _ow in _done_roots:
                    _post_activators.setdefault(_sid, set()).add(int(_as))
    _post_added = set()
    for _sid, _acts in sorted(_post_activators.items()):
        if _sid in scene_rows:
            continue
        _sv = q.get(str(_sid)) or {}
        if str(_sv.get("name") or "").strip() or str(_sv.get("desc") or "").strip():
            continue
        _npcs = [int(x) for x in (_sv.get("fin_npc") or []) if int(x or 0)]
        if not _npcs:
            continue
        _fin = _sv.get("finishing_dlgs") or {}
        _fl = int(_fin.get("count") or 0) if isinstance(_fin, dict) else len(_fin)
        if not _fl:
            continue
        _root = int(root_of(_sid))
        _rv = q.get(str(_root)) or {}
        _rname = str(_rv.get("name") or "").strip()
        if not _rname:
            continue
        # Same-root activators only (ignore unrelated control rows).
        _rel_acts = []
        for _aid in sorted(_acts):
            _av = q.get(str(_aid)) or {}
            _aow = int(_av.get("owner") or 0)
            if _aow == _root or (not _aow and _aid == _root):
                _rel_acts.append(_aid)
        if not _rel_acts:
            continue
        _npc = _npcs[0]
        _nname = npc_name_by_id.get(_npc) or ""
        if not _nname:
            continue
        _cand_lvs = set()
        for _aid in _rel_acts:
            _cand_lvs.update(_rowmap.get(str(_aid)) or [])
            _cand_lvs.update(_quest_maps.get(_aid) or [])
        _inter = set(_npc_maps.get(_npc) or []) & _cand_lvs
        _disp_maps = sorted({mapnames.get(x) or x for x in _inter})
        if not _disp_maps:
            # Some optional epilogue talks happen in the NPC's persistent map
            # while the activator's map list only names the nearby quest levels.
            _placed = sorted({mapnames.get(x) or x for x in (_npc_placed.get(_npc) or [])})
            if len(_placed) == 1:
                _disp_maps = _placed
        if len(_disp_maps) != 1:
            continue
        _map_name = _disp_maps[0]
        _short = clean_quest_name(_rname) or _rname
        _kind = "主线" if _rname.startswith("【主线】") else ("支线" if _rname.startswith("【支线】") else "任务")
        _gate_label = "完成%s「%s」" % (_kind, _short)
        _cond = "%s后，在%s与%s对话%s" % (
            _gate_label, _map_name, _nname,
            "（可选后续，不影响原任务完成）" if _kind == "主线" else "（任务完成后仍可触发的可选后续对话）",
        )
        _cond = SCENE_CONDS.get(_sid) or _cond
        _ev_name = "%s·后续剧情" % _nname
        _ev_giver = _nname
        if _sid in SCENE_NAMES:
            _ev_name, _ev_giver = SCENE_NAMES[_sid]
        events.append({
            "id": "scene_step_%d_talk" % _sid, "row": _sid,
            "name": _ev_name, "giver": _ev_giver, "map": _map_name,
            "source": "scene", "npc": _npc, "cond": _cond,
            "reqs": [{"t": "PreQuest", "id": _root, "num": 4, "label": _gate_label}],
            "close_reqs": [{"t": "PreQuest", "id": _sid, "num": 4}],
            "step_only": True,
            "prov": {"rule": "named_root_postquest_talk", "root": _root,
                     "talk_step": _sid, "activators": _rel_acts,
                     "npc": _npc, "map_candidates": _disp_maps},
        })
        scene_rows.add(_sid)
        _post_added.add(_sid)

    # Source 4c: hidden cutscene steps bound to a level Blueprint actor event
    # (e.g. BP_IntoHouseTrigger6_Event) instead of a JHTriggerBox. The LS_CG asset
    # only proves a cutscene plays in that level — NOT that the step is a player
    # touch trigger. Most such steps are auto-advanced by the previous step's
    # finished_actions (pure inline cutscenes; e.g. 18753/18754/18758, 28083), or
    # jumped to conditionally by a sibling's Quest blueprint (e.g. 31123: cooking
    # after 绮罗筵 + 慕寒梅好感≥70, 25% chance). Only surface the latter, with its
    # real blueprint gate conditions; never invent PreQuest self#1 (the game jumps
    # straight to #4, so self#1 is never active and the entry is stuck 未达 forever).
    def _first_var_order(body):
        out = []
        def rec(x):
            if isinstance(x, dict):
                v = x.get("var")
                if isinstance(v, str) and not v.startswith(("CallFunc_", "K2Node_")) and v not in out:
                    out.append(v)
                for y in x.values():
                    rec(y)
            elif isinstance(x, list):
                for y in x:
                    rec(y)
        for entry in body or []:
            for a in entry.get("args") or []:
                rec(a)
        return out

    def _parse_bp_body(body, bound=None):
        """Extract GetQuestStep==4, GetFriendliness>=N, random<=P from a
        cooked blueprint function body. `bound` binds local-call parameters
        (e.g. May MHM(NPCId, Friendliness, possibility)) to caller literals."""
        bound = bound or {}
        qids, friend, chance = [], None, None
        lastq = lastnpc = None
        lastrand = False
        def lit(x):
            if isinstance(x, (int, float)):
                return int(x)
            if isinstance(x, dict) and x.get("var") in bound:
                return int(bound[x["var"]])
            return None
        for entry in body or []:
            fn = entry.get("fn")
            args = entry.get("args") or []
            if fn == "GetQuestStep" and args:
                lastq = lit(args[0])
            elif fn in ("EqualEqual_ByteByte", "EqualEqual_IntInt") and len(args) >= 2:
                vals = [lit(a) for a in args]
                if lastq is not None and 4 in vals:
                    qids.append(lastq)
                lastq = None
            elif fn == "GetFriendliness" and args:
                lastnpc = lit(args[0])
            elif fn in ("GreaterEqual_IntInt", "GreaterEqual_IntFloat") and args:
                th = lit(args[-1])
                if lastnpc is not None and th is not None:
                    friend = (lastnpc, th)
            elif fn == "RandomIntegerInRange":
                lastrand = True
            elif fn in ("LessEqual_IntInt", "LessEqual_IntFloat") and args:
                p = lit(args[-1])
                if lastrand and p is not None:
                    chance = p
                lastrand = False
        return qids, friend, chance

    def _bp_conditions_for_jump(src_step, target_rid):
        """Conditions guarded around `JumpStep target_rid#4` in src_step's
        Quest blueprint (direct body + local predicate calls)."""
        bb = bp_logic.get(str(src_step)) or {}
        funcs = bb.get("funcs") or {}
        mainfn = "ExecuteUbergraph_Quest_%d" % int(src_step)
        mainbody = funcs.get(mainfn) or []
        qids, friend, chance = [], None, None
        bound_calls = []
        for entry in mainbody:
            fn = str(entry.get("fn") or "")
            args = entry.get("args") or []
            if fn == "JumpStep" and args and int(args[0] or 0) == int(target_rid):
                break
            if fn.startswith("local:"):
                bound_calls.append((fn.split(":", 1)[1], args))
        # Direct checks in main body before the jump
        pre_body = []
        for entry in mainbody:
            if entry.get("fn") == "JumpStep" and (entry.get("args") or [None])[0] == target_rid:
                break
            pre_body.append(entry)
        q1, f1, c1 = _parse_bp_body(pre_body)
        qids.extend(q1)
        if f1: friend = f1
        if c1: chance = c1
        for fname, call_args in bound_calls:
            body = funcs.get(fname) or []
            order = _first_var_order(body)
            bound = {v: call_args[i] for i, v in enumerate(order)
                     if i < len(call_args) and isinstance(call_args[i], (int, float))}
            q2, f2, c2 = _parse_bp_body(body, bound)
            qids.extend(q2)
            if f2: friend = f2
            if c2: chance = c2
        return qids, friend, chance

    existing_rows = {ev["row"] for ev in events}
    for rid_s, v in sorted(q.items(), key=lambda kv: int(kv[0])):
        rid = int(rid_s)
        if rid in existing_rows:
            continue
        if v.get("name") or v.get("desc") or v.get("req_npc"):
            continue
        if str(rid) not in ls_map:
            continue
        pakpath = ls_map[str(rid)][0]
        raw = load_ls_uasset(rid, ls_map)
        if not raw:
            continue
        m_actor = re.search(rb"(BP_[A-Za-z0-9_]*Trigger[A-Za-z0-9_]*)_Event", raw)
        if not m_actor:
            continue
        m_lv = re.search(rb"/Game/(JH/Maps/[^\x00\"]*?/(LV_[A-Za-z0-9_]+))", raw)
        if not m_lv:
            continue
        tr_map = m_lv.group(1).decode("latin1")
        mp = trigger_map_name(tr_map)
        if not mp:
            continue
        root_s = root_of(rid_s)
        root_v = q.get(root_s) or {}
        if int(root_v.get("owner") or 0) != 0:
            continue
        if root_v.get("name") or root_v.get("desc") or root_v.get("req_npc"):
            continue
        chain = {int(x) for x in chain_of(root_s)}
        if len(chain) < 2 or len(chain) > 60:
            continue
        completes = False
        for c in chain:
            for fa in (q.get(str(c)) or {}).get("finished_actions") or []:
                if (fa.get("type") in ("CQuestStep", "FinishQuest", "JumpStep")
                        and int(fa.get("id") or 0) == int(root_s) and float(fa.get("num") or 0) == 4):
                    completes = True
        if not completes and blueprint_finishes_chain(chain):
            completes = True
        if not completes:
            continue
        # Pure automatic continuation cutscene (previous step's completed action
        # jumps directly to this step#4): not an independent player-triggerable
        # event; showing it as 未达/可接 is a guaranteed false entry.
        auto_cont = False
        for c in chain:
            if c == rid:
                continue
            for fa in (q.get(str(c)) or {}).get("finished_actions") or []:
                if (fa.get("type") == "JumpStep" and int(fa.get("id") or 0) == rid
                        and float(fa.get("num") or 0) == 4):
                    auto_cont = True
                    break
            if auto_cont:
                break
        if auto_cont:
            continue
        # Find siblings whose Quest blueprint conditionally jumps to this step.
        bp_sources = []
        for c in sorted(chain):
            if c == rid:
                continue
            for j in (bp_logic.get(str(c)) or {}).get("jumps") or []:
                jargs = j.get("args") or []
                if (jargs and int(jargs[0] or 0) == rid
                        and (len(jargs) < 3 or int(jargs[2] or 0) == 4)):
                    bp_sources.append(c)
        if not bp_sources:
            # LS_CG + actor binding alone is not proof of a player trigger.
            continue
        checked_qids, friend_gate, chance = [], None, None
        for c in bp_sources:
            qs, fg, ch = _bp_conditions_for_jump(c, rid)
            for qq in qs:
                if qq not in checked_qids:
                    checked_qids.append(qq)
            if fg and not friend_gate:
                friend_gate = fg
            if ch and not chance:
                chance = ch
        # Canonicalize a child step that only completes a root via CQuestStep
        # (e.g. 30915 -> 30150#4) so the condition names/reads the real quest.
        canon = []
        for qq in checked_qids:
            target = qq
            root_qq = int(root_of(str(qq)))
            for fa in (q.get(str(qq)) or {}).get("finished_actions") or []:
                fa_id = int(fa.get("id") or 0)
                if (fa.get("type") in ("CQuestStep", "FinishQuest", "JumpStep")
                        and fa_id != qq and float(fa.get("num") or 0) == 4
                        and (fa.get("type") in ("CQuestStep", "FinishQuest")
                             or fa_id == root_qq)):
                    target = fa_id
                    break
            if target not in canon:
                canon.append(target)
        # If the root completion check is present, drop sibling checks inside
        # that same root (e.g. 30153#4 is implied by 30150#4).
        canon_roots = {int(x) for x in canon if int((q.get(str(x)) or {}).get("owner") or 0) == 0}
        canon = [x for x in canon
                 if int(x) in canon_roots or root_of(str(x)) not in {str(r) for r in canon_roots}]
        disp_name, auto_clue, title_source = auto_scene_title(int(root_s), rid, mp, [], chain)
        giver = "场景事件"
        ev_npc = None
        if str(title_source or "").startswith("step_dialogue:"):
            ids = npc_ids_by_name.get(str(title_source).split(":", 1)[1]) or []
            if len(ids) == 1:
                ev_npc = ids[0]
        ev_reqs = [{"t": "HasQuest", "id": int(root_s), "num": 1},
                   {"t": "NoQuest", "id": int(root_s), "num": 4},
                   {"t": "NoQuest", "id": rid, "num": 4}]
        for qq in canon:
            nm = quest_label(qq)
            ev_reqs.append({"t": "PreQuest", "id": int(qq), "num": 4,
                            **({"label": ("完成「%s」后" % nm)} if nm else {})})
        if friend_gate:
            ev_reqs.append({"t": "Friendliness", "id": int(friend_gate[0]), "num": float(friend_gate[1])})
        # Build readable condition text from the derived gates (not a bogus
        # "进入触发区域" claim, because the trigger is a quest blueprint action).
        gate_parts = []
        for r in ev_reqs:
            if r["t"] == "PreQuest":
                nm = quest_label(r["id"])
                if nm:
                    s = "完成「%s」后" % nm
                    if s not in gate_parts:
                        gate_parts.append(s)
            elif r["t"] == "Friendliness":
                nn = npc_name_by_id.get(int(r["id"])) or ("NPC%d" % int(r["id"]))
                gate_parts.append("%s好感≥%g" % (nn, r["num"]))
        gate_txt = " + ".join(gate_parts)
        act_txt = "在「%s」伙房做菜时" % mp if "伙房" in disp_name else "在「%s」满足前置后互动时" % mp
        chance_txt = ("约%d%%概率触发（可反复尝试）" % int(chance)) if chance else "自动触发"
        cond_text = (gate_txt + "，" if gate_txt else "") + act_txt + chance_txt
        area = area_for_trigger(tr_map)
        events.append({
            "id": f"scene_step_{rid}_{mp}", "row": rid,
            "name": disp_name, "giver": giver, "map": mp,
            "area": area,
            "source": "scene", "npc": ev_npc,
            "cond": cond_text, "reqs": ev_reqs,
            "prov": {"rule": "sequence_trigger_hidden_step", "hidden_root": int(root_s),
                     "trigger_step": rid, "trigger_actor": m_actor.group(1).decode("latin1"),
                     "trigger_map": tr_map, "sequence": pakpath,
                     "chain": sorted(chain), "title_source": title_source,
                     "title_clue": auto_clue, "speaker_npc": ev_npc,
                     "gate_source": "blueprint_jump",
                     "jump_sources": bp_sources,
                     "chance": chance},
        })
        existing_rows.add(rid)

    # A touch-only trigger inside a hidden chain often only checks its own step
    # (NoQuest self#0), while the chain itself opens at a story-gated step.
    # Inherit the nearest preceding story gate in the same chain so e.g.
    # 长生殿 白惟一（2）~（4） don't show 可接 before 决战长生殿, and 藏宝洞
    # 叶飞（2）~（5） wait for the chain's first step gate.
    groups = {}
    for ev in events:
        pv = ev.get("prov") or {}
        if pv.get("rule") == "trigger_driven_hidden_root" and pv.get("hidden_root") is not None:
            groups.setdefault(int(pv["hidden_root"]), []).append(ev)
    for root_id, evs in groups.items():
        evs.sort(key=lambda e: int(e["row"]))
        inherited = None
        inherited_from = None
        for ev in evs:
            pv = ev.get("prov") or {}
            gates = [dict(g) for g in (pv.get("gates") or [])]
            if pv.get("gate_mode") == "external_gate" and gates:
                inherited = gates
                inherited_from = ev["row"]
            elif pv.get("gate_mode") == "touch_entry" and not gates and inherited:
                new_reqs = []
                for g in inherited:
                    g = dict(g)
                    if (g.get("t") == "PreQuest" and float(g.get("num") or 0) >= 4
                            and not g.get("label") and not quest_label(g.get("id"))):
                        g["label"] = "完成本段前序剧情"
                    new_reqs.append(g)
                for g in list(new_reqs):
                    if g.get("t") == "PreQuest" and float(g.get("num") or 0) == 1:
                        new_reqs.append({"t": "NoQuest", "id": g["id"], "num": 4})
                new_reqs.append({"t": "NoQuest", "id": root_id, "num": 4})
                new_reqs.append({"t": "NoQuest", "id": ev["row"], "num": 4})
                ev["reqs"] = new_reqs
                pv["gates"] = [dict(g) for g in inherited]
                pv["gate_mode"] = "external_gate"
                pv["inherited_gate_from"] = inherited_from

    # Replace vague placeholder conditions with the actual prerequisites from reqs.
    for ev in events:
        c0 = str(ev.get("cond") or "")
        if "对应任务阶段内前往触发点" in c0 or "推进对应主线剧情至对应阶段后" in c0:
            derived = reqs_cond_text(ev.get("reqs"), ev.get("map"), ev.get("row"))
            if derived:
                ev["cond"] = derived
        elif c0.startswith("进入触发区域自动触发"):
            gate = req_gate_prefix(ev.get("reqs"), ev.get("row"))
            if gate:
                ev["cond"] = gate + "，" + c0

    # Mark the first player-facing event of a hidden chain that has a free
    # entry trigger as actually available; later steps stay blocked until the
    # previous one is done.
    by_root = {}
    for ev in events:
        hr = (ev.get("prov") or {}).get("hidden_root")
        if hr:
            by_root.setdefault(int(hr), []).append(ev)
    for _hr, evs in by_root.items():
        evs.sort(key=lambda e: int(e.get("row") or 0))
        groups = {}
        for e in evs:
            groups.setdefault(e.get("name"), []).append(e)
        for same in groups.values():
            if len(same) > 1:
                for idx, e in enumerate(same):
                    e["name"] = str(e.get("name")) + "（%d）" % (idx + 1)
        chain = set(int(e.get("row") or 0) for e in evs)
        for e in evs:
            chain.update(int(x) for x in ((e.get("prov") or {}).get("chain") or []))
        first_gated = bool(evs and ((evs[0].get("prov") or {}).get("gates")))
        if not (chain & free_entry_steps) and not first_gated:
            continue
        prev = None
        for e in evs:
            if prev is None:
                e["entry_open"] = True
            else:
                # Same-root events are not necessarily one linear chain: a
                # trigger carrying its own external gate starts a separate
                # branch (e.g. 仙猿山's three challenge triggers, or 长生殿's
                # 段履霜/高伏骥 gates).  Only requirement-free follow-up steps
                # continue the previous branch as a sequence.
                egates = (e.get("prov") or {}).get("gates") or []
                if not egates:
                    e["prev_event"] = prev.get("name")
            prev = e

    # Source 6: generic world-map entry cutscenes that belong to a named main
    # quest stage. Example: 8085/8086 (凤凰洞 燕未还后续) — trigger box exists on
    # World/LV_World_S with empty RequirementActionSettings, the hidden row has
    # no localization, but its blueprint plays a level sequence, its manifest
    # folder resolves to 凤凰洞, and its parent main quest has an active travel
    # stage step (8081 离开碧波门，返回五仙教) completed at 五仙岭.
    def _folder_display_map(folder):
        if not folder:
            return None
        pref = str(folder).rstrip("/") + "/"
        counts = {}
        persistent = []
        for u in umaps:
            if not ("/" + pref in u or u.startswith(pref)):
                continue
            base = os.path.basename(u)[:-5]
            nm = mapnames.get(base)
            if not nm:
                continue
            counts[nm] = counts.get(nm, 0) + 1
            if base.endswith("_P"):
                persistent.append(nm)
        if persistent:
            return persistent[0]
        if counts:
            return max(counts.items(), key=lambda kv: kv[1])[0]
        return None

    _stage_trigger_map = {}
    for _tr in triggers:
        if str(_tr.get("map") or "").startswith("World/"):
            continue
        _props = _tr.get("props") or {}
        for _field in ("RequirementActionSettings", "出来条件和执行"):
            _val = _props.get(_field)
            if isinstance(_val, dict):
                _val = [_val]
            if not isinstance(_val, list):
                continue
            for _ras in _val:
                if not isinstance(_ras, dict):
                    continue
                _reqs = _ras.get("Requirements") or []
                _acts = _ras.get("Actions") or []
                if len(_reqs) != 1 or len(_acts) != 1:
                    continue
                _r, _a = _reqs[0], _acts[0]
                if (str(_r.get("Type", "")).split("::")[-1] == "PreQuest"
                        and float(_r.get("Num") or 0) == 1
                        and str(_a.get("Type", "")).split("::")[-1] == "JumpStep"
                        and int(_a.get("Id") or 0) == int(_r.get("Id") or 0)
                        and float(_a.get("Num") or 0) == 4):
                    _mp = trigger_map_name(_tr.get("map"))
                    if _mp and _mp != "世界地图":
                        _stage_trigger_map.setdefault(int(_r.get("Id") or 0), _mp)

    for _tr in triggers:
        if not str(_tr.get("map") or "").startswith("World/"):
            continue
        _am = re.match(r"JHTriggerBox(\d+)(?:-\d+)?$", str(_tr.get("actor") or ""))
        if not _am:
            continue
        _rid = int(_am.group(1))
        if _rid in scene_rows:
            continue
        _props = _tr.get("props") or {}
        _val = _props.get("RequirementActionSettings")
        if isinstance(_val, dict):
            _val = [_val]
        if isinstance(_val, list) and any(
                isinstance(x, dict) and (x.get("Requirements") or x.get("Actions"))
                for x in _val):
            continue  # non-empty trigger settings are handled by earlier passes
        _v = q.get(str(_rid)) or {}
        if not _v or str(_v.get("name") or "").strip():
            continue
        if _v.get("req") or _v.get("finished_actions"):
            continue
        _root = int(_v.get("owner") or 0)
        _rv = q.get(str(_root)) or {}
        if int(_rv.get("owner") or 0) != 0:
            continue
        if "EQuestClassFlag::Primary" not in str(_rv.get("class") or ""):
            continue
        _rname = str(_rv.get("name") or "")
        if not _rname:
            continue
        _fns = set()
        for _fn, _arr in ((bp_logic.get(str(_rid)) or {}).get("funcs") or {}).items():
            for _c in _arr or []:
                _fns.add(_c.get("fn"))
        if "PlaySequence" not in _fns:
            continue
        _manifest = manifest.get(str(_rid)) or {}
        _folders = _manifest.get("folders") or []
        _disp_map = _folder_display_map(_folders[0]) if _folders else None
        if not _disp_map:
            continue
        _cset = {int(x) for x in chain_of(_rid)}
        _cset.add(_rid)
        for _c in list(_cset):
            for _j in (bp_logic.get(str(_c)) or {}).get("jumps") or []:
                _a = _j.get("args") or []
                if (len(_a) >= 2 and isinstance(_a[0], (int, float))
                        and float(_a[-1] or 0) == 4):
                    _tid = int(_a[0])
                    if (str(_tid) in q and
                            int((q.get(str(_tid)) or {}).get("owner") or 0) == _root):
                        _cset.add(_tid)
        _chain = sorted(_cset)
        # Named sibling travel stage that is active at the departure hub and
        # completed when reaching the next main hub (e.g. 8081 at 五仙岭).
        _cand_stages = []
        for _k, _sv in q.items():
            if int(_k) == _root or int(_sv.get("owner") or 0) != _root:
                continue
            _ki = int(_k)
            if _ki in _stage_trigger_map and str(_sv.get("name") or "").strip():
                _cand_stages.append(_ki)
        if not _cand_stages:
            continue
        _stage = min(_cand_stages)
        # A world-map entry cutscene tied to a stage at a different hub is a
        # detour during that stage; if the stage must finish at a different map
        # its window is exactly PreQuest stage#1 .. NoQuest stage#4.
        _nev = q.get(str(_rid)) or {}
        _reqs = [
            {"t": "PreQuest", "id": _stage, "num": 1,
             "label": "主线「%s」进行中" % str((q.get(str(_stage)) or {}).get("name") or "")},
            {"t": "NoQuest", "id": _stage, "num": 4},
        ]
        for _c in _chain:
            _reqs.append({"t": "NoQuest", "id": _c, "num": 4})
        _disp_name = SCENE_NAMES.get(_rid, (
            _rname.replace("【主线】", "") + "·" + _disp_map + "隐藏剧情", "场景事件"))[0]
        _giver = SCENE_NAMES.get(_rid, ("", "场景事件"))[1]
        _cond = SCENE_CONDS.get(_rid) or (
            "主线「%s」期间，前往%s自动触发隐藏剧情" % (
                str((q.get(str(_stage)) or {}).get("name") or ""), _disp_map))
        events.append({
            "id": "scene_step_%d_%s" % (_rid, _disp_map), "row": _rid,
            "name": _disp_name, "giver": _giver, "map": _disp_map, "source": "scene",
            "cond": _cond, "repeatable": None,
            "close_reqs": [{"t": "PreQuest", "id": _stage, "num": 4},
                           {"t": "PreQuest", "id": _rid, "num": 4}],
            "reqs": _reqs,
            "prov": {"rule": "world_map_entry_cutscene", "hidden_root": _root,
                     "trigger_step": _rid, "trigger_actor": _tr.get("actor"),
                     "trigger_map": _tr.get("map"), "gate_stage": _stage,
                     "gate_stage_map": _stage_trigger_map.get(_stage),
                     "chain": _chain,
                     "title_source": "manual_override" if _rid in SCENE_NAMES else "auto"},
        })
        scene_rows.add(_rid)
        for _c in _chain:
            scene_rows.add(_c)

    # ================= Source 7: residual full-coverage rescue =================
    # Covers what the narrow per-rule passes above intentionally skipped:
    #  7a) unnamed hidden rows bound to a map trigger box (including requirement-only
    #      boxes, actor-name-bound boxes without Actions, and rows under umbrella
    #      roots like 无名岛 32000 that can never be "completed" as a root);
    #  7b) optional NPC talks inside named quests activated by CQuestStep #1;
    #  7c) explicit-gate NPC talk rows in unnamed roots (clue NPCs / follow-ups).
    _emitted_rows = set()
    _row_event_title = {}
    for _ev0 in events:
        if _ev0.get("row") is not None:
            _r0 = int(_ev0["row"])
            _emitted_rows.add(_r0)
            _row_event_title.setdefault(_r0, str(_ev0.get("name") or ""))
        _pr0 = _ev0.get("prov") or {}
        for _ck in ("chain",):
            for _x0 in (_pr0.get(_ck) or []):
                try:
                    _xi = int(_x0)
                except Exception:
                    continue
                _emitted_rows.add(_xi)
                _row_event_title.setdefault(_xi, str(_ev0.get("name") or ""))
        for _tk in ("talk_step", "trigger_step", "ls_cg_step", "state_row", "hidden_root"):
            try:
                _xi = int(_pr0.get(_tk) or 0)
            except Exception:
                _xi = 0
            if _xi:
                _emitted_rows.add(_xi)
                _row_event_title.setdefault(_xi, str(_ev0.get("name") or ""))
    for _mspec in MANUAL_SCENES:
        try:
            _mr = int(_mspec.get("row") or 0)
        except Exception:
            _mr = 0
        if _mr:
            _emitted_rows.add(_mr)
            try:
                for _mc in chain_of(int(root_id_of(_mr))):
                    _emitted_rows.add(int(_mc))
            except Exception:
                pass
        for _mk in ("talk_step", "trigger_step", "hidden_root"):
            try:
                _mv = int(_mspec.get(_mk) or 0)
            except Exception:
                _mv = 0
            if _mv:
                _emitted_rows.add(_mv)
    _emitted_ids = {ev["id"] for ev in events}
    _used_titles = {(str(ev.get("map") or ""), str(ev.get("name") or "")) for ev in events}
    _title_base_counts = {}
    for _m0, _n0 in _used_titles:
        _title_base_counts[(_m0, _n0)] = 1

    def _norm_row_reqs(v):
        out = []
        for r in (v.get("req") or []):
            if not isinstance(r, dict):
                continue
            t = str(r.get("type") or r.get("t") or "").split("::")[-1]
            rid0 = int(r.get("id") or r.get("Id") or 0)
            if not t or not rid0:
                continue
            out.append({"t": t, "id": rid0, "num": int(float(r.get("num") or r.get("Num") or 0))})
        return out

    def _row_dialog_texts(rid, downstream=None):
        ids = [int(rid)] + [int(x) for x in (downstream or []) if int(x) != int(rid)]
        lines = []
        for qid in ids:
            pref = str(qid) + "_"
            for k in sorted(loc):
                if not k.startswith(pref):
                    continue
                low = k.lower()
                if "dlgs" not in low and "optiontext" not in low:
                    continue
                s = str(loc.get(k) or "").strip()
                if s:
                    lines.append((qid, k, s))
        return lines

    def _norm_dialog_text(s):
        return re.sub(r"\s+", "", re.sub(r"<[^>]+>", "", str(s or "")))

    def _pick_speaker(lines):
        for _qid, _k, s in lines:
            p = parse_dialog_line(s)
            if not p:
                continue
            sp, tx = p
            if sp not in SPEAKER_IGNORE and meaningful_text(tx):
                return sp, tx
        return "", ""

    def _dialog_clue_from(lines):
        for _qid, _k, s in lines:
            p = parse_dialog_line(s)
            if p:
                sp, tx = p
                if meaningful_text(tx):
                    return tx
            else:
                t = _norm_dialog_text(s)
                if meaningful_text(t):
                    return t
        return ""

    def _cast_names_cached(rid):
        asset = os.path.join(SCENE, "LS_CG-%s.uasset" % rid)
        if not os.path.exists(asset):
            return []
        raw = open(asset, "rb").read()
        out = []
        for res, names in res_names.items():
            if len(res) < 4 or res.encode() not in raw:
                continue
            cn = res_cn.get(res)
            if not cn or cn in MAIN_NAMES or len(cn) < 2:
                continue
            if cn not in out:
                out.append(cn)
            if len(out) >= 4:
                break
        return out

    def _display_map_of_lv(lv):
        if not lv:
            return ""
        return mapnames.get(lv) or lv

    def _npc_unique_map(npc_id):
        if not npc_id:
            return ""
        lvs = (_npc_placed.get(int(npc_id)) or []) or (_npc_maps.get(int(npc_id)) or [])
        names = sorted({_display_map_of_lv(x) for x in lvs if x})
        return names[0] if len(names) == 1 else ""

    def _talk_map_for(rid, npc_ids, activator_ids):
        root0 = root_id_of(rid)
        # Compare by DISPLAY map name: quest/row maps and NPC maps often use
        # different LV aliases for the same visible map (e.g. main map vs sublevel).
        cand_names = []
        for x in [rid, root0] + list(activator_ids or []):
            for lv in (_rowmap.get(str(x)) or []) + (_quest_maps.get(int(x)) or []):
                dn = _display_map_of_lv(lv)
                if dn and dn not in cand_names:
                    cand_names.append(dn)
        cand_set = set(cand_names)
        inter = set()
        placed_inter = set()
        for nid in npc_ids or []:
            nm_names = {_display_map_of_lv(x) for x in (_npc_maps.get(int(nid)) or []) if x}
            np_names = {_display_map_of_lv(x) for x in (_npc_placed.get(int(nid)) or []) if x}
            if cand_set:
                inter.update(nm_names & cand_set)
                placed_inter.update(np_names & cand_set)
            else:
                inter.update(nm_names)
                placed_inter.update(np_names)
        both = [x for x in cand_names if x in inter and x in placed_inter]
        if both:
            return both[0]
        only = [x for x in cand_names if x in inter]
        if len(only) == 1:
            return only[0]
        if len(only) > 1:
            # Prefer a map explicitly placed for the NPC; otherwise first candidate.
            pl = [x for x in only if x in placed_inter]
            return (pl or only)[0]
        for nid in npc_ids or []:
            nm = _npc_unique_map(nid)
            if nm:
                return nm
        if len(cand_names) == 1:
            return cand_names[0]
        return ""

    # Normalize every trigger once with its normalized requirements and actions.
    _all_trig = []
    _row_trigs = {}
    for _tr in triggers:
        _props = _tr.get("props") or {}
        _reqs, _acts = [], []
        for _field in ("RequirementActionSettings", "出来条件和执行"):
            _val = _props.get(_field)
            if isinstance(_val, dict):
                _val = [_val]
            if not isinstance(_val, list):
                continue
            for _ras in _val:
                if not isinstance(_ras, dict):
                    continue
                for _r in (_ras.get("Requirements") or []):
                    if not isinstance(_r, dict) or not _r.get("Type") or not _r.get("Id"):
                        continue
                    _t = str(_r.get("Type")).split("::")[-1]
                    if _t == "None":
                        continue
                    try:
                        _reqs.append({"t": _t, "id": int(_r.get("Id")),
                                      "num": int(float(_r.get("Num") or 0))})
                    except Exception:
                        pass
                for _a in (_ras.get("Actions") or []):
                    if not isinstance(_a, dict):
                        continue
                    _t = str(_a.get("Type", "")).split("::")[-1]
                    _ids = _a.get("Id")
                    if isinstance(_ids, (int, float)):
                        _ids = [int(_ids)]
                    elif isinstance(_ids, list):
                        _ids = [int(x) for x in _ids if isinstance(x, (int, float))]
                    else:
                        _ids = []
                    for _aid in _ids:
                        if _aid:
                            _acts.append({"t": _t, "id": _aid,
                                          "num": int(float(_a.get("Num") or 0))})
        _tobj = {"actor": str(_tr.get("actor") or ""), "map_path": str(_tr.get("map") or ""),
                 "map": trigger_map_name(_tr.get("map")), "reqs": _reqs, "acts": _acts}
        _all_trig.append(_tobj)
        _m = re.search(r"JHTriggerBox(\d+)(?:-\d+)?$", _tobj["actor"])
        if _m:
            _row_trigs.setdefault(int(_m.group(1)), []).append(_tobj)
        for _a in _acts:
            if _a["t"] in ("JumpStep", "CQuestStep"):
                _row_trigs.setdefault(int(_a["id"]), []).append(_tobj)

    def _choose_trig(cands, rid):
        if not cands:
            return None
        def _score(tr):
            ext = [r for r in tr["reqs"] if not (r["id"] == rid and r["t"] == "NoQuest" and r["num"] in (0, 4))]
            self_act = any(a["id"] == rid for a in tr["acts"])
            return (1 if self_act else 0, len(ext), 1 if tr["map"] else 0)
        return sorted(cands, key=_score, reverse=True)[0]

    def _row_activators(rid):
        """Rows/blueprints that set this row to step 1 (CQuestStep/JumpStep/BP)."""
        out = []
        for sid2, sv2 in q.items():
            if not isinstance(sv2, dict):
                continue
            lists = [list(sv2.get("finished_actions") or [])]
            for lst in (sv2.get("opt_actions") or []):
                lists.append(list(lst or []))
            for lst in lists:
                for a in lst:
                    if not isinstance(a, dict):
                        continue
                    if int(a.get("id") or 0) != int(rid):
                        continue
                    if str(a.get("type", "")).split("::")[-1] in ("CQuestStep", "JumpStep") \
                            and int(float(a.get("num") or 0)) == 1:
                        out.append(int(sid2))
        for ks2, bv2 in bp_logic.items():
            for j in (bv2 or {}).get("jumps") or []:
                args = (j or {}).get("args") or []
                if len(args) >= 3 and isinstance(args[0], (int, float)) and int(args[0]) == int(rid) \
                        and int(args[2] or 0) == 1:
                    try:
                        out.append(int(ks2))
                    except Exception:
                        pass
        return sorted(set(out))

    def _downstream_rows(rid, limit=8):
        seen = {int(rid)}
        order = []
        queue = [int(rid)]
        while queue and len(order) < limit:
            cur = queue.pop(0)
            cv = q.get(str(cur)) or {}
            lists = [list(cv.get("finished_actions") or [])]
            for lst in (cv.get("opt_actions") or []):
                lists.append(list(lst or []))
            nxt = []
            for lst in lists:
                for a in lst:
                    if not isinstance(a, dict):
                        continue
                    if str(a.get("type", "")).split("::")[-1] not in ("JumpStep", "CQuestStep"):
                        continue
                    tid = int(a.get("id") or 0)
                    if not tid or tid in seen or str(tid) not in q:
                        continue
                    if root_id_of(tid) != root_id_of(rid):
                        continue
                    nxt.append(tid)
            for j in (bp_logic.get(str(cur)) or {}).get("jumps") or []:
                args = (j or {}).get("args") or []
                if args and isinstance(args[0], (int, float)):
                    tid = int(args[0])
                    if tid and tid not in seen and str(tid) in q and root_id_of(tid) == root_id_of(rid):
                        nxt.append(tid)
            for tid in nxt:
                if tid in seen:
                    continue
                seen.add(tid)
                order.append(tid)
                queue.append(tid)
                if len(order) >= limit:
                    break
        return order

    def _service_like(lines, v):
        txt = "".join(_norm_dialog_text(s) for _q, _k, s in lines)
        bad = ("坐船", "发船", "回到对岸", "换玉石", "想怎么换", "随便看", "拿好东西",
               "买几匹", "上好的海货", "舞一曲", "几件事还缺人处理", "今日的食谱",
               "看相", "卜一卦", "算命", "走过路过莫要错过")
        if any(w in txt for w in bad):
            return True
        acts = list(v.get("finished_actions") or [])
        for lst in (v.get("opt_actions") or []):
            acts += list(lst or [])
        for a in acts:
            if isinstance(a, dict) and str(a.get("type", "")).split("::")[-1] in ("RQuest", "CRandQuest"):
                return True
        return False

    def _content_signals(rid, v, lines):
        has_text = any(meaningful_text(_norm_dialog_text(s)) for _q, _k, s in lines)
        has_ls = str(rid) in ls_map
        eff = []
        acts = list(v.get("finished_actions") or [])
        for lst in (v.get("opt_actions") or []):
            acts += list(lst or [])
        for a in acts:
            if not isinstance(a, dict):
                continue
            t = str(a.get("type", "")).split("::")[-1]
            if t in ("CItem", "ASExp", "CYHD", "CGuildHonor", "ARandItem", "HealthTeam", "RTeam", "ChangeFightMap"):
                eff.append(t)
        bpv = bp_logic.get(str(rid)) or {}
        bp_seq = False
        for arr in (bpv.get("funcs") or {}).values():
            for c in arr or []:
                if c.get("fn") in ("PlaySequence", "FinishQuest"):
                    bp_seq = True
        return has_text, has_ls, bool(eff), bp_seq

    def _clean_trigger_reqs(reqs, rid, state_rid, map_name):
        out, seen = [], set()
        for r in reqs or []:
            t, rid2, num = r["t"], int(r["id"]), int(r["num"])
            if t == "NoQuest" and rid2 in (int(rid), int(state_rid)) and num in (0, 4):
                continue
            if t == "PreQuest" and rid2 == int(rid) and num <= 1:
                # self-stage guard: scene activation itself is the gate
                continue
            key = (t, rid2, num)
            if key in seen:
                continue
            seen.add(key)
            rr = {"t": t, "id": rid2, "num": num}
            if t == "PreQuest" and num >= 4 and not quest_label(rid2) and not rr.get("label"):
                _ev_t = _row_event_title.get(int(rid2)) or ""
                if _ev_t and _ev_t not in ("隐藏剧情",):
                    rr["label"] = "完成「%s」后" % _ev_t
                elif map_name:
                    rr["label"] = "完成「%s」前序剧情后" % map_name
                else:
                    rr["label"] = "完成前序剧情后"
            if t == "Item" and not rr.get("label"):
                rr["label"] = "持有指定信物"
            out.append(rr)
        return out

    _CN_NUM = ["", "一", "二", "三", "四", "五", "六", "七", "八", "九", "十"]
    def _add_event(ev):
        if ev["id"] in _emitted_ids:
            return False
        # Avoid duplicate display name on the same map; append a series qualifier.
        map0, name0 = str(ev.get("map") or ""), str(ev.get("name") or "")
        if (map0, name0) in _used_titles:
            base = name0
            k = _title_base_counts.get((map0, base), 1) + 1
            cand = base + "（%s）" % (_CN_NUM[k] if k < len(_CN_NUM) else str(k))
            while (map0, cand) in _used_titles:
                k += 1
                cand = base + "（%s）" % (_CN_NUM[k] if k < len(_CN_NUM) else str(k))
            ev["name"] = cand
            _title_base_counts[(map0, base)] = k
        else:
            _title_base_counts[(map0, name0)] = 1
        events.append(ev)
        _emitted_ids.add(ev["id"])
        _emitted_rows.add(int(ev["row"]))
        _row_event_title.setdefault(int(ev["row"]), str(ev.get("name") or ""))
        for _tk in ("talk_step", "trigger_step", "state_row", "hidden_root"):
            try:
                _xi = int((ev.get("prov") or {}).get(_tk) or 0)
            except Exception:
                _xi = 0
            if _xi:
                _emitted_rows.add(_xi)
                _row_event_title.setdefault(_xi, str(ev.get("name") or ""))
        for _x0 in ((ev.get("prov") or {}).get("chain") or []):
            try:
                _emitted_rows.add(int(_x0))
            except Exception:
                pass
        _used_titles.add((map0, ev["name"]))
        return True

    # ---------- 7a: residual trigger-bound hidden rows ----------
    _skip_res_rows = {
        8601, 8602,                 # 同游沼渡船（服务）
        11446,                      # 舞舫看舞（付费服务）
        11501, 11502,               # 船夫/名剑船夫（交通服务）
        11681, 11682,               # 幽云泽船夫（交通服务）
        13208, 18511,               # 胡商商店/玉石兑换（服务）
        18701, 18702, 18703, 18704, 18705, 18706, 18707, 18708, 18709,
        18710, 18711, 18712, 18713, 18714, 18715, 18716,  # 世界地图天佛窟环境传闻
        14051, 14071, 14101, 14151, # 元风门派日常发放
        30202, 30203, 30204, 30205, 30206, 30207,  # 二次铸剑（可重复兑换）
        30381,                      # 和璞山庄同一链条的前置旁白，由 30383 统一展示
        11333, 11334,               # 王钧可重复食谱发放（已有 event_rules 覆盖）
        16001, 16004,               # 柳麻衣孤立/重复对话数据（root 16013 无来源）
        32526,                      # 仙人渡瓷器贩子（纯兜售叫卖）
        32652, 32656,               # 游仙岛操练儿郎（可重复训练/领奖，避免污染任务雷达）
        31251, 31252,               # 和璞山庄考校后续（由 MANUAL_SCENES 31250 统一表示）
        17666,                      # 姑苏城比武招亲擂台过场（王霸天/汪曲），随主线演出的舞台CG，不是独立隐藏剧情
        18951, 18952, 18953, 18954, # 程家堡「宴终人散」/离开程家堡后的大地图收尾过场，不是欧阳小桃隐藏剧情
        32014,                      # 主线【玄火不灭】中与万花红会合的必经过场（世界地图玄火教入口触发），不是无名岛隐藏剧情
    }
    for _rid_s, _v in sorted(q.items(), key=lambda kv: int(kv[0])):
        _rid = int(_rid_s)
        if _rid in _skip_res_rows or _rid in _emitted_rows:
            continue
        if not isinstance(_v, dict) or _v.get("type") != 1 or _v.get("name") or _v.get("desc"):
            continue
        _root = int(root_id_of(_rid))
        _rv = q.get(str(_root)) or {}
        if int(_rv.get("owner") or 0) != 0 or (_rv.get("name") or "").strip() or (_rv.get("desc") or "").strip():
            continue  # named roots are handled by 7b / earlier passes
        _cands = _row_trigs.get(_rid) or []
        if not _cands:
            continue
        _tr = _choose_trig(_cands, _rid)
        _map_name = _tr.get("map") or ""
        if not _map_name:
            continue
        _down = _downstream_rows(_rid)
        _lines = _row_dialog_texts(_rid, _down)
        if _service_like(_lines, _v):
            continue
        _has_text, _has_ls, _has_eff, _bp_seq = _content_signals(_rid, _v, _lines)
        if not (_has_text or _has_ls or _has_eff or _bp_seq):
            continue
        # Also look at immediate downstream rows for content/speaker (e.g. 32007 -> 32009).
        _all_lines = _lines or _row_dialog_texts(_down[0], _down[1:]) if _down else _lines
        _sp, _sp_tx = _pick_speaker(_all_lines)
        _clue = _sp_tx or _dialog_clue_from(_all_lines)
        # state row: usually the row itself; if it only jumps another row to #4
        # (e.g. 32007 -> 32008#4), use that completion row so the event hides.
        _state = _rid
        _own_fin = int(((_v.get("finishing_dlgs") or {}).get("count") or 0)) if isinstance(_v.get("finishing_dlgs"), dict) else 0
        _own_req = int(((_v.get("request_dlgs") or {}).get("count") or 0)) if isinstance(_v.get("request_dlgs"), dict) else 0
        _fa = [a for a in (_v.get("finished_actions") or []) if isinstance(a, dict)]
        _self_hit = any(int(a.get("id") or 0) == _rid for a in _fa + _tr.get("acts", []))
        # Embedded stage cue filter: a contentless LS-only row whose only real
        # completion action marks ANOTHER (parent/flow) row finished is part of a
        # staged performance/quest flow (e.g. 17666 比武招亲擂台CG), not a
        # standalone missable scene. Keep manually curated entries.
        _other_fin = [
            a for a in _fa
            if str(a.get("type", "")).split("::")[-1] in ("JumpStep", "CQuestStep")
            and int(float(a.get("num") or 0)) == 4
            and int(a.get("id") or 0) not in (0, _rid)
        ]
        _has_npc_ref = bool((_v.get("fin_npc") or []) + (_v.get("req_npc") or []))
        if (_other_fin and not _own_fin and not _own_req and not _lines
                and not _has_npc_ref and _rid not in SCENE_NAMES and _rid not in SCENE_CONDS
                and "Primary" in str((q.get(str(_root)) or {}).get("class", ""))):
            continue
        if not _own_fin and not _own_req and not _self_hit and len(_fa) == 1:
            _a0 = _fa[0]
            if str(_a0.get("type", "")).split("::")[-1] in ("JumpStep", "CQuestStep") \
                    and int(float(_a0.get("num") or 0)) == 4 \
                    and int(_a0.get("id") or 0) not in (0, _rid) \
                    and str(int(_a0.get("id"))) in q:
                _state = int(_a0.get("id"))
        # requirements
        _reqs = _clean_trigger_reqs(_tr["reqs"], _rid, _state, _map_name)
        _has_gate = any(not (r["t"] == "NoQuest" and r["id"] == _rid and r["num"] == 4) for r in _reqs)
        if not _has_gate:
            _acts1 = _row_activators(_rid)
            _stage_names = []
            for _aid in _acts1:
                if _aid == _rid:
                    continue
                _av = q.get(str(_aid)) or {}
                _alab = clean_quest_name(_av.get("name") or "") or quest_label(_aid)
                if _alab:
                    _stage_names.append((_aid, _alab))
            if _stage_names:
                _sid2, _slab = _stage_names[0]
                _reqs = [{"t": "PreQuest", "id": int(_sid2), "num": 1},
                         {"t": "NoQuest", "id": int(_sid2), "num": 4}]
        _reqs.append({"t": "NoQuest", "id": int(_state), "num": 4})
        for _xr in (SCENE_EXTRA_REQS.get(_rid) or []):
            _key = (_xr.get("t"), int(_xr.get("id") or 0), int(_xr.get("num") or 0))
            if not any((r.get("t"), int(r.get("id") or 0), int(r.get("num") or 0)) == _key for r in _reqs):
                _reqs.insert(max(0, len(_reqs) - 1), dict(_xr))
        # automatic readable condition
        _cond = SCENE_CONDS.get(_rid)
        if not _cond:
            _cond = reqs_cond_text(_reqs, _map_name, _state)
        if not _cond:
            _cond = "前往%s触发点自动触发%s" % (
                _map_name,
                ("（线索：%s）" % short_clue(_clue)) if _clue else "（可错过的隐藏剧情）")
        # name / giver: override -> non-player speaker -> unique cast -> fallback
        if _rid in SCENE_NAMES:
            _name, _giver = SCENE_NAMES[_rid]
        else:
            _giver = _sp
            if not _giver:
                _chars = _cast_names_cached(_rid)
                if not _chars:
                    # try downstream LS asset too
                    for _d in _down[:2]:
                        _chars = _cast_names_cached(_d)
                        if _chars:
                            break
                if _chars:
                    _giver = _chars[0]
            if not _giver:
                _fin_names = [npc_name_by_id.get(int(x)) for x in (_v.get("fin_npc") or []) if int(x or 0)]
                _fin_names = [x for x in _fin_names if x]
                if _fin_names:
                    _giver = _fin_names[0]
            if not _giver:
                continue  # no NPC/cast identity: internal silent/cinematic row
            _name = _giver + "·隐藏剧情"
        # attach hidden root only when this event represents the whole small unnamed chain
        _chain = chain_of(_root) if _root else set()
        _prov = {"rule": "residual_trigger_scene", "trigger_step": _rid,
                 "state_row": _state, "trigger_actor": _tr.get("actor"),
                 "trigger_map": _tr.get("map_path"),
                 "title_source": "manual_override" if _rid in SCENE_NAMES else "auto",
                 "chain": sorted(_chain) if len(_chain) <= 12 else []}
        if _root and len(_chain) <= 12 and _root != 32000:
            _prov["hidden_root"] = _root
        _ev = {
            "id": "scene_res_%d_%s" % (_rid, _map_name), "row": int(_state),
            "name": _name, "giver": _giver, "map": _map_name, "source": "scene",
            "cond": _cond, "repeatable": None,
            "close_reqs": SCENE_CLOSE.get(_rid) or None,
            "reqs": _reqs,
            "prov": _prov,
        }
        _npc_ids = [int(x) for x in (_v.get("fin_npc") or []) + (_v.get("req_npc") or []) if int(x or 0)]
        if _npc_ids:
            _ev["npc"] = _npc_ids[0]
        _add_event(_ev)
        for _c in _chain:
            if len(_chain) <= 12:
                scene_rows.add(_c)

    # ---------- 7b: optional NPC talks inside named quests ----------
    _named_talk_added = 0
    _opt_seen = set()
    for _rid_s, _v in sorted(q.items(), key=lambda kv: int(kv[0])):
        _rid = int(_rid_s)
        if _rid in _emitted_rows or _rid in _skip_res_rows:
            continue
        if not isinstance(_v, dict) or _v.get("type") != 1 or _v.get("name") or _v.get("desc"):
            continue
        _fin_npcs = [int(x) for x in (_v.get("fin_npc") or []) if int(x or 0)]
        if not _fin_npcs:
            continue
        _fin_d = _v.get("finishing_dlgs") or {}
        _fin_cnt = int(_fin_d.get("count") or 0) if isinstance(_fin_d, dict) else len(_fin_d)
        _lines = _row_dialog_texts(_rid)
        if not _fin_cnt and not _lines:
            continue
        _root = int(root_id_of(_rid))
        _rv = q.get(str(_root)) or {}
        _root_named = bool((_rv.get("name") or "").strip() or (_rv.get("desc") or "").strip())
        _acts1 = [x for x in _row_activators(_rid) if x != _rid]
        if not _acts1:
            continue
        _named_act = []
        for _aid in _acts1:
            _av = q.get(str(_aid)) or {}
            _aroot = int(root_id_of(_aid))
            _arv = q.get(str(_aroot)) or {}
            if ((_arv.get("name") or "").strip() or (_arv.get("desc") or "").strip()) and _aroot != _root:
                _named_act.append((_aid, _aroot))
        if not (_root_named or _named_act):
            continue
        if _root == 32000:
            continue
        if _service_like(_lines, _v):
            continue
        _sp, _sp_tx = _pick_speaker(_lines)
        _npc = _fin_npcs[0]
        if not _sp:
            _sp = npc_name_by_id.get(_npc) or ""
        if not _sp:
            continue
        _clue = _sp_tx or _dialog_clue_from(_lines)
        _map_name = _talk_map_for(_rid, [_npc] + [int(x) for x in (_v.get("req_npc") or [])], _acts1)
        if not _map_name:
            continue
        _opt_key = (tuple(_acts1), _map_name, _sp, short_clue(_clue))
        if _opt_key in _opt_seen:
            continue
        if _rid in SCENE_NAMES:
            _name, _giver = SCENE_NAMES[_rid]
            _cond = SCENE_CONDS.get(_rid) or ""
        else:
            _giver = _sp
            _roots_lbl = []
            for _aid, _aroot in _named_act:
                _l = clean_quest_name((q.get(str(_aid)) or {}).get("name") or "") \
                    or quest_label(_aid) or clean_quest_name((q.get(str(_aroot)) or {}).get("name") or "")
                if _l and _l not in _roots_lbl:
                    _roots_lbl.append(_l)
            if not _roots_lbl and _root_named:
                _l = clean_quest_name(_rv.get("name") or "")
                if _l:
                    _roots_lbl.append(_l)
            _root_lbl = "」「".join(_roots_lbl[:2]) or "任务"
            _name = _giver + "·隐藏剧情"
            _cond = "进行「%s」期间，与%s的%s对话触发可选隐藏剧情%s" % (
                _root_lbl, _map_name, _giver,
                ("（线索：%s）" % short_clue(_clue)) if _clue else "")
        _cond = SCENE_CONDS.get(_rid) or _cond
        _prov = {"rule": "named_optional_talk", "talk_step": _rid,
                 "activators": _acts1[:8], "npc": _npc,
                 "title_source": "manual_override" if _rid in SCENE_NAMES else "auto"}
        _chain = chain_of(_root) if _root else set()
        if _root and not _root_named and len(_chain) <= 12:
            _prov["hidden_root"] = _root
        _ev = {
            "id": "scene_opt_talk_%d" % _rid, "row": _rid,
            "name": _name, "giver": _giver, "map": _map_name, "source": "scene",
            "npc": _npc, "cond": _cond, "step_only": True,
            "close_reqs": [{"t": "PreQuest", "id": _rid, "num": 4}],
            "reqs": [], "prov": _prov,
        }
        if _add_event(_ev):
            _named_talk_added += 1
            _opt_seen.add(_opt_key)
            if _prov.get("hidden_root"):
                scene_rows |= _chain

    # ---------- 7c: explicit-gate NPC talk rows in unnamed roots ----------
    _talk_added = 0
    for _rid_s, _v in sorted(q.items(), key=lambda kv: int(kv[0])):
        _rid = int(_rid_s)
        if _rid in _emitted_rows or _rid in _skip_res_rows:
            continue
        if not isinstance(_v, dict) or _v.get("type") != 1 or _v.get("name") or _v.get("desc"):
            continue
        _root = int(root_id_of(_rid))
        _rv = q.get(str(_root)) or {}
        if int(_rv.get("owner") or 0) != 0 or (_rv.get("name") or "").strip() or (_rv.get("desc") or "").strip():
            continue
        _req_npcs = [int(x) for x in (_v.get("req_npc") or []) if int(x or 0)]
        if not _req_npcs:
            continue
        _lines = _row_dialog_texts(_rid)
        if not _lines or _service_like(_lines, _v):
            continue
        _raw_prequ = [r for r in _norm_row_reqs(_v) if r["t"] == "PreQuest" and r["num"] >= 1]
        _reqfree_flower = False
        if not _raw_prequ:
            # Allow requirement-free hidden NPC interactions whose dialogue
            # continues inside the same unnamed hidden root (e.g. 31306 慕家弟子切磋).
            _root0 = int(root_id_of(_rid))
            _chain0 = chain_of(_root0) if _root0 else set()
            _acts_all = list(_v.get("finished_actions") or [])
            for _ol in (_v.get("opt_actions") or []):
                _acts_all += list(_ol or [])
            _cont = False
            for _a in _acts_all:
                if not isinstance(_a, dict):
                    continue
                if str(_a.get("type", "")).split("::")[-1] in ("JumpStep", "CQuestStep"):
                    _tid0 = int(_a.get("id") or 0)
                    if _tid0 and _tid0 != _rid and (_tid0 in _chain0 or int(root_id_of(_tid0)) == _root0):
                        _cont = True
                        break
            if not _cont or _root0 == _rid:
                continue
            _reqfree_flower = True
        _sp, _sp_tx = _pick_speaker(_lines)
        if not _sp:
            _sp = npc_name_by_id.get(_req_npcs[0]) or ""
        if not _sp:
            continue
        _map_name = SCENE_MAPS.get(_rid) or _talk_map_for(
            _rid, _req_npcs + [int(x) for x in (_v.get("fin_npc") or []) if int(x or 0)], [])
        if not _map_name:
            continue
        if _reqfree_flower:
            _rreqs = [{"t": "NoQuest", "id": _root0, "num": 4}]
        else:
            _rreqs = _clean_trigger_reqs(_norm_row_reqs(_v), _rid, _rid, _map_name)
            _rreqs.append({"t": "NoQuest", "id": _rid, "num": 4})
        _cond = SCENE_CONDS.get(_rid)
        if not _cond:
            _cond = reqs_cond_text(_rreqs, _map_name, _rid)
            if _cond:
                _cond = _cond.replace("触发点自动触发", "与%s对话触发" % _sp)
        if not _cond:
            _cond = "满足前置条件后，前往%s与%s对话触发" % (_map_name, _sp)
        if _rid in SCENE_NAMES:
            _name, _giver = SCENE_NAMES[_rid]
        else:
            _giver = _sp
            _name = _giver + "·隐藏剧情"
        _ev = {
            "id": "scene_talk_%d" % _rid, "row": _rid,
            "name": _name, "giver": _giver, "map": _map_name, "source": "scene",
            "npc": _req_npcs[0], "cond": _cond,
            "reqs": _rreqs,
            "prov": {"rule": "hidden_npc_talk_gate", "talk_step": _rid,
                     "title_source": "manual_override" if _rid in SCENE_NAMES else "auto"},
        }
        if _reqfree_flower:
            _ev["close_reqs"] = [{"t": "PreQuest", "id": _root0, "num": 4}]
        if _add_event(_ev):
            _talk_added += 1

    # Append manually verified hidden events that the automatic passes cannot
    # classify (see MANUAL_SCENES above). Keep them out of inherited/dedup logic.
    _have = {(int(ev["row"]), ev.get("map")) for ev in events}
    for spec in MANUAL_SCENES:
        key = (int(spec["row"]), spec["map"])
        if key in _have:
            continue
        _have.add(key)
        events.append({
            "id": spec["id"], "row": int(spec["row"]), "name": spec["name"],
            "giver": spec["giver"], "map": spec["map"], "source": "scene",
            "npc": spec.get("npc"), "cond": spec["cond"],
            "repeatable": bool(spec.get("repeatable")) or None,
            "close_reqs": spec.get("close_reqs") or None,
            "reqs": spec.get("reqs") or [],
            "prov": spec.get("prov") or {"rule": "manual_hidden_scene"},
        })

    # Reassign world-map entrance triggers to the destination map and add a
    # concrete "进入XX时触发" condition so they appear in that map's radar.
    for ev in events:
        _pv = ev.get("prov") or {}
        _actor = _pv.get("trigger_actor")
        if not str(_pv.get("trigger_map") or "").startswith("World/"):
            continue
        _dest = WORLD_ENTRANCE_MAP.get(_actor)
        if not _dest:
            continue
        _old_map = ev.get("map")
        if _old_map != _dest:
            ev["map"] = _dest
            _id = str(ev.get("id") or "")
            if _old_map and _id.endswith("_" + str(_old_map)):
                ev["id"] = _id[: -(len(str(_old_map)) + 1)] + "_" + _dest
        _ec = WORLD_ENTRANCE_CONDS.get(_actor)
        if _ec:
            ev["cond"] = _ec
        elif _dest not in str(ev.get("cond") or ""):
            ev["cond"] = (str(ev.get("cond") or "").rstrip("；;。") +
                          f"；位置：进入{_dest}时自动触发（大地图{_dest}入口处）")

    for ev in events:
        _rid = int(ev.get("row") or 0)
        if _rid in SCENE_NAMES:
            ev["name"], ev["giver"] = SCENE_NAMES[_rid]
    lines = ["-- AUTO-GENERATED by build_scene_events.py; do not edit by hand.",
             "-- Hidden main-story rows with CItem+LS_CG or trigger-driven LS_CG cutscenes.",
             "return {", "  events = {"]
    for ev in events:
        lines += ["    {", f"      id = {lua_str(ev['id'])},", f"      row = {ev['row']},",
                  f"      name = {lua_str(ev['name'])},", f"      giver = {lua_str(ev['giver'])},",
                  f"      map = {lua_str(ev['map'])},", f"      source = {lua_str(ev['source'])},",
                  f"      cond = {lua_str(ev['cond'])},"]
        if ev.get("reqs"):
            lines.append(f"      reqs = {lua_reqs(ev['reqs'])},")
        if ev.get("close_reqs"):
            lines.append(f"      close_reqs = {lua_reqs(ev['close_reqs'])},")
        if ev.get("area"):
            lines.append(f"      area = {lua_str(ev['area'])},")
        if ev.get("entry_open"):
            lines.append("      entry_open = true,")
        if ev.get("repeatable"):
            lines.append("      repeatable = true,")
        if ev.get("outcome_root"):
            lines.append(f"      outcome_root = {int(ev['outcome_root'])},")
        if ev.get("step_only"):
            lines.append("      step_only = true,")
        if ev.get("prev_event"):
            lines.append(f"      prev_event = {lua_str(ev['prev_event'])},")
        _hr = (ev.get("prov") or {}).get("hidden_root")
        if _hr:
            lines.append(f"      hidden_root = {int(_hr)},")
        if ev.get("npc"):
            lines.append(f"      npc = {int(ev['npc'])},")
        lines.append("    },")
    lines += ["  },", "}", ""]
    open(os.path.join(HERE, "scene_events.lua"), "w", encoding="utf-8").write("\n".join(lines))
    meta = {ev["id"]: {
        "id": ev["id"], "row": ev["row"], "name": ev["name"], "giver": ev["giver"],
        "map": ev["map"], "source": ev.get("source"), "cond": ev.get("cond"),
        "npc": ev.get("npc"), "reqs": ev.get("reqs") or [], "prov": ev.get("prov") or {},
        "close_reqs": ev.get("close_reqs") or [],
        "outcome_root": ev.get("outcome_root"),
        "repeatable": bool(ev.get("repeatable")),
        "step_only": bool(ev.get("step_only")),
    } for ev in events}
    json.dump(meta, open(os.path.join(HERE, "scene_events_meta.json"), "w", encoding="utf-8"),
              ensure_ascii=False, indent=1)
    for ev in events:
        print(ev["row"], ev["name"], ev["giver"], ev["map"], ev.get("reqs") or "")
    print("events=", len(events))


if __name__ == "__main__":
    main()
