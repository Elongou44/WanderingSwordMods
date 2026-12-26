#!/usr/bin/env python3
"""Build event_rules.lua from the game's map trigger boxes + Quests table.

Event side quests have no NPC talk step. Two sources are merged:
1. Map trigger boxes (map_triggers.json, extracted from the pak):
   a trigger whose action targets a step of a side-quest root, and whose
   requirements do NOT refer to that same root's steps, is an entry condition
   for that root (e.g. 砥砺精进 <- 11873 completed). Only requirements we can
   evaluate safely at runtime (PreQuest / NoQuest) are auto-imported.
2. Manual/wiki rules below for event quests whose condition is not stored in
   any asset table (e.g. 破庙老猿 / 11370).
"""
import collections
import json
import pathlib
import re

BASE = pathlib.Path(__file__).resolve().parent
TRIGGERS = BASE / "map_triggers.json"
OUT = BASE / "event_rules.lua"

# Directory (map asset path prefix) -> persistent level key in mapdata.maps.
DIR_LEVEL = {
    "JiangNan/Map25": "LV_25_P",
    "JiangNan/Map28": "LV_28_P",
    "JiangNan/Map32": "LV_32_P",
    "JiangNan/Map36_QingHeChung": "LV_36_P",
    "JiangNan/Map42_tianjianzong": "LV_42_P",
    "JiangNan/Map44_QingLuoShan": "LV_44_P",
    "JiangNan/Map49_fancheng": "LV_49_P",
    "JiangNan/Map55_Lianxinhu": "LV_55_P",
    "JiangNan/Map57_Tancheng": "LV_57_P",
    "JiangNan/Map62_Wumingyandong": "LV_62_P",
    "JiangNan/Map_GaiBang": "LV_GaiBang_P",
    "NangJiang/Map904_YYZ": "LV_904_P",
    "NangJiang/Map909_WuXianJiao": "LV_909_P",
    "NangJiang/Map911_Manyinling": "LV_911_P",
    "NangJiang/Map913_Changshengdian": "LV_913_P",
    "ShuZhong/Map411_Shenyingmen": "LV_411_P",
    "WuDang": "LV_WuDang_P",
}

# Rules sourced from walkthrough/wiki (conditions not present in asset tables).
MANUAL = {
    11370: {
        "name": "破庙老猿",
        "map": "城隍庙",
        "source": "wiki",
        "child": 11371,
        "requires": [
            # window closes once 步微月/碧海仙踪 opens (28000 东海明珠 / 28200 东海仙踪):
            # NoQuest#1 = not in progress, NoQuest#4 = not completed (see main.lua event_cond_ok)
            {"t": "NoQuest", "id": 28000, "num": 0},
            {"t": "NoQuest", "id": 28200, "num": 0},
        ],
        "note": "剑法精通≥100(数值门槛无法自动核验)；见步微月/碧海仙踪开启前有效；无其它支线完成前置",
    },
    # --- Wiki-filled side quests (atwiki / B站 / 游侠网 / 小黑盒) ---
    11875: {"name": "砥砺精进", "map": "梧桐村", "source": "wiki", "child": 11876,
            "requires": [{"t": "PreQuest", "id": 11867, "num": 4}],
            "note": "山猪为患(11867)完成后与卫霍对话；随后带卫霍去阎浮镇武馆"},
    11910: {"name": "津鲤锦鲤", "map": "津鲤村", "source": "wiki", "child": 11912,
            "requires": [{"t": "PreQuest", "id": 11895, "num": 4},
                         {"t": "InTeam", "id": 11708},
                         {"t": "InTeam", "id": 10268}],
            "note": "出师考验(11895)后带司马铃、上官虹到津鲤村触发"},
    12050: {"name": "冲突", "map": "平康城", "source": "wiki", "child": 12051,
            "requires": [{"t": "PreQuest", "id": 5254, "num": 4},
                         {"t": "NoQuest", "id": 12050, "num": 4}],
            "note": "主线平康之行「路见不平」(5254)后，重新进入平康城触发"},
    12310: {"name": "烟霞剑客", "map": "樊城", "source": "wiki", "child": 12312,
            "requires": [{"t": "PreQuest", "id": 5500, "num": 1},
                         {"t": "NoQuest", "id": 5500, "num": 4}],
            "note": "主线峋谷风云(5500)进行中进入樊城客栈触发，仅进行中有效"},
    12605: {"name": "伤魂调·序曲", "map": "谭城", "source": "wiki", "child": 12607,
            "requires": [{"t": "PreQuest", "id": 5681, "num": 4},
                         {"t": "NoQuest", "id": 12605, "num": 4}],
            "note": "天龙帮大战结束、进入战后余波(5681)后，到谭城戏台触发"},
    12685: {"name": "出笼之鸟", "map": "幽云泽渡口", "source": "trigger", "child": 12687,
            "requires": [{"t": "PreQuest", "id": 12673, "num": 4},
                         {"t": "InTeam", "id": 7502}],
            "note": "完成丐帮大战「黑白无常伏诛」(12673)后，带李元兴在渡口找船夫坐船「送我去西岸」，到西岸后自动触发"},
    12700: {"name": "伤魂何处？", "map": "蔓阴林", "source": "wiki", "child": 12701,
            "requires": [{"t": "PreQuest", "id": 12685, "num": 4}],
            "note": "出笼之鸟(12685)后续，蔓阴林第二朵双生荼蘼处"},
    13300: {"name": "拜谒神鹰门", "map": "神鹰门", "source": "wiki", "child": 13302,
            "requires": [{"t": "PreQuest", "id": 13080, "num": 4},
                         {"t": "NoQuest", "id": 13300, "num": 4}],
            "note": "一线天大战结束(13080)后进入神鹰门触发"},
    14200: {"name": "武道之始", "map": "武当派", "source": "wiki", "child": 14203,
            "requires": [{"t": "PreQuest", "id": 5213, "num": 4}],
            "note": "拜师武当(5213)后与道妙对话接取，长期可做"},
    17030: {"name": "行凶者", "map": "姑苏城", "source": "wiki", "child": 17031,
            "requires": [{"t": "PreQuest", "id": 5860, "num": 1},
                         {"t": "NoQuest", "id": 5860, "num": 4},
                         {"t": "PreQuest", "id": 7015, "num": 4, "label": "主线推进至「龙蛇不辨」阶段"}],
            "note": "主线南疆之行(5860)推进到龙蛇不辨阶段后，到姑苏城码头/城门触发；南疆之行结束前有效"},
    17180: {"name": "石赫遇刺", "map": "五仙教", "source": "wiki", "child": 17182,
            "alternates": [
                # 石赫遇刺只在主线「阴影笼罩」(7280) 期间有效：兵祸之乱后、
                # 龙桑杰兵临五仙岭（犄角之蛇 7300）前；主线推进到犄角之蛇后
                # 石赫屋舍触发点不再有效，不能继续显示可接。
                [{"t": "PreQuest", "id": 17153, "num": 4},
                 {"t": "NoQuest", "id": 7300, "num": 0}],
                [{"t": "PreQuest", "id": 17171, "num": 1},
                 {"t": "NoQuest", "id": 17171, "num": 4},
                 {"t": "NoQuest", "id": 7300, "num": 0}],
            ],
            "note": "完成「兵祸之乱」后、主线「犄角之蛇」开始前，前往五仙教西南平台石赫屋舍触发；若已接「禁忌之术」，在找寻石赫时同样触发（开启石赫遇刺，随后回五神殿告知蓝孔雀）"},
    17320: {"name": "乘黄试炼", "map": "长生殿", "source": "wiki", "child": 17323,
            "requires": [{"t": "PreQuest", "id": 8865, "num": 4},
                         {"t": "NoQuest", "id": 17320, "num": 4}],
            "note": "决战长生殿推进到「油尽灯枯」(8865)后，在长生殿触发"},
    17542: {"name": "云相太极", "map": "武当禁地", "source": "wiki", "child": 17544,
            "requires": [{"t": "PreQuest", "id": 5850, "num": 4},
                         {"t": "PreQuest", "id": 17541, "num": 4, "label": "回武当派山门触发道妙授予禁地令牌"}],
            "note": "主线晋升执法弟子(5850)完成后先回武当派山门触发道妙授予令牌，再进武当禁地参悟；长期可做"},
    20030: {"name": "劝阻肖寒光", "map": "天剑宗", "source": "wiki", "child": 20031,
            "requires": [{"t": "PreQuest", "id": 20455, "num": 1},
                         {"t": "NoQuest", "id": 20455, "num": 4}],
            "note": "少林剑诀推进到等候剑决(20455)阶段后，去天剑宗找肖寒光触发；剑决前夜后关闭"},
    20035: {"name": "赔礼道歉", "map": "天剑宗", "source": "wiki", "child": 20037,
            "requires": [{"t": "PreQuest", "id": 20030, "num": 1},
                         {"t": "NoQuest", "id": 20030, "num": 4},
                         {"t": "PreQuest", "id": 20033, "num": 4, "label": "在「劝阻肖寒光」中完成元启挑战"}],
            "note": "劝阻肖寒光(20030)进行中、元启挑战结束后到天剑宗靠近守门弟子触发，仅进行中有效"},
    20050: {"name": "肖寒光拜庄", "map": "名剑山庄", "source": "wiki", "child": 20052,
            "requires": [{"t": "PreQuest", "id": 20035, "num": 4}],
            "note": "赔礼道歉(20035)完成后前往名剑山庄自动触发"},
    29500: {"name": "乞丐与宝书", "map": "姑苏城", "source": "wiki", "child": 29504,
            "requires": [{"t": "PreQuest", "id": 5213, "num": 4}],
            "note": "拜师武当(5213)后进入姑苏城触发；触发后比武招亲关闭，完成后开启和璞山庄(29700)"},
    23200: {"name": "真武", "map": "武当派", "source": "wiki", "child": 23202,
            "alternates": [[{"t": "PreQuest", "id": 22050, "num": 4},
                            {"t": "NoQuest", "id": 23200, "num": 4}],
                           [{"t": "PreQuest", "id": 17568, "num": 4},
                            {"t": "NoQuest", "id": 23200, "num": 4}]],
            "note": "主线天佛窟「找寻清霄」(22050)后回武当，或在武当禁地取出真武剑(17568)后触发"},
    # --- Wiki-derived chain conditions (continuous side-quest lines) ---
    18910: {"name": "周家纠葛 - 复仇", "map": "临昌", "source": "wiki", "child": 18916,
            "requires": [{"t": "PreQuest", "id": 11388, "num": 4},
                         {"t": "InTeam", "id": 8001}],
            "note": "周家纠葛(11388)完成后进入临昌触发；atwiki 明确标注需要冷鹰在队"},
    12780: {"name": "诊治裴庆", "map": "甘泉村", "source": "wiki", "child": 12781,
            # 甘泉苦水链内事件：仅在 12815 进行中(1..3)可接，完成后关闭（按过窗不计可接口径）
            "requires": [{"t": "PreQuest", "id": 12815, "num": 1},
                         {"t": "NoQuest", "id": 12815, "num": 4}],
            "note": "甘泉苦水(12815)链内事件，仅进行中有效；如后续游戏内确认完成后仍可接再放开"},
    12915: {"name": "穷山矿脉", "map": "甘泉村", "source": "wiki", "child": 12915,
            "requires": [{"t": "PreQuest", "id": 12905, "num": 4}]},
    12935: {"name": "鬼鹰现踪", "map": "甘泉村", "source": "wiki", "child": 12936,
            # 晦明朝夕链内事件：仅 13000 进行中(1..3) 有效
            "requires": [{"t": "PreQuest", "id": 13000, "num": 1},
                         {"t": "NoQuest", "id": 13000, "num": 4}],
            "note": "晦明朝夕(13000)链内事件，仅进行中有效；待游戏内复核"},
    13280: {"name": "甘泉村庆功", "map": "甘泉村", "source": "wiki", "child": 13281,
            "requires": [{"t": "PreQuest", "id": 13000, "num": 4}]},
    13290: {"name": "重返平阳堡", "map": "平阳堡", "source": "wiki", "child": 13291,
            "requires": [{"t": "PreQuest", "id": 13280, "num": 4}]},
    16018: {"name": "药圣之约", "map": "姑苏城", "source": "wiki", "child": 16020,
            "requires": [{"t": "PreQuest", "id": 16009, "num": 4}]},
    16650: {"name": "霹雳门余波", "map": "霹雳门", "source": "wiki", "child": 16650,
            "requires": [{"t": "PreQuest", "id": 16300, "num": 4}]},
    # 重返霹雳门（17100）是主线「龙蛇不辨」（7005）进行中进入霹雳门触发的剧情，
    # 根与首步在 Quests 表里无前置，需靠主线窗口门控；汤统 17122 只是链内后续询问步。
    17100: {"name": "重返霹雳门", "map": "霹雳门", "source": "trigger", "child": 17101,
            "requires": [{"t": "PreQuest", "id": 7005, "num": 1},
                         {"t": "NoQuest", "id": 7005, "num": 4}],
            "note": "主线「【主线】龙蛇不辨」进行中时进入霹雳门自动触发（需在队：冷无情）；触发后先找莲芯对话，再依次与童安、叶飞/燕未还、冷无情/李元兴、欧阳雪、汤统对话"},
    17170: {"name": "禁忌之术", "map": "凤凰洞", "source": "wiki", "child": 17171,
            # 兵祸之乱链内事件：仅 17140 进行中(1..3) 有效
            "requires": [{"t": "PreQuest", "id": 17140, "num": 1},
                         {"t": "NoQuest", "id": 17140, "num": 4}],
            "note": "兵祸之乱(17140)链内事件，仅进行中有效"},
    29700: {"name": "和璞山庄", "map": "和璞山庄", "source": "wiki", "child": 29710,
            "requires": [{"t": "PreQuest", "id": 29500, "num": 4}]},
    30000: {"name": "协助叶家兄妹掌握玉枪", "map": "和璞山庄", "source": "wiki", "child": 30001,
            "requires": [{"t": "PreQuest", "id": 29800, "num": 4}]},
    30040: {"name": "夤夜访客", "map": "和璞山庄", "source": "wiki", "child": 30041,
            "requires": [{"t": "PreQuest", "id": 30000, "num": 4}]},
    30080: {"name": "流转", "map": "和璞山庄", "source": "wiki", "child": 30081,
            "requires": [{"t": "PreQuest", "id": 30040, "num": 4}]},
    30110: {"name": "武家旧事", "map": "姑苏城", "source": "wiki", "child": 30110,
            "requires": [{"t": "PreQuest", "id": 12120, "num": 4}]},
    30360: {"name": "慕艾的考验", "map": "和璞山庄", "source": "wiki", "child": 30362,
            "requires": [{"t": "PreQuest", "id": 13290, "num": 4},
                         {"t": "PreQuest", "id": 29800, "num": 4}]},
    11606: {"name": "毒蝎夺命", "map": "清河村", "source": "wiki", "child": 11607,
            "requires": [{"t": "PreQuest", "id": 5231, "num": 1}]},
    12060: {"name": "公子相邀", "map": "平康城", "source": "wiki", "child": 12061,
            # 再赴平康(5275) 链内事件：仅 5275 进行中(1..3) 有效
            "requires": [{"t": "PreQuest", "id": 5275, "num": 1},
                         {"t": "NoQuest", "id": 5275, "num": 4}],
            "note": "再赴平康(5275)链内事件，仅进行中有效"},
    12200: {"name": "绝响难求", "map": "名剑山庄", "source": "wiki", "child": 12203,
            # wiki/攻略：仅在叛徒(5749)结束后、晋升传功弟子(5750)开始前触发；晋升后关闭
            "requires": [{"t": "PreQuest", "id": 5700, "num": 4},
                         {"t": "PreQuest", "id": 5749, "num": 4},
                         {"t": "NoQuest", "id": 5750, "num": 0}],
            "note": "名剑探病(5700)及叛徒(5749)完成后、晋升传功弟子(5750)开始前，回名剑山庄莫邪阁(欧阳雪房间)门前触发；晋升传功弟子后关闭"},
    12400: {"name": "莫问的喜好", "map": "武当派", "source": "wiki", "child": 12401,
            "requires": [{"t": "PreQuest", "id": 5275, "num": 4}]},
    12435: {"name": "故人", "map": "武当派", "source": "wiki", "child": 12438,
            "requires": [{"t": "PreQuest", "id": 5700, "num": 4}],
            "note": "名剑探病(5700)完成后回武当派自动触发，随后前往谭城寻找莫问"},
    28070: {"name": "黄金蟹斗", "map": "仙人渡", "source": "wiki", "child": 28073,
            # 仅在 28000【东海明珠】进行中(1..3)有效：PreQuest#1 在本 mod 里是 st>=1，
            # 完成后(4)也会通过，因此必须加 NoQuest 28000#4 关闭窗口（仙人渡·柏二爷阶段）。
            "requires": [{"t": "PreQuest", "id": 28000, "num": 1},
                         {"t": "NoQuest", "id": 28000, "num": 4}],
            "note": "仅 28000【东海明珠】进行中有效（仙人渡柏二爷）；完成后关闭"},
    12120: {"name": "女帅胆魄", "map": "一线天", "source": "wiki", "child": 12122,
            "requires": [{"t": "PreQuest", "id": 13510, "num": 4}],
            "note": "平阳王家(13510)完成后，带吕仙儿到一线天最深处触发"},
    # --- NPCs.uexp ReqAndActOnFriendlinessChanged auto-extracted conditions ---
    14300: {"name": "卫霍的承诺", "map": "梧桐村", "source": "friend", "child": 14302,
            "requires": [{"t": "Friendliness", "id": 10047, "num": 61},
                         {"t": "InTeam", "id": 10047}]},
    11867: {"name": "山猪为患", "map": "梧桐村", "source": "friend", "child": 11868,
            "requires": [{"t": "Friendliness", "id": 10047, "num": 61},
                         {"t": "InTeam", "id": 10047}]},
    12020: {"name": "断天绝景", "map": "断天崖", "source": "friend", "child": 12021,
            "requires": [{"t": "Friendliness", "id": 10131, "num": 60},
                         {"t": "InTeam", "id": 10131}]},
    12030: {"name": "塞外风光", "map": "峋谷关", "source": "friend", "child": 12031,
            "requires": [{"t": "Friendliness", "id": 10131, "num": 80},
                         {"t": "InTeam", "id": 10131},
                         {"t": "PreQuest", "id": 12008, "num": 4},
                         {"t": "PreQuest", "id": 12017, "num": 4},
                         {"t": "PreQuest", "id": 12028, "num": 4},
                         {"t": "PreQuest", "id": 5657, "num": 4}]},
    12075: {"name": "北山寒尸", "map": "北山村", "source": "friend", "child": 12076,
            "requires": [{"t": "Friendliness", "id": 10221, "num": 60},
                         {"t": "InTeam", "id": 10221},
                         {"t": "PreQuest", "id": 12060, "num": 4}]},
    11920: {"name": "姑苏曼舞", "map": "姑苏城", "source": "friend", "child": 11929,
            "requires": [{"t": "Friendliness", "id": 11708, "num": 80},
                         {"t": "InTeam", "id": 11708},
                         {"t": "InTeam", "id": 10268}]},
    # --- Companion / story chain conditions from guide/wiki ---
    11688: {"name": "睹物思乡", "map": "梧桐村", "source": "wiki",
            "requires": [{"t": "PreQuest", "id": 11685, "num": 4},
                         {"t": "Item", "id": 10371, "num": 1}],
            "note": "完成「药谷取蜜」后与龙桑加对话领取秋海棠并自动接取；把秋海棠带回梧桐村交给孙郎中"},
    12570: {"name": "娄赴召的归宿", "map": "莲心湖", "source": "wiki", "child": 12571,
            "requires": [{"t": "PreQuest", "id": 12540, "num": 4},
                         {"t": "NoQuest", "id": 5508, "num": 0}],
            "note": "雷家村支线（反攻前奏）完成后进莲心湖触发；峋谷风云 5508 开始前有效"},
    12395: {"name": "昏鸦", "map": "青萝山", "source": "wiki", "child": 12396,
            "requires": [{"t": "NoQuest", "id": 5424, "num": 0}],
            "note": "无完成前置，进青萝山触发；品剑大会 5424 开始前有效"},
    12230: {"name": "【紧急任务】天龙暗桩", "map": "武当派", "source": "wiki", "child": 12231,
            "requires": [{"t": "PreQuest", "id": 5302, "num": 4}],
            "note": "触发盒动作是 JumpStep#0(重置)已被自动规则排除；wiki：再赴平康(5302)完成后找道通师叔接"},
    12575: {"name": "再遇无情", "map": "桃花林", "source": "wiki",
            "requires": [{"t": "PreQuest", "id": 12540, "num": 4},
                         {"t": "PreQuest", "id": 12570, "num": 4},
                         {"t": "PreQuest", "id": 5691, "num": 4}],
            "note": "反攻前奏(12540)与娄赴召的归宿(12570)完成，且主线战后余波·大战平息(5691)完成后桃花林触发；叶飞在队为可选对话"},
    # 12625 玉容皓皓：由丐帮总舵地图触发盒 JHTriggerBox12626（NoQuest 12626#0 ->
    # JumpStep 12626#4）自动生成，不再用错误的 wiki 规则（谭城 + 完成伤魂调·序曲）。
    12710: {"name": "同游西凉", "map": "卧秋山", "source": "wiki",
            "requires": [{"t": "Friendliness", "id": 7502, "num": 80},
                         {"t": "Friendliness", "id": 12011, "num": 80},
                         {"t": "InTeam", "id": 7502},
                         {"t": "InTeam", "id": 12011},
                         {"t": "PreQuest", "id": 12685, "num": 4}]},
    13213: {"name": "程家二爷", "map": "天水城", "source": "wiki",
            "requires": [{"t": "PreQuest", "id": 12815, "num": 1},
                         {"t": "NoQuest", "id": 12815, "num": 4}],
            "note": "甘泉苦水(12815)链内事件，仅进行中有效"},
    # 14127 归元刀法不是可接任务：Quest_14126 完成蓝图会检查道微(5007)好感并
    # FinishQuest 14127 自动完成，没有 NPC 对话/触发入口，不能按可接事件规则输出。
    16000: {"name": "异种金蝎", "map": "姑苏城", "source": "wiki",
            "requires": [{"t": "PreQuest", "id": 5700, "num": 1}]},
    17008: {"name": "古卷帛书", "map": "幽云泽渡口", "source": "wiki",
            "requires": [{"t": "PreQuest", "id": 5860, "num": 1},
                         {"t": "NoQuest", "id": 5860, "num": 4}]},
    17340: {"name": "辞别", "map": "神树崖", "source": "wiki", "child": 17341,
            "requires": [{"t": "PreQuest", "id": 17335, "num": 4},
                         {"t": "NoQuest", "id": 17340, "num": 4}],
            "note": "乘黄试炼领悟后（17335 完成），到神树崖 JHTriggerBox17341 触发；之后邀请段履霜/段朝晨在长生殿"},
    18530: {"name": "天青台盏", "map": "苍岚村", "source": "wiki",
            "requires": [{"t": "PreQuest", "id": 12815, "num": 1},
                         {"t": "NoQuest", "id": 12815, "num": 4}],
            "note": "甘泉苦水(12815)链内事件，仅进行中有效"},
    18545: {"name": "同情心 - 归宿", "map": "阎浮镇", "source": "wiki",
            "requires": [{"t": "InTeam", "id": 11708}]},
    18800: {"name": "灭门之案 - 真凶", "map": "平康城", "source": "wiki",
            "requires": [{"t": "PreQuest", "id": 11272, "num": 4},
                         {"t": "PreQuest", "id": 12200, "num": 4},
                         {"t": "InTeam", "id": 11509}]},
    # --- Early/late main-story chapter chain (guide order) ---
    11388: {"name": "周家纠葛", "map": "城隍庙", "source": "wiki",
            "requires": [{"t": "Always", "id": 0, "num": 0}]},
    11405: {"name": "比武招亲", "map": "姑苏城", "source": "wiki",
            "requires": [{"t": "PreQuest", "id": 5213, "num": 4},
                         {"t": "NoQuest", "id": 29500, "num": 0}],
            "note": "拜师武当(5213)完成后，未触发乞丐与宝书(29500)时到姑苏城触发"},
    16032: {"name": "人面鬼蛛", "map": "竹海", "source": "wiki",
            "requires": [{"t": "PreQuest", "id": 16018, "num": 4}]},
    11603: {"name": "插翅虎的来历", "map": "清河村", "source": "wiki",
            "requires": [{"t": "Item", "id": 10360, "num": 1}]},
    17140: {"name": "兵祸之乱", "map": "五仙教", "source": "wiki",
            "requires": [{"t": "PreQuest", "id": 7140, "num": 1},
                         {"t": "NoQuest", "id": 7140, "num": 4}],
            "note": "无角之龙(7140)进行中，在五仙教地牢见龙桑杰触发；龙桑杰逃走/7140结束后关闭"},
    20080: {"name": "厂卫动作", "map": "姑苏城", "source": "wiki",
            "requires": [{"t": "PreQuest", "id": 20050, "num": 4}]},
    20100: {"name": "回天剑宗", "map": "天剑宗", "source": "wiki",
            "requires": [{"t": "PreQuest", "id": 20080, "num": 4}]},
    20330: {"name": "玄火神丹", "map": "峋谷关", "source": "wiki",
            "requires": [{"t": "PreQuest", "id": 20080, "num": 4},
                         {"t": "NoQuest", "id": 20330, "num": 4}],
            "note": "完成「厂卫动作」（姑苏客栈剧情）后，进入峋谷关自动触发开场（将军府接取玄火神丹线）"},
    21000: {"name": "剑决之前", "map": "少林寺", "source": "wiki",
            "requires": [{"t": "PreQuest", "id": 20330, "num": 4}]},
    21010: {"name": "鱼龙混杂", "map": "少林寺", "source": "wiki",
            "requires": [{"t": "PreQuest", "id": 21000, "num": 4}]},
    21250: {"name": "剑上少林", "map": "少林寺", "source": "wiki",
            "requires": [{"t": "PreQuest", "id": 21050, "num": 4},
                         {"t": "PreQuest", "id": 21010, "num": 4}]},
    21255: {"name": "拜访殷无矜", "map": "阎浮镇", "source": "wiki",
            "requires": [{"t": "PreQuest", "id": 21250, "num": 4},
                         {"t": "InTeam", "id": 8001, "label": "冷鹰"}]},
    21280: {"name": "调查赤鹰", "map": "少林寺", "source": "wiki",
            "requires": [{"t": "PreQuest", "id": 21255, "num": 4}]},
    23000: {"name": "五逆浊世", "map": "少林寺", "source": "wiki",
            "requires": [{"t": "PreQuest", "id": 22170, "num": 4}]},
    23100: {"name": "天机玄剑", "map": "天剑宗", "source": "wiki",
            "requires": [{"t": "PreQuest", "id": 23000, "num": 4}]},
    23230: {"name": "五仙圣女", "map": "阎浮镇", "source": "wiki",
            "requires": [{"t": "PreQuest", "id": 22100, "num": 4}]},
    30810: {"name": "瑶姬邀约", "map": "峋谷关", "source": "wiki",
            "requires": [{"t": "PreQuest", "id": 20340, "num": 1, "label": "玄火神丹线推进到「回报清虚」阶段"},
                         {"t": "NoQuest", "id": 20340, "num": 4},
                         {"t": "NoQuest", "id": 30810, "num": 4}],
            "note": "玄火神丹线将军府阶段（20340 回报清虚）进行中，瑶姬在峋谷关客栈等你；到客栈触发，回武当对话清虚"},
}


def add_manual(rid, name, map_name, requires, source="wiki", child=0):
    MANUAL[rid] = {"name": name, "map": map_name, "source": source,
                   "child": child, "requires": requires}


def pre(qid, num=4):
    return {"t": "PreQuest", "id": qid, "num": num}


# 洛村民以食为天：四个可重复接取子步骤共用同一前置与接取人（王钧）。
for _rid in (11335, 11338, 11339, 11344):
    MANUAL[_rid] = {
        "name": "民以食为天", "map": "洛村", "source": "chain",
        "child": _rid, "giver": "王钧",
        "note": "完成谋生之道(11314)后找洛村王钧接取；可重复，每次随机做一道菜（酥骨鱼/二陈汤/火腿/碧涧羹）",
        "requires": [pre(11314)],
    }


# --- 紧急任务 / 姑苏灯会 ---
add_manual(5231, "【紧急任务】清河村疑云", "武当派",
           [{"t": "Always", "id": 0, "num": 0}])
# 姑苏灯会（姑苏夜市，主线 5401-5410 期间）：
# 花灯小贩主线猜谜（5406 完成）后开放夜市自由活动，5410 结束时关闭窗口。
# 原先误写为 PreQuest 5410#4（实际 5410 是灯会结束步骤），会导致夜市已开时全部误判未达。
_NIGHT_MARKET_REQ = [pre(5406), {"t": "NoQuest", "id": 5410, "num": 4}]
for _rid, _nm in (
    (11427, "【姑苏灯会】百味馄饨"),
    (11431, "【姑苏灯会】茶摊说书"),
    (11441, "【姑苏灯会】霓裳羽衣"),
    (11447, "【姑苏灯会】街头卖艺"),
    (11461, "【支线】姑苏灯会"),
):
    add_manual(_rid, _nm, "姑苏夜市", [dict(c) for c in _NIGHT_MARKET_REQ],
               source="game")

# --- 门派日常 ---
# 门派日常为重复日常，实际是否开放由游戏内 NPC 轮换/刷新状态控制，
# 没有 RequestNPCIds 也没有可安全核验的静态条件；为避免误报「可接」，
# 不添加推测规则（其进行中状态仍由运行时任务根自动展示）。
# 仅保留可由游戏 CanRequest 直接判定的 3 条对话型门派日常。

# --- 碧海仙踪 DLC chain & island guide tasks ---
add_manual(28220, "【碧海仙踪】仙猿山", "仙猿山",
           [pre(28200, 1), {"t": "NoQuest", "id": 28200, "num": 4}])  # 东海仙踪链内，完成后关闭
add_manual(28400, "【碧海仙踪】灵龟岛", "灵龟岛",
           [pre(28200, 1), {"t": "NoQuest", "id": 28200, "num": 4}])  # 与仙猿山并行的仙踪链内目标
# 暮霞双锦：海上事件（灵龟岛西南海域）触发；进入灵龟岛或先去暮霞岛拿衣服后即错过，
# 且完成后游戏会清理 28775 行、无法再靠 GetQuestStep 判断，故用 28790/28400 的完成状态收口。
# 解包 Quest_28776.uasset 明确引用 LV_YXD_P（游仙村），28781 才是“前往暮霞岛”，故归属游仙村。
add_manual(28775, "【碧海仙踪】暮霞双锦", "游仙村",
           [pre(28200, 1), {"t": "NoQuest", "id": 28200, "num": 4},
            {"t": "NoQuest", "id": 28790, "num": 4}, {"t": "NoQuest", "id": 28400, "num": 4}])
add_manual(28900, "【碧海仙踪】百年传承", "游仙村", [pre(28200, 4)])  # 东海仙踪主线收尾，不依赖可错过的暮霞双锦
add_manual(32680, "【碧海仙踪】明珠无瑕", "游仙村",
           [pre(28200, 1), {"t": "NoQuest", "id": 28200, "num": 4}])  # 游仙村鲁凯对话触发，早于灵龟岛
add_manual(32700, "【碧海仙踪】钓鱼之王", "蟹岛", [pre(28200, 1)])
for _rid, _nm in (
    (32750, "芭蕉扇"), (32755, "莲花裳"), (32760, "火龙剑"),
    (32765, "紫竹篮"), (32770, "玄铁拐杖"), (32775, "无底葫芦"),
    (32780, "白玉圭"), (32785, "凤凰衫"),
):
    add_manual(_rid, "【碧海仙踪】蓬莱遗珍- " + _nm, "雾岛", [pre(28200)])
add_manual(28790, "暮霞岛", "暮霞岛", [pre(28200, 1)])
add_manual(28800, "凌波仙子手札下册", "暮霞岛", [pre(28200, 1)])  # 暮霞岛草庐宝箱（wiki）
add_manual(28810, "蟹岛", "蟹岛", [pre(28200, 1)])
add_manual(28820, "霹雳岛", "霹雳岛", [pre(28200, 1)])
add_manual(28830, "霓光岛", "霓光岛", [pre(28200, 1)])


# ---- New data-driven builder body (appended after legacy MANUAL block) ----

# Self-step map-trigger rules: the trigger box only checks its own entry step
# (NoQuest step#0), while the game's quest acceptance actually starts earlier via
# another side quest's dialogue. Add that verified game-quest gate to the same AND group.
AUTO_TRIGGER_GATES = {
    # 12625 玉容皓皓: 丐帮之法(12375)接取后，离开丐帮总舵由 JHTriggerBox12626 触发；
    # 未接丐帮之法前不能显示可接（12626 入口步骤在根任务尚未激活时不可触发）。
    12625: [{"t": "PreQuest", "id": 12375, "num": 1},
            {"t": "NoQuest", "id": 12375, "num": 4}],
}

SUPPORTED = {"PreQuest", "NoQuest", "Friendliness", "InTeam", "TeamMember", "Item", "Always"}

# Auto-generated rules whose trigger chain has no map directory but the quest's map is
# explicit in quest text / verified mapdata names.
AUTO_MAP_OVERRIDE = {
    11335: "洛村", 11338: "洛村", 11339: "洛村", 11344: "洛村",
    11461: "姑苏城",
    16300: "霹雳门",
    20012: "武当派",
    20030: "天剑宗",
    25000: "天山",
    29000: "蜃楼岛",  # 世界地图海域触发；后续步骤资产在蜃楼岛/幻林
    29500: "姑苏城",
}

# 可重复任务的共享子步骤：自动链会把它们合并成只显示一个入口；
# 这里强制保留 4 个独立入口，便于运行时可重复过滤与王钧接取人展示。
FORCE_MANUAL_CHAIN = {11335, 11338, 11339, 11344, 17180, 20330}

EXCLUDED = {
    11942: "空根：没有任何子步骤；同名步骤 11943 属于 11939→11940 链，链式 FinishedActions 指向 11942 不可信",
    16500: "世界地图遇伏事件：条件为其它支线「飞蝎使」进行中的步骤 16091#1（非完成前置），动作是 JumpStep 16501#4（完成占位步），不属于可接",
}

NOQUEST_ONLY_ALLOW = {
    12395: "昏鸦：进青萝山即遇，无完成前置；品剑大会 5424 开始前有效",
    11370: "破庙老猿：剑法精通≥100(属性门槛)且见步微月/碧海仙踪前有效；无支线完成前置",
}

PREQ_WINDOW_CROSS_CLOSE = {
    12200: (5750, "绝响难求：仅在名剑探病(5700)及叛徒(5749)后、晋升传功弟子(5750)开始前触发；NoQuest 5750#0 关闭"),
}

PREQ_OPEN_PERMANENT = {
    11606: "毒蝎夺命：5231【清河村疑云】开启后清河村铁蛋后续，攻略未标时限",
    16000: "异种金蝎：5700【名剑探病】开启后姑苏神医/铁蛋线延续，攻略未标时限",
    17008: "古卷帛书：5860【南疆之行】开启后幽云泽渡口，攻略未标时限",
    28790: "碧海仙踪·暮霞岛：28200【东海仙踪】开启后群岛开放；蓬莱遗珍需 28200#4 才开",
    28800: "碧海仙踪·凌波仙子手札下册：28200 开启后群岛探索/收集项",
    28810: "碧海仙踪·碧海仙踪·蟹岛：28200 开启后群岛探索项",
    28820: "碧海仙踪·霹雳岛：28200 开启后群岛探索项",
    28830: "碧海仙踪·霓光岛：28200 开启后群岛探索项",
    32700: "碧海仙踪·钓鱼之王：28200 开启后蟹岛孤海钓叟探索项",
}

TASK_TAGS = ("支线", "碧海仙踪", "姑苏灯会", "门派日常", "紧急任务")


def task_tag(name):
    m = re.match(r"^【([^】]+)】", name or "")
    return m.group(1) if m else ""


def is_task_root(row):
    n = (row.get("name") or "").strip()
    if not n:
        return False
    t = task_tag(n)
    if t in TASK_TAGS:
        return len(re.sub(r"^【[^】]+】", "", n).strip()) > 0
    return t == ""


def display_name(name):
    name = name or ""
    if name.startswith("【支线】"):
        return name[len("【支线】"):]
    return name


def load_map_names():
    p = BASE / "mapnames.json"
    if p.exists():
        try:
            return json.loads(p.read_text(encoding="utf-8"))
        except Exception:
            pass
    return {}


def map_dir_to_name(path, mapnames):
    d = path.rsplit("/", 1)[0] if "/" in path else path
    if d == "World":
        return "世界地图", "trigger"
    lv = DIR_LEVEL.get(d)
    if lv and mapnames.get(lv):
        return mapnames[lv], "trigger"
    seg = d.rsplit("/", 1)[-1]
    return seg, "trigger"


def norm_req(r):
    if "fields" in r and isinstance(r["fields"], dict):
        r = r["fields"]
    t = str(r.get("Type", "")).split("::")[-1]
    return {"t": t, "id": int(r.get("Id", 0)), "num": float(r.get("Num", 0) or 0)}


def descendants_of(kids, rid):
    out, stack = {rid}, [rid]
    while stack:
        x = stack.pop()
        for c in kids.get(x, []):
            if c not in out:
                out.add(c)
                stack.append(c)
    return out


def trigger_accept_reason(reqs, atype, anum, aid, rid, first_child_id, chain_ids):
    """Legacy strict semantics kept for regression unit tests (audit_event_rules.py)."""
    if atype != "JumpStep" or anum != 1.0:
        return "action %s#%g is not an accept/start action" % (atype, anum)
    if aid != rid and aid != first_child_id:
        return "JumpStep#1 target %d is not the root or its first child" % aid
    if not reqs:
        return "trigger has no condition"
    if any(r["id"] in chain_ids for r in reqs):
        return "condition references the root's own chain (guard)"
    if any(r["t"] != "PreQuest" or r["num"] < 4 for r in reqs):
        return "condition is a guard/window (only PreQuest#4 unlocks)"
    return None


def trigger_data_reason(reqs, atype, anum, aid, rid, first_child_id, chain_ids, direct_kids=None):
    """Data-driven trigger-box evidence: any JumpStep that starts/completes the root or a
    direct child step, with machine-readable requirements that do not reference the root's
    own chain. Requirements may include PreQuest/NoQuest/Friendliness/TeamMember/Item."""
    if atype != "JumpStep":
        return "action %s is not JumpStep" % atype
    if anum not in (1.0, 4.0):
        return "JumpStep#%g is not a start/complete entry action" % anum
    targets = set(direct_kids) if direct_kids is not None else {first_child_id}
    if aid != rid and aid not in targets:
        return "target %d is not the root or a direct child step" % aid
    if anum == 4.0 and aid == rid:
        return "JumpStep#4 completes the root itself"
    if not reqs:
        return "trigger has no machine-readable condition"
    if any(r["id"] in chain_ids for r in reqs):
        # Map-trigger auto-start events (e.g. 12625 玉容皓皓): the trigger box itself
        # is placed at the map exit and only guards on "this entry step not completed"
        # (NoQuest step#0) then JumpStep step#4. That self-step guard is the whole
        # game condition, not a partial/guard-only condition to be discarded.
        self_step_start = (
            anum == 4.0 and aid != rid and aid in targets
            and len(reqs) == 1
            and reqs[0]["t"] == "NoQuest"
            and reqs[0]["id"] == aid
            and reqs[0]["num"] == 0
        )
        if not self_step_start:
            return "condition references the root's own chain (guard)"
        if rid in MANUAL:
            return "self-step trigger for a root with manual rule (manual stays authoritative)"
    bad = [r["t"] for r in reqs if r["t"] not in SUPPORTED]
    if bad:
        return "unsupported condition type(s): %s" % ",".join(sorted(set(bad)))
    for r in reqs:
        if r["t"] == "PreQuest" and r["num"] < 4:
            closed = any(x["t"] == "NoQuest" and x["id"] == r["id"] and x["num"] == 4 for x in reqs)
            if not closed:
                return "PreQuest#%g in-progress window without NoQuest#4 close" % r["num"]
    return None


def flatten_ras(s):
    """Yield RequirementActionSettings dicts from a trigger box field (tolerant of nesting)."""
    if isinstance(s, list):
        for x in s:
            if isinstance(x, dict):
                yield x
    elif isinstance(s, dict):
        if "Requirements" in s or "Actions" in s:
            yield s


def build(write=True):
    qfull = json.loads((BASE / "quest_full.json").read_text(encoding="utf-8"))
    qd = {str(int(k)): v for k, v in qfull.items()}
    triggers = json.loads(TRIGGERS.read_text(encoding="utf-8")) if TRIGGERS.exists() else []
    mapnames = load_map_names()

    talk_file = BASE / "talk_roots.json"
    if talk_file.exists():
        talk_roots = set(int(x) for x in json.loads(talk_file.read_text(encoding="utf-8")))
    else:
        qdata = (BASE / "questdata.lua").read_text(encoding="utf-8")
        talk_roots = set(int(m) for m in re.findall(r"root=(\d+)", qdata))

    roots = {int(k): v for k, v in qd.items()
             if v.get("owner") == 0 and is_task_root(v)}
    event_roots = {k: v for k, v in roots.items() if k not in talk_roots}

    kids_of = collections.defaultdict(list)
    for k, v in qd.items():
        ow = int(v.get("owner") or 0)
        if ow:
            kids_of[ow].append(int(k))
    for v in kids_of.values():
        v.sort()
    first_child = {r: ks[0] for r, ks in kids_of.items() if r and ks}
    chain = {rid: descendants_of(kids_of, rid) for rid in event_roots}

    def root_of_qid(qid):
        cur = int(qid)
        seen = set()
        while str(cur) in qd and cur not in seen:
            seen.add(cur)
            ow = int(qd[str(cur)].get("owner") or 0)
            if not ow:
                return cur
            cur = ow
        return cur

    auto = {}       # rid -> {conds:set, map:str, child:int, src:str}
    trigger_accepted = []
    trigger_rejects = []
    for x in triggers:
        props = x.get("props", {}) or {}
        for field in ("RequirementActionSettings", "出来条件和执行"):
            for s in flatten_ras(props.get(field)):
                reqs = [norm_req(r) for r in (s.get("Requirements") or [])
                        if isinstance(r, dict) and r.get("Type")]
                acts = [a for a in (s.get("Actions") or [])
                        if isinstance(a, dict) and a.get("Type")]
                for a0 in acts:
                    a = a0.get("fields", a0) if isinstance(a0.get("fields"), dict) else a0
                    try:
                        aid = int(a.get("Id"))
                    except (TypeError, ValueError):
                        continue
                    row = qd.get(str(aid))
                    if not row:
                        continue
                    ow = int(row.get("owner", 0))
                    rid = ow if ow in event_roots else (aid if aid in event_roots else None)
                    if not rid:
                        continue
                    atype = str(a.get("Type", "")).split("::")[-1]
                    try:
                        anum = float(a.get("Num", 0) or 0)
                    except (TypeError, ValueError):
                        anum = 0.0
                    why = trigger_data_reason(reqs, atype, anum, aid, rid,
                                               first_child.get(rid, 0), chain[rid],
                                               set(kids_of.get(rid, [])))
                    if why:
                        trigger_rejects.append((rid, x.get("map", ""), x.get("actor", ""),
                                                "%s#%g -> %d" % (atype, anum, aid), why))
                        continue
                    cond = tuple(sorted((r["t"], r["id"], r["num"]) for r in reqs))
                    mname, _src = map_dir_to_name(x.get("map", ""), mapnames)
                    if mname == "世界地图":
                        mname = ""
                    m = MANUAL.get(rid)
                    if not mname and m:
                        mname = m.get("map", "")
                    self_step_start = (
                        anum == 4.0 and aid != rid and len(reqs) == 1
                        and reqs[0]["t"] == "NoQuest" and reqs[0]["id"] == aid
                        and reqs[0]["num"] == 0
                    )
                    if self_step_start:
                        # Trigger placed at the map exit: stepping on it starts/completes the
                        # entry step; it is the sole entry condition for this root. Later-step
                        # triggers in the same map (e.g. 12637 friendliness guard) are NOT
                        # alternative unlock conditions and must not be OR'ed into availability.
                        gate = tuple(sorted(
                            (g["t"], int(g["id"]), float(g.get("num", 0)))
                            for g in AUTO_TRIGGER_GATES.get(rid, [])))
                        auto[rid] = {"conds": {tuple(sorted(set(cond) | set(gate)))},
                                     "map": mname, "child": aid,
                                     "src": "trigger", "self_start": True}
                    else:
                        if auto.get(rid, {}).get("self_start"):
                            continue
                        auto.setdefault(rid, {"conds": set(), "map": mname, "child": aid, "src": "trigger"})
                        auto[rid]["conds"].add(cond)
                        auto[rid]["child"] = aid
                        if not auto[rid]["map"]:
                            auto[rid]["map"] = mname
                    trigger_accepted.append((rid, x.get("actor", ""), mname or "-",
                                             field, "%s#%g->%d" % (atype, anum, aid)))

    # NPCs.uexp ReqAndActOnFriendlinessChanged: friendliness-gated JumpStep entries.
    npc_table = BASE / "npc_table.json"
    friend_accepted = []
    if npc_table.exists():
        npcs = json.loads(npc_table.read_text(encoding="utf-8"))

        def walk_ra(o):
            if isinstance(o, dict):
                if isinstance(o.get("Actions"), list) and isinstance(o.get("Requirements"), list):
                    yield o
                for v in o.values():
                    yield from walk_ra(v)
            elif isinstance(o, list):
                for v in o:
                    yield from walk_ra(v)

        for nk, nv in npcs.items():
            for ras in walk_ra(nv.get("ReqAndActOnFriendlinessChanged") or []):
                reqs = [norm_req(r) for r in ras.get("Requirements") or []
                        if isinstance(r, dict) and (
                            r.get("Type") or (isinstance(r.get("fields"), dict) and r["fields"].get("Type")))]
                if not reqs:
                    continue
                for a0 in ras.get("Actions") or []:
                    if not isinstance(a0, dict):
                        continue
                    a = a0.get("fields", a0) if isinstance(a0.get("fields"), dict) else a0
                    try:
                        aid = int(a.get("Id"))
                    except (TypeError, ValueError):
                        continue
                    row = qd.get(str(aid))
                    if not row:
                        continue
                    ow = int(row.get("owner", 0))
                    rid = ow if ow in event_roots else (aid if aid in event_roots else None)
                    if not rid or rid in EXCLUDED:
                        continue
                    atype = str(a.get("Type", "")).split("::")[-1]
                    if atype != "JumpStep":
                        continue
                    if aid not in chain.get(rid, {rid}):
                        continue
                    if any(r["id"] in chain[rid] for r in reqs):
                        continue
                    if any(r["t"] not in SUPPORTED for r in reqs):
                        continue
                    cond = tuple(sorted((r["t"], r["id"], r["num"]) for r in reqs))
                    m = MANUAL.get(rid) or {}
                    auto.setdefault(rid, {"conds": set(), "map": m.get("map", ""),
                                          "child": aid, "src": "friend"})
                    auto[rid]["conds"].add(cond)
                    auto[rid]["child"] = aid
                    if not auto[rid]["map"]:
                        auto[rid]["map"] = m.get("map", "")
                    friend_accepted.append((rid, nv.get("Name") or nk, aid, cond))

    # Chain actions from the game's Quests table:
    #   FinishedActions JumpStep/CQuestStep <child>#1  -> root starts when source step finishes
    #   FinishedActions RQuest <root>#0                 -> request/start root directly
    # This supersedes the hand-written quest_action_rules.json for all discoverable roots.
    action_chain = collections.defaultdict(set)
    for src_s, row in qd.items():
        try:
            src = int(src_s)
        except ValueError:
            continue
        for act in row.get("finished_actions") or []:
            if not isinstance(act, dict):
                continue
            atype = str(act.get("type", "")).split("::")[-1]
            try:
                aid = int(act.get("id", 0) or 0)
                anum = float(act.get("num", 0) or 0)
            except (TypeError, ValueError):
                continue
            if str(aid) not in qd:
                continue
            tr = root_of_qid(aid)
            if tr not in event_roots or tr == root_of_qid(src):
                continue
            if atype in ("JumpStep", "CQuestStep"):
                if anum != 1.0:
                    continue
                if aid != tr and aid not in kids_of.get(tr, []):
                    continue
            elif atype == "RQuest":
                if anum != 0.0 or aid != tr:
                    continue
            else:
                continue
            action_chain[tr].add(src)

    chain_accepted = []
    chain_rules = {}
    action_file = BASE / "quest_action_rules.json"
    if action_file.exists():
        try:
            chain_rules = json.loads(action_file.read_text(encoding="utf-8"))
        except Exception:
            chain_rules = {}
    chain_rejects = []
    deps = {}
    for r, m in MANUAL.items():
        d = set()
        for c in m.get("requires", []):
            if c.get("t") == "PreQuest":
                rr = root_of_qid(c["id"])
                if rr != r:
                    d.add(rr)
        deps[r] = d
    for r, a in auto.items():
        d = deps.setdefault(r, set())
        for cond in a["conds"]:
            for t, i, n in cond:
                if t == "PreQuest":
                    rr = root_of_qid(i)
                    if rr != r:
                        d.add(rr)

    def would_cycle(rid, srcroot):
        if rid == srcroot:
            return True
        stack = [srcroot]
        seen = set()
        while stack:
            u = stack.pop()
            if u == rid:
                return True
            if u in seen:
                continue
            seen.add(u)
            stack.extend(deps.get(u, ()))
        return False

    # First: legacy/manual chain entries (kept for RQuest/other non-anchor cases not auto-found).
    legacy_only_rules = {}
    for rid_s, srcs in chain_rules.items():
        rid = int(rid_s)
        if rid in action_chain:
            continue
        if rid not in event_roots:
            chain_rejects.append((rid, "not an event root"))
            continue
        if rid in auto:
            continue
        if not kids_of.get(rid):
            chain_rejects.append((rid, "empty root: no child steps"))
            continue
        legacy_only_rules[rid] = srcs

    all_chain_sources = {rid: set(srcs) for rid, srcs in action_chain.items()}
    for rid, srcs in legacy_only_rules.items():
        all_chain_sources[rid] = set(srcs)

    for rid, srcs in sorted(all_chain_sources.items()):
        is_action_chain = rid in action_chain
        if is_action_chain and (rid in MANUAL or rid not in auto):
            # Quests-table FinishedActions start links are direct game evidence; they
            # supersede an earlier partial trigger candidate on the same manual root.
            auto[rid] = {"conds": set(), "map": "", "child": 0, "src": "chain"}
        elif rid in auto:
            continue
        else:
            auto[rid] = {"conds": set(), "map": "", "child": 0, "src": "chain"}
        if not kids_of.get(rid):
            chain_rejects.append((rid, "empty root: no child steps"))
            continue
        for src in sorted(srcs):
            src = int(src)
            if str(src) not in qd:
                chain_rejects.append((rid, "source step %s missing" % src))
                continue
            srcroot = root_of_qid(src)
            if would_cycle(rid, srcroot):
                chain_rejects.append((rid, "chain source %s (%d) would create dependency cycle" % (src, srcroot)))
                continue
            cond = (("PreQuest", src, 4.0),)
            auto[rid]["conds"].add(cond)
            deps.setdefault(rid, set()).add(srcroot)
            chain_accepted.append((rid, src, "finished_actions_start"))

    for rid in list(auto):
        if auto[rid].get("src") == "chain" and not auto[rid].get("conds"):
            del auto[rid]

    # Merge policy: game trigger boxes are often guard/partial conditions (e.g. 莲心湖
    # 12570 only has NoQuest 5508#0 in the trigger box, while the real unlock also needs
    # PreQuest 12540#4). Therefore an existing audited MANUAL rule stays authoritative;
    # auto rules are only emitted for roots that have no manual rule at all.
    def auto_cond_implies(c, m):
        """True when one game-derived condition is at least as strict as a manual condition."""
        t, i, n = c
        mt, mi, mn = m["t"], int(m["id"]), float(m.get("num", 0))
        if mt == "Always":
            return True
        if t == "PreQuest" and n >= 4:
            if mt == "PreQuest" and mi == i:
                return mn >= 4 or mn <= n
        if t == mt and i == mi:
            if t == "NoQuest":
                return n == mn
            if t == "Friendliness":
                return n >= mn
            if t == "InTeam":
                return True
        return False

    def _merge_manual_auto(mreqs, auto_cond):
        """Merge an audited manual condition list with one game-chain condition.

        FinishedActions only proves "this step starts that child", not that the
        manual rule's extra windows/companion gates are obsolete.  Keep them and
        only drop a manual condition when the game condition directly contradicts
        it (e.g. manual NoQuest X#4 vs game PreQuest X#4).
        """
        out = [dict(r) for r in mreqs]
        autos = [dict(t=t, id=int(i), num=float(n)) for (t, i, n) in auto_cond]
        for ar in autos:
            t, i, n = ar["t"], ar["id"], ar["num"]
            kept = []
            for r in out:
                rt, ri, rn = r["t"], int(r["id"]), float(r.get("num", 0))
                if ri == i:
                    if t == "PreQuest" and n >= 4:
                        if rt == "NoQuest":
                            continue
                        if rt == "PreQuest":
                            if rn <= n:
                                continue
                    elif t == "NoQuest":
                        if rt == "PreQuest" and rn >= n:
                            continue
                    elif t == "Friendliness":
                        if rt == "Friendliness":
                            if rn <= n:
                                continue
                    elif t in ("InTeam", "TeamMember"):
                        if rt in ("InTeam", "TeamMember"):
                            if (rn != 0) != (n != 0):
                                continue  # game condition wins on direct conflict
                            continue     # same membership requirement
                kept.append(r)
            out = kept
            if not any(x["t"] == t and int(x["id"]) == i and float(x.get("num", 0)) == n for x in out):
                out.append(ar)
        if any(x["t"] != "Always" for x in out):
            out = [x for x in out if x["t"] != "Always"]
        return out

    game_chain_roots = {rid for rid in action_chain
                        if auto.get(rid, {}).get("src") == "chain"}
    manual_overrides_auto = []
    auto_upgraded = []
    game_chain_overrides = []
    game_chain_merged = []
    rule_table = []
    for rid in sorted(set(auto) | set(MANUAL)):
        if rid in EXCLUDED:
            continue
        m = MANUAL.get(rid)
        force_manual = rid in FORCE_MANUAL_CHAIN
        use_auto = rid not in MANUAL
        if m is not None and rid in game_chain_roots and rid in auto and not force_manual:
            if not m.get("alternates"):
                merged_alts = [_merge_manual_auto(m.get("requires", []), cond)
                               for cond in sorted(auto[rid]["conds"])]
                if len(merged_alts) == 1:
                    m = dict(m)
                    m["requires"] = merged_alts[0]
                else:
                    m = dict(m)
                    m["requires"] = []
                    m["alternates"] = merged_alts
            game_chain_merged.append((rid, display_name(roots.get(rid, {}).get("name", "")),
                                      MANUAL[rid].get("requires", []), [
                                          dict(t=t, id=i, num=n)
                                          for t, i, n in sorted(next(iter(auto[rid]["conds"])))]))
        elif m is not None and rid in auto and not force_manual:
            mr = m.get("requires", [])
            if any(all(auto_cond_implies(c, need) for need in mr)
                   for cond in auto[rid]["conds"] for c in cond):
                use_auto = True
                auto_upgraded.append((rid, display_name(roots.get(rid, {}).get("name", "")),
                                      mr, [dict(t=t, id=i, num=n)
                                           for t, i, n in sorted(next(iter(auto[rid]["conds"])))]))
        if m is not None and not use_auto:
            if rid in auto:
                a = auto[rid]
                manual_overrides_auto.append((
                    rid, display_name(roots.get(rid, {}).get("name", "")),
                    m.get("requires", []),
                    [dict(t=t, id=i, num=n) for t, i, n in sorted(next(iter(a["conds"])))]))
            rule_table.append({
                "id": rid, "kind": "manual",
                "name": m.get("name") or display_name(roots.get(rid, {}).get("name", "")),
                "map": m["map"], "source": m.get("source", "desc"),
                "child": int(m.get("child", 0)),
                "requires": [dict(r) for r in m.get("requires", [])],
                "alternates": [[dict(r) for r in alt] for alt in m["alternates"]] if m.get("alternates") else None,
                "giver": m.get("giver", ""),
                "note": m.get("note", ""),
                "auto_candidate": auto.get(rid),
            })
        else:
            a = auto[rid]
            alts = []
            for cond in sorted(a["conds"]):
                alts.append([dict(t=t, id=i, num=n) for (t, i, n) in cond])
            mp = (m["map"] if m is not None else AUTO_MAP_OVERRIDE.get(rid, a["map"] or ""))
            nm = (m.get("name") if m is not None else display_name(roots.get(rid, {}).get("name", "")))
            ch = int((m.get("child") if m is not None else a["child"]) or 0)
            rule_table.append({
                "id": rid, "kind": "auto-" + a["src"],
                "name": nm,
                "map": mp, "source": a["src"],
                "child": ch,
                "alternates": alts,
                # Keep note empty: main.lua renders the player-facing acquire text
                # from the conditions/map; debug strings must not leak into the UI.
                "note": "",
            })
    superseded = manual_overrides_auto

    # Lua serialization
    lua = ["-- Auto-generated by build_event_rules.py; do not edit by hand.",
           "-- Generic event side-quest rules (game parameters first: map trigger boxes,",
           "-- NPC friendliness triggers, FinishedActions chain; MANUAL only as fallback).",
           "return {"]
    for rr in rule_table:
        rid = rr["id"]
        lua.append("  [%d] = {" % rid)
        lua.append('    name = "%s", map = "%s", source = "%s", child = %d,' % (
            rr["name"].replace('"', '\\"'), rr["map"], rr["source"], rr["child"]))
        if rr.get("giver"):
            lua.append('    giver = "%s",' % rr["giver"].replace('"', '\\"'))
        if rr.get("note"):
            lua.append('    note = "%s",' % rr["note"].replace('"', '\\"'))
        if rr.get("kind") == "manual":
            if rr.get("alternates"):
                lua.append("    alternates = {")
                for alt in rr["alternates"]:
                    items = ", ".join('{t="%s", id=%d, num=%s}' % (c["t"], c["id"], c.get("num", 4)) for c in alt)
                    lua.append("      {%s}," % items)
                lua.append("    },")
            else:
                lua.append("    requires = {")
                for r in rr["requires"]:
                    lab = r.get("label")
                    if lab:
                        lua.append('      {t="%s", id=%d, num=%s, label="%s"},' % (
                            r["t"], r["id"], r.get("num", 4), lab.replace('"', '\\"')))
                    else:
                        lua.append('      {t="%s", id=%d, num=%s},' % (r["t"], r["id"], r.get("num", 4)))
                lua.append("    },")
        else:
            lua.append("    alternates = {")
            for alt in rr.get("alternates", []):
                items = ", ".join('{t="%s", id=%d, num=%s}' % (c["t"], c["id"], c.get("num", 4))
                                  for c in alt)
                lua.append("      {%s}," % items)
            lua.append("    },")
        lua.append("  },")
    lua.append("}")

    # Validation
    known_maps = set(v.strip() for v in mapnames.values() if v and v.strip())
    qm_maps = {}
    mapdata_file = BASE / "mapdata.lua"
    if mapdata_file.exists():
        md = mapdata_file.read_text(encoding="utf-8")
        part = md[md.find("questMaps"):md.find("npcNames")]
        for qid_s, body in re.findall(r"\[(\d+)\]\s*=\s*\{([^}]*)\}", part):
            qm_maps[int(qid_s)] = re.findall(r'"([^"]+)"', body)
        md_maps = md[md.find("maps = {"):md.find("questMaps")]
        level_name = {k.strip('"'): v.strip() for k, v in
                      re.findall(r'\["?([A-Za-z0-9_]+)"?\]\s*=\s*"([^"]+)"', md_maps)}
        known_maps |= set(v for v in level_name.values() if v)
    else:
        level_name = mapnames

    errors, warnings = [], []
    # Dependency graph must stay acyclic; a cycle makes tasks permanently unreachable.
    graph = {}
    for rr in rule_table:
        conds = rr.get("requires") or [c for alt in rr.get("alternates", []) for c in alt]
        ds = set()
        for c in conds:
            if c.get("t") == "PreQuest":
                rroot = root_of_qid(c["id"])
                if rroot != rr["id"]:
                    ds.add(rroot)
        graph[rr["id"]] = ds
    state, reported_cycles = {}, set()

    def walk_cycle(u, stack):
        state[u] = 1
        stack.append(u)
        for v in graph.get(u, ()):
            if state.get(v) == 1:
                cyc = tuple(stack[stack.index(v):] + [v])
                key = frozenset(cyc)
                if key not in reported_cycles:
                    reported_cycles.add(key)
                    errors.append("dependency cycle: " + " -> ".join(str(x) for x in cyc))
            elif state.get(v, 0) == 0 and v in graph:
                walk_cycle(v, stack)
        stack.pop()
        state[u] = 2

    for rid in graph:
        if state.get(rid, 0) == 0:
            walk_cycle(rid, [])

    for rr in rule_table:
        rid, mp = rr["id"], (rr.get("map") or "").strip()
        conds = rr.get("requires") or [c for alt in rr.get("alternates", []) for c in alt]
        if not conds:
            errors.append("%d %s: empty condition" % (rid, rr["name"]))
        for c in conds:
            t = c.get("t")
            if t not in SUPPORTED:
                errors.append("%d %s: unsupported condition type %r" % (rid, rr["name"], t))
            if t in ("PreQuest", "NoQuest") and str(int(c["id"])) not in qd:
                errors.append("%d %s: condition %s id %s not in quest_full" % (rid, rr["name"], t, c["id"]))
            if t == "PreQuest" and float(c.get("num", 4)) < 4:
                closed = any(x.get("t") == "NoQuest" and int(x["id"]) == int(c["id"])
                             and float(x.get("num", 0)) == 4 for x in conds)
                if not closed and rid not in PREQ_OPEN_PERMANENT and rid not in PREQ_WINDOW_CROSS_CLOSE:
                    errors.append("%d %s: PreQuest %s#%s started without close" % (rid, rr["name"], c["id"], c.get("num")))
        if rr["kind"] == "manual":
            if not mp:
                errors.append("%d %s: manual rule empty map" % (rid, rr["name"]))
            elif mp not in known_maps:
                errors.append("%d %s: unknown map %r" % (rid, rr["name"], mp))
            if conds and all(c.get("t") == "NoQuest" for c in conds) and rid not in NOQUEST_ONLY_ALLOW:
                errors.append("%d %s: manual NoQuest-only rule not whitelisted" % (rid, rr["name"]))
            note = rr.get("note") or ""
            if any(k in note for k in ("前有效", "前可触发", "限时", "窗口")) and not any(c.get("t") == "NoQuest" for c in conds):
                errors.append("%d %s: windowed manual note without NoQuest close" % (rid, rr["name"]))
        else:
            if rr["kind"] == "auto-trigger" and rr.get("child", 0):
                if rr["child"] not in chain[rid]:
                    errors.append("%d: auto-trigger child %d not in root chain" % (rid, rr["child"]))
            if mp and mp not in known_maps and mp != "世界地图":
                errors.append("%d %s: unknown auto map %r" % (rid, rr["name"], mp))
        if mp and rid in qm_maps:
            cn = [level_name.get(c, c) for c in qm_maps[rid]]
            if mp not in cn:
                warnings.append("map differs %d %s: rule=%s questMaps=%s" % (rid, rr["name"], mp, ",".join(cn)))
        if mp and rid not in AUTO_MAP_OVERRIDE:
            texts = [(qd.get(str(rid)) or {}).get("desc") or ""]
            texts += [v.get("desc") or "" for k, v in qd.items() if int(v.get("owner") or 0) == rid]
            for ds in texts:
                for mm in re.findall(r"【([^】]{1,8})】", ds):
                    if mm in known_maps and mm != mp:
                        warnings.append("desc-map differs %d %s: rule=%s desc 【%s】" % (rid, rr["name"], mp, mm))

    report = {
        "rules": rule_table, "errors": errors, "warnings": warnings,
        "trigger_accepted": trigger_accepted, "trigger_rejected": trigger_rejects,
        "friend_accepted": friend_accepted, "chain_accepted": chain_accepted,
        "chain_rejected": chain_rejects,
        "superseded": superseded, "auto_upgraded": auto_upgraded,
        "game_chain_overrides": game_chain_overrides,
        "game_chain_merged": game_chain_merged,
    }
    if errors:
        print("VALIDATION ERRORS:", len(errors))
        for e in errors[:40]:
            print("  ", e)
        print("build aborted; event_rules.lua NOT written")
        return report
    if warnings:
        print("validation warnings:", len(warnings))
        for w in warnings[:20]:
            print("  ", w)

    if write:
        OUT.write_text("\n".join(lua) + "\n", encoding="utf-8")

    all_ids = {rr["id"] for rr in rule_table}
    untracked = sorted(
        rid for rid in (set(event_roots) - all_ids)
        if rid not in EXCLUDED
        and not ((qd.get(str(rid), {}).get("req_npc") or qd.get(str(rid), {}).get("req")))
    )  # roots with root-level RequestNPCIds/RequestRequirements are handled as talk entries at runtime
    audit = ["# Event side-quest rule coverage audit (auto-generated)",
             "rules=%d (auto=%d manual=%d) event_roots=%d untracked=%d" % (
                 len(rule_table), sum(1 for r in rule_table if r["kind"].startswith("auto")),
                 sum(1 for r in rule_table if r["kind"] == "manual"), len(event_roots), len(untracked)),
             "auto_trigger_accepted=%d auto_friend_accepted=%d manual_superseded=%d auto_upgraded_manual=%d" % (
                 len(trigger_accepted), len(friend_accepted), len(superseded), len(auto_upgraded)),
             "",
             "## automatic rules (game parameters)",
             "id | kind | map | name | condition"]
    for rr in sorted(rule_table, key=lambda r: r["id"]):
        if rr["kind"].startswith("auto"):
            conds = rr.get("alternates", [])
            cs = " OR ".join(" + ".join("%s %s#%s" % (c["t"], c["id"], c.get("num", 4)) for c in alt)
                             for alt in conds)
            audit.append("%d | %s | %s | %s | %s" % (rr["id"], rr["kind"], rr["map"], rr["name"], cs))
    audit += ["", "## manual fallback rules (no machine-readable game condition found)",
              "id | map | name | condition"]
    for rr in sorted(rule_table, key=lambda r: r["id"]):
        if rr["kind"] == "manual":
            cs = " + ".join("%s %s#%s" % (c["t"], c["id"], c.get("num", 4)) for c in rr["requires"])
            audit.append("%d | %s | %s | %s" % (rr["id"], rr["map"], rr["name"], cs))
    audit += ["", "## manual rules upgraded to stricter/equal game-derived conditions",
              "id | name | old manual | new game condition"]
    for rid, nm, old, new in auto_upgraded:
        audit.append("%d | %s | %s | %s" % (
            rid, nm,
            " + ".join("%s %s#%s" % (c.get("t"), c.get("id"), c.get("num", 4)) for c in old),
            " + ".join("%s %s#%s" % (c.get("t"), c.get("id"), c.get("num", 4)) for c in new)))
    audit += ["", "## manual rules kept authoritative over partial/guard-only trigger data",
              "id | name | authoritative_manual_requires | trigger_candidate (not used as full rule)"]
    for rid, nm, old, new in superseded:
        audit.append("%d | %s | %s | %s" % (
            rid, nm, " + ".join("%s %s#%s" % (c.get("t"), c.get("id"), c.get("num", 4)) for c in old),
            " + ".join("%s %s#%s" % (c.get("t"), c.get("id"), c.get("num", 4)) for c in new)))
    audit += ["", "## untracked event roots",
              "id | name | desc"]
    for rid in untracked:
        rt = event_roots[rid]
        audit.append("%d | %s | %s" % (rid, display_name(rt.get("name") or ""),
                                      (rt.get("desc") or "").replace("|", "/")[:80]))
    (BASE / "event_rules_audit.txt").write_text("\n".join(audit) + "\n", encoding="utf-8")

    print("event roots:", len(event_roots), "rules:", len(rule_table),
          "auto:", sum(1 for r in rule_table if r["kind"].startswith("auto")),
          "manual:", sum(1 for r in rule_table if r["kind"] == "manual"),
          "untracked:", len(untracked))
    print("trigger accepted:", len(trigger_accepted), "rejected:", len(trigger_rejects),
          "friendliness accepted:", len(friend_accepted), "manual superseded:", len(superseded))
    print("by reason:", dict(collections.Counter(w[4] for w in trigger_rejects).most_common(6)))
    print("wrote", OUT, "and event_rules_audit.txt")
    return report


if __name__ == "__main__":
    rep = build()
    if rep["errors"]:
        raise SystemExit(1)