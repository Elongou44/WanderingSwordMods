# -*- coding: utf-8 -*-
"""逸剑风云决 · 上阵/入队角色武学查看 / 配装修改器

读取《逸剑风云决》存档，识别当前上阵角色（FightTeamInfos）以及所有已入队队友（TeamInfos），
按游戏内分类（普攻 / 二式 / 三式 / 绝式 / 轻功 / 心法）
显示已学武学与当前装配，并允许为每个分类的 4 个槽位自由选择武学；
导入方案后可勾选本次要配置的角色，确认后写入最新存档（写入前自动备份原文件）。

注意：普攻 / 二式 / 三式 / 绝式 的装配是「按武器系分别保存」的
（剑法、刀法、枪棍、拳掌·扇、暗器 各自一套 4 槽）；轻功 / 心法为全武器系共用一套 4 槽。
多武器角色（如主角）切换武器系只会改该系那 4 个槽位，不会动其他武器系。

用法：
  双击 exe（或 python team_skills.py）打开窗口；
  窗口右上角「应用最新本地方案」可一键读取同目录的「五人配装方案.json」并写入最新存档（写入前自动备份）；
  启动参数 --plan 方案.json 可在打开工具时直接导入指定方案（只载入选择，不写存档）；
  命令行：
    python team_skills.py --text [--save 存档路径]      显示已学武学与当前装配
    python team_skills.py --export-plan [文件]          导出当前装配方案 JSON（缺省打印到标准输出）
    python team_skills.py --apply-plan 方案.json [--write] [--save 存档路径]
                                                      校验/试运行方案；加 --write 才写入（默认写最新存档）
"""
import os
import sys
import json
import zlib
import struct
import glob
import time
import shutil
import subprocess

APP_NAME = "逸剑风云决 · 上阵武学配装器"
APP_VERSION = "1.0.0"
APP_AUTHOR = "elongou"
APP_TITLE = "%s v%s · 作者：%s" % (APP_NAME, APP_VERSION, APP_AUTHOR)
FREE_NOTICE = "免费分享 · 禁止倒卖"
CAT_ORDER = [(1, "普攻"), (2, "二式"), (3, "三式"), (4, "绝式"), (5, "轻功"), (6, "心法")]
CAT_LABEL = dict(CAT_ORDER)
CAT_BY_LABEL = {v: k for k, v in CAT_ORDER}
CAT_COLORS = {1: "#8a5a00", 2: "#1a6b3c", 3: "#0d5aa7", 4: "#a12323", 5: "#5b3fa0", 6: "#006466"}
ATTACK_LABELS = ["普攻", "二式", "三式", "绝式"]
SHARED_LABELS = ["轻功", "心法"]
WEAPON_FAMILIES = [(1, "剑法"), (2, "刀法"), (3, "枪棍"), (4, "拳掌·扇"), (5, "暗器")]
FAMILY_NAME = dict(WEAPON_FAMILIES)
NO_SKILL = "（不装配）"
DEFAULT_SAVE_GLOB = os.path.join(
    os.environ.get("LOCALAPPDATA", os.path.expanduser("~")),
    "Wandering_Sword", "Saved", "*", "SaveGames", "*.sav",
)
GAME_PROCESS_KEYWORDS = ("wandering", "yijian", "逸剑", "jh-win64-shipping")
LOCAL_PLAN_CANDIDATES = ("五人配装方案.json", "配装方案.json")


def app_dir():
    """工具所在目录（exe 同目录或源码目录）。"""
    if getattr(sys, "frozen", False):
        return os.path.dirname(os.path.abspath(sys.executable))
    return os.path.dirname(os.path.abspath(__file__))


def local_plan_path():
    """返回工具同目录下的本地方案文件；找不到返回 None。"""
    base = app_dir()
    for name in LOCAL_PLAN_CANDIDATES:
        p = os.path.join(base, name)
        if os.path.isfile(p):
            return p
    return None


def resource_path(name):
    """兼容 PyInstaller 打包后的资源路径。"""
    base = getattr(sys, "_MEIPASS", os.path.dirname(os.path.abspath(__file__)))
    return os.path.join(base, name)


def family_of(sid, cd):
    """普攻/二式/三式/绝式 按武学 ID 百位判断武器系；非攻击类返回 None。"""
    if cd not in (1, 2, 3, 4):
        return None
    f = sid // 100
    if f in FAMILY_NAME:
        return FAMILY_NAME[f]
    return None


# ---------------------------------------------------------------- 武学数据库
class SkillDB:
    def __init__(self, path=None):
        path = path or resource_path("data.json")
        with open(path, "r", encoding="utf-8") as f:
            d = json.load(f)
        self.skills = {int(k): (v[0], v[1]) for k, v in d["skills"].items()}
        self.npc = {int(k): v for k, v in d["npc"].items()}

    def skill(self, sid):
        return self.skills.get(sid, ("未知武学#%d" % sid, None))

    def npc_name(self, cid):
        return self.npc.get(cid, "角色#%d" % cid)


# ---------------------------------------------------------------- 存档读写
class _Reader:
    def __init__(self, b, p=0):
        self.b, self.p = b, p

    def i32(self):
        v = struct.unpack_from("<i", self.b, self.p)[0]
        self.p += 4
        return v

    def raw(self, n):
        v = self.b[self.p:self.p + n]
        self.p += n
        return v

    def fstr(self):
        n = self.i32()
        if n == 0:
            return ""
        if n > 0:
            s = self.raw(n)
            if s and s[-1] == 0:
                s = s[:-1]
            return s.decode("latin1", "replace")
        s = self.raw(-n * 2)
        if s[-2:] == b"\x00\x00":
            s = s[:-2]
        return s.decode("utf-16-le", "replace")

    def tag(self):
        name = self.fstr()
        if name == "None":
            return None
        typ = self.fstr()
        size = self.i32()
        self.i32()  # array index
        t = {"name": name, "type": typ, "size": size}
        if typ == "StructProperty":
            t["struct"] = self.fstr()
            self.raw(16)
        elif typ == "BoolProperty":
            self.raw(1)
        elif typ in ("ByteProperty", "EnumProperty"):
            t["enum"] = self.fstr()
        elif typ in ("ArrayProperty", "SetProperty"):
            t["inner"] = self.fstr()
        elif typ == "MapProperty":
            t["key"] = self.fstr()
            t["val"] = self.fstr()
        if self.b[self.p]:
            self.raw(17)
        else:
            self.raw(1)
        t["valpos"] = self.p
        return t


def list_saves():
    files = [p for p in glob.glob(DEFAULT_SAVE_GLOB) if not os.path.basename(p).lower().startswith("jhsaveconfig")]
    files.sort(key=lambda p: os.path.getmtime(p), reverse=True)
    return files


def _parse_bytes(b, path):
    # ---- 顶层属性 ----
    r = _Reader(b, 0)
    r.raw(4)                       # "GVAS"
    r.i32()                        # SaveGameFileVersion
    r.i32()                        # PackageFileVersion
    r.raw(2); r.raw(2); r.raw(2)   # EngineVersion u16 x3
    r.i32()                        # CustomVersionFormat (u32)
    r.fstr()                       # CustomVersion data
    r.i32()
    cnt = r.i32()                  # FName table count
    for _ in range(cnt):
        r.raw(16)
        r.i32()
    r.fstr()                       # SaveGameClassName
    r.raw(4)
    props = {}
    while True:
        t = r.tag()
        if t is None:
            break
        props[t["name"]] = t
        r.p = t["valpos"] + t["size"]
    top_end = r.p

    info = {"map_name": "", "team_ids": [], "fight_ids": [], "file_time": os.path.getmtime(path)}
    t = props.get("MapName")
    if t:
        info["map_name"] = _Reader(b, t["valpos"]).fstr()
    for key, out in (("TeamInfos", "team_ids"), ("FightTeamInfos", "fight_ids")):
        t = props.get(key)
        if t and t["type"] == "ArrayProperty":
            n = struct.unpack_from("<i", b, t["valpos"])[0]
            vals = list(struct.unpack_from("<%di" % n, b, t["valpos"] + 4))
            info[out] = vals if out == "fight_ids" else [v for v in vals if v]
    if "SaveGameTime" in props and props["SaveGameTime"]["type"] == "IntProperty":
        info["play_seconds"] = struct.unpack_from("<i", b, props["SaveGameTime"]["valpos"])[0]

    # ---- 自定义区：扫描 69 项属性块，每个块的前 12 字节是角色 ID ----
    blocks = []
    pat = b"\x45\x00\x00\x00\x01"
    i = top_end
    while True:
        i = b.find(pat, i)
        if i < 0 or i + 349 > len(b):
            break
        ok = True
        for k in range(1, 69):
            if b[i + 4 + k * 5] != k + 1:
                ok = False
                break
        if not ok:
            i += 1
            continue
        blocks.append(i)
        i += 1

    recs = []
    for bi in blocks:
        cid = struct.unpack_from("<i", b, bi - 12)[0]
        end = bi + 349
        n = struct.unpack_from("<i", b, end)[0]
        if not (0 <= n <= 500) or end + 4 + n * 20 > len(b):
            continue
        arr_off = end + 4
        ids = [struct.unpack_from("<5i", b, arr_off + j * 20)[0] for j in range(n)]
        recs.append({"cid": cid, "off": bi, "skill_ids": ids, "arr_off": arr_off, "n": n})
    # 主角：自定义区第一个属性块（技能数最多的大记录）
    player = max(recs, key=lambda x: len(x["skill_ids"])) if recs else None
    return info, recs, player


def load_save(path):
    """读取并解压 .sav，返回 dict(prefix, b, info, recs, player, path)。"""
    with open(path, "rb") as f:
        raw = f.read()
    if len(raw) < 16:
        raise ValueError("存档文件过短")
    prefix = raw[:4]
    try:
        b = zlib.decompress(raw[12:])
    except Exception:
        b = zlib.decompress(raw)
    info, recs, player = _parse_bytes(b, path)
    return {"path": path, "prefix": prefix, "b": b, "info": info, "recs": recs, "player": player}


def build_people(save, db, include_joined=True):
    """解析角色：上阵角色（FightTeamInfos）+ 已入队在队队友（TeamInfos）。
    每人按「武器系 × 攻击分类」与「共享轻功/心法」组织已学武学与 4 槽装配。"""
    info, b, recs, player = save["info"], save["b"], save["recs"], save["player"]
    byid = {}
    for rec in recs:
        c = byid.get(rec["cid"])
        if c is None or rec["n"] > c["n"]:
            byid[rec["cid"]] = rec

    fight_ids = list(info.get("fight_ids") or [0])
    if 0 not in fight_ids:
        fight_ids.insert(0, 0)
    order = list(fight_ids)
    fight_set = set(fight_ids)
    team_set = set(c for c in (info.get("team_ids") or []) if c)
    if include_joined:
        for cid in (info.get("team_ids") or []):
            if cid and cid not in order:
                order.append(cid)
    people = []
    for cid in order:
        if cid == 0:
            rec = player
            name = "主角"
        else:
            rec = byid.get(cid)
            name = db.npc_name(cid)
        active = (cid == 0) or (cid in fight_set)
        joined = active or (cid in team_set)
        if rec is None:
            people.append({"id": cid, "name": name, "missing": True, "total": 0,
                           "active": active, "joined": joined,
                           "entries": [], "cats": {}, "fam_entries": {}, "families": [],
                           "slotmap": {}, "other": [], "arr_off": None})
            continue
        entries = []
        cats = {k: [] for k, _ in CAT_ORDER}
        fam_entries = {}
        other = []
        for j in range(rec["n"]):
            sid, lv, od, ck, fl = struct.unpack_from("<5i", b, rec["arr_off"] + j * 20)
            sn, cd = db.skill(sid)
            fam = family_of(sid, cd)
            e = {"j": j, "sid": sid, "name": sn, "cd": cd, "fam": fam,
                 "level": lv, "order": od, "checked": ck, "flag": fl}
            entries.append(e)
            if cd in cats:
                cats[cd].append(e)
                if cd in (1, 2, 3, 4):
                    key = (fam or "其他", CAT_LABEL[cd])
                    fam_entries.setdefault(key, []).append(e)
                else:
                    fam_entries.setdefault(("", CAT_LABEL[cd]), []).append(e)
            else:
                other.append(e)
        for k in cats:
            cats[k].sort(key=lambda e: e["sid"])
        for key in fam_entries:
            fam_entries[key].sort(key=lambda e: e["sid"])

        families = [fn for fid, fn in WEAPON_FAMILIES
                    if any((fn, lab) in fam_entries for lab in ATTACK_LABELS)]
        if any(("其他", lab) in fam_entries for lab in ATTACK_LABELS):
            families.append("其他")

        slotmap = {}
        for fam in families:
            for lab in ATTACK_LABELS:
                key = (fam, lab)
                slots = [None] * 4
                for e in fam_entries.get(key, []):
                    if 0 <= e["order"] < 4 and slots[e["order"]] is None:
                        slots[e["order"]] = e["sid"]
                slotmap[key] = slots
        for lab in SHARED_LABELS:
            key = ("", lab)
            slots = [None] * 4
            for e in fam_entries.get(key, []):
                if 0 <= e["order"] < 4 and slots[e["order"]] is None:
                    slots[e["order"]] = e["sid"]
            slotmap[key] = slots

        total = len(entries)
        people.append({"id": cid, "name": name, "missing": False, "total": total,
                       "active": active, "joined": joined,
                       "entries": entries, "cats": cats, "fam_entries": fam_entries,
                       "families": families, "slotmap": slotmap, "other": other,
                       "arr_off": rec["arr_off"]})
    return people


def entry_labels(entries):
    """为某分类的已学武学生成显示名 -> sid 映射；同名时附加 #sid 区分。"""
    cnt = {}
    for e in entries:
        cnt[e["name"]] = cnt.get(e["name"], 0) + 1
    labels = {}
    for e in entries:
        labels[e["sid"]] = e["name"] if cnt[e["name"]] == 1 else "%s（#%d）" % (e["name"], e["sid"])
    return labels


def sel_from_slots(people):
    sel = {}
    for p in people:
        if p["missing"]:
            continue
        sel[p["name"]] = {key: list(v) for key, v in p["slotmap"].items()}
    return sel


def copy_sel(sel):
    return {name: {key: list(v) for key, v in d.items()} for name, d in sel.items()}


def resolve_items(entries, items):
    """把方案里某一分类的条目（null/名称/名称#id/整数id）解析为 sid 列表（补足 4 个 None）。
    返回 (sid_list, warnings, used_entries)。"""
    bysid = {e["sid"]: e for e in entries}
    out, warns, used = [], [], []
    for it in list(items)[:4]:
        if it is None or it == "" or it == NO_SKILL:
            out.append(None)
            used.append(None)
            continue
        sid = None
        if isinstance(it, int) and not isinstance(it, bool):
            if it in bysid:
                sid = it
            else:
                warns.append("武学 id %s 不在该分类已学列表中，已跳过" % it)
        else:
            s = str(it).strip()
            if "#" in s:
                nm, _, tail = s.rpartition("#")
                if tail.isdigit() and int(tail) in bysid and bysid[int(tail)]["name"] == nm:
                    sid = int(tail)
            if sid is None and "（#" in s and s.endswith("）"):
                nm, _, tail = s[:-1].rpartition("（#")
                if tail.isdigit() and int(tail) in bysid and bysid[int(tail)]["name"] == nm:
                    sid = int(tail)
            if sid is None:
                cand = [e for e in entries if e["name"] == s]
                if cand:
                    sid = cand[0]["sid"]
            if sid is None:
                warns.append("未找到武学「%s」（可能尚未学会），已跳过" % s)
        out.append(sid)
        used.append(bysid[sid] if sid is not None else None)
    while len(out) < 4:
        out.append(None)
        used.append(None)
    return out, warns, used


def validate_selection(people, sel):
    """检查选择是否合法：每类 <=4、不重复、必须为本角色该武器系/分类的已学武学。"""
    errors = []
    for p in people:
        if p["missing"] or p["name"] not in sel:
            continue
        for key, chosen_all in sel[p["name"]].items():
            fam, label = key
            entries = p["fam_entries"].get(key)
            if entries is None:
                # 该角色没有这个分类/武器系（例如入队队友只学了少量招式）：空选择合法，非空才算错误
                if any(s is not None for s in chosen_all):
                    errors.append("%s 的【%s】不存在该分类" % (p["name"], label))
                continue
            if len([s for s in chosen_all if s is not None]) > 4:
                errors.append("%s【%s%s】最多只能装配 4 个" % (p["name"], (fam + "·") if fam else "", label))
            valid = {e["sid"]: e["name"] for e in entries}
            seen = {}
            for s in chosen_all:
                if s is None:
                    continue
                if s not in valid:
                    errors.append("%s【%s%s】所选武学不是该角色已学武学" % (
                        p["name"], (fam + "·") if fam else "", label))
                if s in seen:
                    errors.append("%s【%s%s】重复选择「%s」" % (
                        p["name"], (fam + "·") if fam else "", label, valid.get(s, s)))
                seen[s] = 1
    return errors


def count_changes(people, base_slots, sel):
    """返回 (总改动槽位数, {角色名: 改动数})。"""
    total = 0
    per = {}
    for p in people:
        if p["missing"] or p["name"] not in sel:
            continue
        n = 0
        for key in p["slotmap"]:
            a = base_slots[p["name"]].get(key, [None] * 4)
            b = sel[p["name"]].get(key, a)
            for x, y in zip(a, b):
                if x != y:
                    n += 1
        per[p["name"]] = n
        total += n
    return total, per


def compute_new_bytes(save, people, sel):
    """按 sel 修改解压后的存档字节：只改所选 (武器系, 分类) 分组内条目的 (order, checked, flag)，
    其他武器系的装配保持原样。"""
    b = bytearray(save["b"])
    for p in people:
        if p["missing"] or p["name"] not in sel:
            continue
        for key, chosen_all in sel[p["name"]].items():
            entries = p["fam_entries"].get(key)
            if entries is None:
                continue
            chosen = [s for s in chosen_all if s is not None]
            pos = {sid: i for i, sid in enumerate(chosen)}
            for e in entries:
                off = p["arr_off"] + e["j"] * 20 + 8
                if e["sid"] in pos:
                    struct.pack_into("<3i", b, off, pos[e["sid"]], 1, 1)
                else:
                    struct.pack_into("<3i", b, off, -1, 0, 0)
    return bytes(b)


def export_plan(people, sel, db, save_path=None):
    out = {
        "tool": "TeamSkillsViewer",
        "version": 2,
        "author": APP_AUTHOR,
        "license": "免费分享 · 禁止倒卖 / Free fan-made tool by elongou, NOT FOR SALE",
        "notice": "本工具由 elongou 免费分享，禁止倒卖；如果你付费购买，请立即申请退款并向平台举报卖家。",
        "exported": time.strftime("%Y-%m-%d %H:%M:%S"),
        "save": os.path.basename(save_path) if save_path else "",
        "note": "普攻/二式/三式/绝式按武器系分别保存4槽；轻功/心法为共用4槽；每个数组顺序即槽位 1→4。",
        "characters": {},
    }
    for p in people:
        if p["missing"]:
            continue
        d = {"families": {}}
        for fam in p["families"]:
            fd = {}
            for label in ATTACK_LABELS:
                key = (fam, label)
                entries = p["fam_entries"].get(key, [])
                labmap = entry_labels(entries)
                chosen = sel.get(p["name"], {}).get(key, [None] * 4)
                arr = []
                for sid in list(chosen) + [None] * 4:
                    if sid is None:
                        arr.append(None)
                    else:
                        arr.append(labmap.get(sid, "%s#%d" % (db.skill(sid)[0], sid)))
                fd[label] = arr[:4]
            d["families"][fam] = fd
        for label in SHARED_LABELS:
            key = ("", label)
            entries = p["fam_entries"].get(key, [])
            labmap = entry_labels(entries)
            chosen = sel.get(p["name"], {}).get(key, [None] * 4)
            arr = []
            for sid in list(chosen) + [None] * 4:
                if sid is None:
                    arr.append(None)
                else:
                    arr.append(labmap.get(sid, "%s#%d" % (db.skill(sid)[0], sid)))
            d[label] = arr[:4]
        out["characters"][p["name"]] = d
    return out


def sel_from_plan(people, plan):
    """把方案 JSON 解析为完整 sel（未在方案中出现的角色/武器系/分类保持当前装配不动）。
    支持 v2（families 分组）与扁平写法（角色下直接写 普攻/二式/三式/绝式，按武学自动归入对应武器系）。"""
    chars = plan.get("characters", plan) if isinstance(plan, dict) else {}
    sel = sel_from_slots(people)
    warns = []
    pmap = {p["name"]: p for p in people if not p["missing"]}
    for cname, data in chars.items():
        if cname not in pmap:
            warns.append("当前队伍中没有角色「%s」，已忽略" % cname)
            continue
        p = pmap[cname]
        if not isinstance(data, dict):
            warns.append("角色「%s」的方案格式不正确，已忽略" % cname)
            continue

        fams = data.get("families")
        if isinstance(fams, dict):
            for fam, fd in fams.items():
                if fam not in p["families"]:
                    warns.append("%s 没有「%s」已学武学，已忽略该武器系" % (cname, fam))
                    continue
                if not isinstance(fd, dict):
                    continue
                for label in ATTACK_LABELS:
                    if label not in fd:
                        continue
                    key = (fam, label)
                    entries = p["fam_entries"].get(key, [])
                    sids, w, _ = resolve_items(entries, fd[label])
                    sel[cname][key] = sids
                    for x in w:
                        warns.append("%s【%s·%s】%s" % (cname, fam, label, x))

        # 扁平写法：角色下直接写 普攻/二式/三式/绝式
        for label in ATTACK_LABELS:
            if label not in data:
                continue
            items = data[label]
            k = CAT_BY_LABEL[label]
            all_entries = p["cats"].get(k, [])
            sids, w, used = resolve_items(all_entries, items)
            for x in w:
                warns.append("%s【%s】%s" % (cname, label, x))
            grouped = {}
            for sid, e in zip(sids, used):
                if sid is None or e is None:
                    continue
                grouped.setdefault(e["fam"] or "其他", []).append(sid)
            # 扁平写法只覆盖实际出现的武器系，其余武器系保持当前装配不动
            for fam, vals in grouped.items():
                if fam in p["families"]:
                    arr = vals + [None] * (4 - len(vals))
                    sel[cname][(fam, label)] = arr[:4]

        for label in SHARED_LABELS:
            if label not in data:
                continue
            key = ("", label)
            entries = p["fam_entries"].get(key, [])
            sids, w, _ = resolve_items(entries, data[label])
            sel[cname][key] = sids
            for x in w:
                warns.append("%s【%s】%s" % (cname, label, x))
    return sel, warns


def format_plan_text(people, sel, db):
    lines = []
    for p in people:
        if p["missing"]:
            continue
        lines.append("=" * 46)
        multi = len(p["families"]) > 1
        lines.append("%s" % p["name"])
        for fam in p["families"]:
            if multi:
                lines.append("  ── %s ──" % fam)
            for label in ATTACK_LABELS:
                key = (fam, label)
                entries = p["fam_entries"].get(key, [])
                labmap = entry_labels(entries)
                chosen = sel.get(p["name"], {}).get(key, [None] * 4)
                parts = ["%d.%s" % (i + 1, labmap.get(sid, db.skill(sid)[0]))
                         for i, sid in enumerate(chosen) if sid is not None]
                lines.append("    【%s】%s" % (label, " ｜ ".join(parts) if parts else "（空）"))
        for label in SHARED_LABELS:
            key = ("", label)
            entries = p["fam_entries"].get(key, [])
            labmap = entry_labels(entries)
            chosen = sel.get(p["name"], {}).get(key, [None] * 4)
            parts = ["%d.%s" % (i + 1, labmap.get(sid, db.skill(sid)[0]))
                     for i, sid in enumerate(chosen) if sid is not None]
            lines.append("  【%s】%s" % (label, " ｜ ".join(parts) if parts else "（空）"))
        lines.append("")
    return "\n".join(lines)


def format_text(path, info, people):
    lines = []
    lines.append("存档：%s" % os.path.basename(path))
    lines.append("保存时间：%s    地图：%s" % (
        time.strftime("%Y-%m-%d %H:%M:%S", time.localtime(info["file_time"])), info.get("map_name", "")))
    lines.append("")
    for p in people:
        lines.append("=" * 48)
        if p.get("missing"):
            lines.append("%s：存档中未找到该角色的记录" % p["name"])
            lines.append("")
            continue
        tag = "上阵" if p.get("active") else "在队"
        lines.append("%s（%s）｜共 %d 门" % (p["name"], tag, p["total"]))
        multi = len(p["families"]) > 1
        for fam in p["families"]:
            if multi:
                lines.append("── %s ──" % fam)
            for label in ATTACK_LABELS:
                key = (fam, label)
                entries = p["fam_entries"].get(key, [])
                labmap = entry_labels(entries)
                names = [labmap[e["sid"]] for e in entries]
                lines.append("【%s】%d 门%s" % (label, len(names), ("：" + "、".join(names)) if names else ""))
                slots = p["slotmap"].get(key, [None] * 4)
                parts = []
                for i, sid in enumerate(slots):
                    if sid is not None:
                        parts.append("%d.%s" % (i + 1, labmap.get(sid, str(sid))))
                lines.append("  已装配：%s" % (" ｜ ".join(parts) if parts else "（空）"))
        for label in SHARED_LABELS:
            key = ("", label)
            entries = p["fam_entries"].get(key, [])
            labmap = entry_labels(entries)
            names = [labmap[e["sid"]] for e in entries]
            lines.append("【%s】%d 门%s" % (label, len(names), ("：" + "、".join(names)) if names else ""))
            slots = p["slotmap"].get(key, [None] * 4)
            parts = []
            for i, sid in enumerate(slots):
                if sid is not None:
                    parts.append("%d.%s" % (i + 1, labmap.get(sid, str(sid))))
            lines.append("  已装配：%s" % (" ｜ ".join(parts) if parts else "（空）"))
        if p.get("other"):
            lines.append("【其他】%d 门：%s" % (len(p["other"]), "、".join(e["name"] for e in p["other"])))
        lines.append("")
    return "\n".join(lines)


def game_running():
    """检测游戏进程是否在运行（避免写入后被游戏内存中的旧存档覆盖）。"""
    try:
        flags = 0x08000000 if os.name == "nt" else 0
        out = subprocess.check_output(["tasklist", "/FO", "CSV", "/NH"], stderr=subprocess.DEVNULL,
                                      creationflags=flags)
        txt = out.decode("utf-8", "ignore") + "\n" + out.decode("gbk", "ignore")
        low = txt.lower()
        return any(kw in low for kw in GAME_PROCESS_KEYWORDS)
    except Exception:
        return False


def backup_dir_for(save_path):
    # ...\Saved\<steam>\SaveGames\xx.sav -> ...\Saved\TeamSkillsBackups
    saved_root = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(save_path))))
    return os.path.join(saved_root, "TeamSkillsBackups")


def write_save_bytes(path, save, new_b, backup=True):
    """压缩并写回存档，返回备份文件路径。header = 4 字节前缀 + 解压长度 + 压缩长度 + zlib 流。"""
    comp = zlib.compress(new_b, 6)
    raw = save["prefix"] + struct.pack("<II", len(new_b), len(comp)) + comp
    backup_path = None
    if backup:
        bdir = backup_dir_for(path)
        os.makedirs(bdir, exist_ok=True)
        backup_path = os.path.join(bdir, "%s.%s.bak" % (os.path.basename(path), time.strftime("%Y%m%d-%H%M%S")))
        shutil.copy2(path, backup_path)
    tmp = "%s.tmp-%d" % (path, os.getpid())
    with open(tmp, "wb") as f:
        f.write(raw)
        f.flush()
        os.fsync(f.fileno())
    os.replace(tmp, path)
    return backup_path


def verify_written(path, expected_sel, db):
    """重新读取存档并核对期望的槽位选择。返回不一致列表。"""
    save = load_save(path)
    people = build_people(save, db)
    bad = []
    for p in people:
        if p["missing"] or p["name"] not in expected_sel:
            continue
        for key, want in expected_sel[p["name"]].items():
            got = p["slotmap"].get(key)
            if got is None:
                bad.append("%s %s 写入后不存在该分组" % (p["name"], key))
            elif list(want) != list(got):
                bad.append("%s %s 期望 %s 实际 %s" % (p["name"], key, want, got))
    return bad


def load_plan_file(path):
    with open(path, "r", encoding="utf-8-sig") as f:
        return json.load(f)


# ---------------------------------------------------------------- 命令行
def cli_main(args):
    db = SkillDB()

    def arg_value(flag):
        if flag in args:
            i = args.index(flag)
            if i + 1 < len(args) and not args[i + 1].startswith("--"):
                return args[i + 1]
        return None

    save_path = arg_value("--save")

    if "--text" in args:
        path = save_path or (list_saves()[0] if list_saves() else None)
        if not path:
            print("未找到存档文件")
            return 1
        save = load_save(path)
        people = build_people(save, db)
        print(format_text(path, save["info"], people))
        return 0

    if "--export-plan" in args:
        path = save_path or (list_saves()[0] if list_saves() else None)
        if not path:
            print("未找到存档文件", file=sys.stderr)
            return 1
        save = load_save(path)
        people = build_people(save, db)
        plan = export_plan(people, sel_from_slots(people), db, path)
        txt = json.dumps(plan, ensure_ascii=False, indent=2)
        out_file = arg_value("--export-plan")
        if out_file:
            with open(out_file, "w", encoding="utf-8") as f:
                f.write(txt + "\n")
            print("已导出当前装配方案：%s" % out_file)
        else:
            print(txt)
        return 0

    if "--apply-plan" in args:
        plan_file = arg_value("--apply-plan")
        if not plan_file:
            print("缺少方案文件：--apply-plan 方案.json", file=sys.stderr)
            return 2
        path = save_path or (list_saves()[0] if list_saves() else None)
        if not path:
            print("未找到存档文件", file=sys.stderr)
            return 1
        save = load_save(path)
        people = build_people(save, db)
        plan = load_plan_file(plan_file)
        sel, warns = sel_from_plan(people, plan)
        for w in warns:
            print("[提示] " + w)
        errors = validate_selection(people, sel)
        if errors:
            print("方案校验失败：")
            for e in errors:
                print("  - " + e)
            return 3
        total, per = count_changes(people, sel_from_slots(people), sel)
        print("目标存档：%s（%s）" % (path, time.strftime("%Y-%m-%d %H:%M:%S", time.localtime(os.path.getmtime(path)))))
        print("改动槽位数：%d（%s）" % (total, "，".join("%s %d" % (k, v) for k, v in per.items())))
        print(format_plan_text(people, sel, db))
        if "--write" not in args:
            print("（试运行，未写入；确认无误后加 --write 写入，写入前自动备份）")
            return 0
        if game_running():
            print("检测到游戏进程正在运行，请先完全退出游戏再写入。", file=sys.stderr)
            return 4
        if total == 0:
            print("与现有装配一致，无需写入。")
            return 0
        new_b = compute_new_bytes(save, people, sel)
        backup = write_save_bytes(path, save, new_b, backup=True)
        bad = verify_written(path, sel, db)
        if bad:
            print("写入后校验不一致（原存档备份在 %s）：" % backup, file=sys.stderr)
            for x in bad:
                print("  - " + x, file=sys.stderr)
            return 5
        print("写入成功；原存档备份：%s" % backup)
        return 0

    return None


# ---------------------------------------------------------------- GUI
def run_gui(db, initial_save=None, initial_plan=None):
    import tkinter as tk
    from tkinter import ttk, filedialog, messagebox

    root = tk.Tk()
    root.title(APP_TITLE)
    try:
        ico = resource_path(os.path.join("assets", "app.ico"))
        if os.path.isfile(ico):
            root.iconbitmap(default=ico)
    except Exception:
        pass
    root.geometry("1020x680")
    root.minsize(940, 560)
    style = ttk.Style(root)
    try:
        style.theme_use("vista")
    except Exception:
        pass
    try:
        style.configure("Accent.TButton", font=("Microsoft YaHei UI", 10, "bold"))
        style.configure("People.Treeview", font=("Microsoft YaHei UI", 10), rowheight=26)
    except Exception:
        pass

    state = {"save": None, "people": [], "sel": {}, "slots_now": {},
             "meta_map": {}, "labelmap": {}, "fam_vars": {}, "tabs": {},
             "selected": set(), "plan_names": set(), "check_vars": {}, "current": None}

    def show_about(startup=False):
        msg = (
            "《逸剑风云决》上阵武学配装器 v%s\n"
            "作者：%s\n"
            "%s\n\n"
            "本工具为免费分享的爱好者工具，禁止倒卖、付费墙或删除作者署名。\n"
            "如果你是通过付费购买获得本工具，说明你被倒卖了，请立即申请退款并向平台举报卖家。\n\n"
            "使用说明、风险提示与备份位置见压缩包内 README.txt 和 LICENSE.txt。"
        ) % (APP_VERSION, APP_AUTHOR, FREE_NOTICE)
        title = ("使用前声明 · %s" if startup else "关于 / 声明 · %s") % APP_NAME
        messagebox.showinfo(title, msg, parent=root)

    top = ttk.Frame(root, padding=(10, 8))
    top.pack(fill="x")
    lbl_save = ttk.Label(top, text="", font=("Microsoft YaHei UI", 10))
    lbl_save.pack(side="left", fill="x", expand=True)

    bar2 = ttk.Frame(root, padding=(10, 2, 10, 2))
    bar2.pack(fill="x")
    lbl_tip = ttk.Label(bar2, text="每类 4 槽，槽位 1 为自动战斗首选；改完点「应用修改到最新存档」。",
                        foreground="#666", font=("Microsoft YaHei UI", 9))
    lbl_tip.pack(side="left")
    btn_about = ttk.Button(bar2, text="关于 / 声明", command=lambda: show_about(False))
    btn_about.pack(side="left", padx=(12, 0))
    btn_reset = ttk.Button(bar2, text="还原为当前存档", command=lambda: reset_current())
    btn_reset.pack(side="right")
    btn_pick = ttk.Button(bar2, text="选择配置角色…", command=lambda: pick_people())
    btn_pick.pack(side="right", padx=(0, 6))

    status_var = tk.StringVar(value="")
    status = ttk.Label(root, textvariable=status_var, anchor="w", padding=(12, 3), foreground="#555")
    status.pack(fill="x")

    main = tk.Frame(root, background="#fbfaf6")
    main.pack(fill="both", expand=True, padx=10, pady=(0, 6))
    side = tk.Frame(main, width=205, background="#f4f2ea")
    side.pack(side="left", fill="y")
    side.pack_propagate(False)
    tk.Label(side, text="角色（● 已选 · 上阵/在队）", background="#f4f2ea",
             foreground="#555", font=("Microsoft YaHei UI", 9)).pack(anchor="w", padx=8, pady=(6, 3))
    tk.Label(side, text="作者：%s\n%s" % (APP_AUTHOR, FREE_NOTICE), background="#f4f2ea",
             foreground="#9b2f22", font=("Microsoft YaHei UI", 9, "bold"), justify="center").pack(
        side="bottom", fill="x", padx=4, pady=(2, 6))
    tree_wrap = tk.Frame(side, background="#f4f2ea")
    tree_wrap.pack(fill="both", expand=True)
    tree = ttk.Treeview(tree_wrap, style="People.Treeview", show="tree", selectmode="browse")
    tree.column("#0", width=195, stretch=False)
    tree_sb = ttk.Scrollbar(tree_wrap, orient="vertical", command=tree.yview)
    tree.configure(yscrollcommand=tree_sb.set)
    tree_sb.pack(side="right", fill="y")
    tree.pack(side="left", fill="both", expand=True, padx=(4, 0), pady=(0, 4))
    tree.tag_configure("active", foreground="#174f35")
    tree.tag_configure("joined", foreground="#333333")
    tree.tag_configure("off", foreground="#9a9a9a")
    content = tk.Frame(main, background="#fbfaf6")
    content.pack(side="left", fill="both", expand=True, padx=(10, 0))

    def update_status():
        if not state["save"]:
            return
        info = state["save"]["info"]
        total = 0
        per = {}
        for p in state["people"]:
            if p["missing"]:
                continue
            n = 0
            if p["name"] in state["selected"]:
                for key in p["slotmap"]:
                    a = state["slots_now"][p["name"]].get(key, [None] * 4)
                    b = state["sel"][p["name"]].get(key, a)
                    for x, y in zip(a, b):
                        if x != y:
                            n += 1
            per[p["name"]] = n
            total += n
        for p in state["people"]:
            name = p["name"]
            if not tree.exists(name):
                continue
            chosen = name in state["selected"]
            title = "%s %s · %s (%d)" % (
                "●" if chosen else "○", name,
                "上阵" if p.get("active") else "在队", p["total"])
            if per.get(name):
                title += " · 改%d" % per[name]
            tag = ("active" if p.get("active") else "joined") if chosen else "off"
            tree.item(name, text=title, tags=(tag,))
        n_people = sum(1 for p in state["people"] if not p["missing"])
        n_active = sum(1 for p in state["people"] if p.get("active") and not p["missing"])
        base = "存档时间 %s · 已识别 %d 名入队角色（其中上阵 %d 人）· 本次配置已选 %d 人" % (
            time.strftime("%Y-%m-%d %H:%M:%S", time.localtime(info["file_time"])),
            n_people, n_active, len([n for n in state["selected"] if n in state["slots_now"]]))
        if total:
            status_var.set("已修改 %d 个槽位（尚未写入存档） · %s" % (total, base))
        else:
            status_var.set("与当前存档一致 · " + base)

    def sync_vars():
        for (name, key, s), m in state["meta_map"].items():
            sid = state["sel"][name][key][s]
            m["var"].set(m["disp"].get(sid, NO_SKILL))

    def sync_check_vars():
        for name, var in state.get("check_vars", {}).items():
            try:
                var.set(name in state["selected"])
            except Exception:
                pass

    def on_check_toggle(name, val):
        if val:
            state["selected"].add(name)
        else:
            state["selected"].discard(name)
        update_status()

    def on_combo(name, key, s, var, cb):
        sid = state["labelmap"][(name, key)].get(var.get())
        state["sel"][name][key][s] = sid
        # 手动改过某角色的槽位，自动把该角色纳入本次配置
        if name not in state["selected"]:
            state["selected"].add(name)
            sync_check_vars()
        update_status()

    def add_cat_block(inner, p, key, label, color):
        entries = p["fam_entries"].get(key, [])
        labels = entry_labels(entries)
        lmap = {NO_SKILL: None}
        for e in entries:
            lmap[labels[e["sid"]]] = e["sid"]
        values = [NO_SKILL] + [labels[e["sid"]] for e in entries]
        disp = {None: NO_SKILL}
        disp.update({sid: lab for lab, sid in lmap.items() if sid is not None})
        state["labelmap"][(p["name"], key)] = lmap

        head = tk.Frame(inner, background="#fbfaf6")
        head.pack(fill="x", padx=16, pady=(8, 1))
        tk.Label(head, text="【%s】" % label, background="#fbfaf6", foreground=color,
                 font=("Microsoft YaHei UI", 11, "bold")).pack(side="left")
        tk.Label(head, text="已学 %d 门" % len(entries), background="#fbfaf6", foreground="#777",
                 font=("Microsoft YaHei UI", 9)).pack(side="left", padx=(8, 0))

        row = tk.Frame(inner, background="#fbfaf6")
        row.pack(fill="x", padx=16, pady=(1, 3))
        for s in range(4):
            row.grid_columnconfigure(s, weight=1, uniform="slot")
            cell = tk.Frame(row, background="#fbfaf6")
            cell.grid(row=0, column=s, sticky="ew", padx=(0 if s == 0 else 8, 0))
            tk.Label(cell, text="槽%d" % (s + 1), width=3, anchor="w", background="#fbfaf6",
                     font=("Microsoft YaHei UI", 9)).pack(side="left")
            var = tk.StringVar()
            cb = ttk.Combobox(cell, textvariable=var, state="readonly", values=values,
                              width=18, font=("Microsoft YaHei UI", 10))
            cb.pack(side="left", fill="x", expand=True)
            sid = state["sel"][p["name"]][key][s]
            var.set(disp.get(sid, NO_SKILL))
            cb.bind("<<ComboboxSelected>>",
                    lambda ev, nm=p["name"], ky=key, si=s, v=var, c=cb: on_combo(nm, ky, si, v, c))
            state["meta_map"][(p["name"], key, s)] = {"var": var, "cb": cb, "disp": disp}
        tk.Frame(inner, background="#ecebe4", height=1).pack(fill="x", padx=16, pady=(1, 0))

    def selected_family(p):
        fams = p.get("families") or []
        if not fams:
            return None
        v = state["fam_vars"].get(p["name"])
        if v not in fams:
            v = "剑法" if "剑法" in fams else fams[0]
            state["fam_vars"][p["name"]] = v
        return v

    def render_char(name):
        p = next(x for x in state["people"] if x["name"] == name)
        tabs = state["tabs"].get(name)
        if not tabs:
            return
        inner = tabs["inner"]
        for w in inner.winfo_children():
            w.destroy()
        for k in [k for k in state["meta_map"] if k[0] == name]:
            del state["meta_map"][k]
        for k in [k for k in state["labelmap"] if k[0] == name]:
            del state["labelmap"][k]

        if p["missing"]:
            tk.Label(inner, text=p["name"], bg="#fbfaf6", font=("Microsoft YaHei UI", 15, "bold")).pack(anchor="w", padx=18, pady=(14, 2))
            tk.Label(inner, text="存档中未找到该角色的记录（可能不在队或在当前地图外）。", bg="#fbfaf6",
                     fg="#888", font=("Microsoft YaHei UI", 11)).pack(anchor="w", padx=18, pady=8)
            return

        tk.Label(inner, text=p["name"] + ("（上阵）" if p.get("active") else "（在队队友）"),
                 bg="#fbfaf6", font=("Microsoft YaHei UI", 15, "bold")).pack(anchor="w", padx=18, pady=(14, 0))
        tk.Label(inner, text="共 %d 门已学武学 · 每类 4 个槽位，槽位 1 为自动战斗默认/首选" % p["total"],
                 bg="#fbfaf6", fg="#888", font=("Microsoft YaHei UI", 10)).pack(anchor="w", padx=18, pady=(2, 2))
        cvar = tk.BooleanVar(value=(p["name"] in state["selected"]))
        state["check_vars"][p["name"]] = cvar
        tk.Checkbutton(inner, text="本次配置该角色（不勾选则应用/写入时保持存档原样）", variable=cvar,
                       bg="#fbfaf6", activebackground="#fbfaf6", font=("Microsoft YaHei UI", 10, "bold"),
                       command=lambda nm=p["name"], v=cvar: on_check_toggle(nm, v.get())).pack(
            anchor="w", padx=18, pady=(4, 0))

        fam = selected_family(p)
        if fam is not None:
            for ci, label in enumerate(ATTACK_LABELS):
                add_cat_block(inner, p, (fam, label), label, CAT_COLORS[ci + 1])
        for label in SHARED_LABELS:
            k = CAT_BY_LABEL[label]
            add_cat_block(inner, p, ("", label), label, CAT_COLORS[k])
        tk.Frame(inner, background="#fbfaf6", height=16).pack()
        inner.update_idletasks()
        canvas = tabs["canvas"]
        canvas.configure(scrollregion=canvas.bbox("all"))

    def on_family_change(name):
        render_char(name)
        update_status()

    def ensure_rendered(name):
        tabs = state["tabs"].get(name)
        if not tabs or tabs.get("rendered"):
            return
        tabs["rendered"] = True
        render_char(name)

    def show_person(name):
        if name not in state["tabs"]:
            return
        cur = state.get("current")
        if cur and cur != name:
            old = state["tabs"].get(cur)
            if old:
                old["outer"].pack_forget()
        tabs = state["tabs"][name]
        tabs["outer"].pack(fill="both", expand=True)
        state["current"] = name
        ensure_rendered(name)

    def on_person_selected(_ev=None):
        if not state["save"]:
            return
        picked = tree.selection()
        if picked:
            show_person(picked[0])

    def rebuild_tabs():
        try:
            root.unbind_all("<MouseWheel>")
        except Exception:
            pass
        for w in list(content.winfo_children()):
            try:
                w.destroy()
            except Exception:
                pass
        if tree.get_children():
            tree.delete(*tree.get_children())
        state["tabs"] = {}
        state["meta_map"] = {}
        state["labelmap"] = {}
        state["check_vars"] = {}
        state["current"] = None
        for p in state["people"]:
            tree.insert("", "end", iid=p["name"],
                        text="  %s · %s (%d)" % (p["name"], "上阵" if p.get("active") else "在队", p["total"]))
            outer = tk.Frame(content, background="#fbfaf6")
            if not p["missing"]:
                fbar = tk.Frame(outer, background="#fbfaf6")
                fbar.pack(fill="x", padx=16, pady=(8, 0))
                fams = p["families"]
                if len(fams) > 1:
                    tk.Label(fbar, text="武器系：", background="#fbfaf6",
                             font=("Microsoft YaHei UI", 10, "bold")).pack(side="left")
                    v = tk.StringVar()
                    state["fam_vars"][p["name"]] = ("剑法" if "剑法" in fams else fams[0])
                    v.set(state["fam_vars"][p["name"]])
                    cb = ttk.Combobox(fbar, textvariable=v, state="readonly", values=fams, width=12,
                                      font=("Microsoft YaHei UI", 10))
                    cb.pack(side="left")
                    cb.bind("<<ComboboxSelected>>",
                            lambda ev, nm=p["name"], vv=v: (state["fam_vars"].__setitem__(nm, vv.get()), on_family_change(nm)))
                    tk.Label(fbar, text="（各武器系分开保存；轻功/心法共用）",
                             background="#fbfaf6", foreground="#888", font=("Microsoft YaHei UI", 9)).pack(side="left", padx=(8, 0))
                elif fams:
                    tk.Label(fbar, text="武器系：%s" % fams[0], background="#fbfaf6", foreground="#555",
                             font=("Microsoft YaHei UI", 10)).pack(side="left")
                tk.Label(fbar, text="轻功 / 心法为全武器系共用", background="#fbfaf6", foreground="#888",
                         font=("Microsoft YaHei UI", 9)).pack(side="right")

            canvas = tk.Canvas(outer, background="#fbfaf6", highlightthickness=0)
            vsb = ttk.Scrollbar(outer, orient="vertical", command=canvas.yview)
            inner = tk.Frame(canvas, background="#fbfaf6")
            item = canvas.create_window((0, 0), window=inner, anchor="nw")
            inner.bind("<Configure>", lambda e, c=canvas: c.configure(scrollregion=c.bbox("all")))
            canvas.bind("<Configure>", lambda e, c=canvas, it=item: c.itemconfigure(it, width=e.width))
            vsb.pack(side="right", fill="y")
            canvas.pack(side="left", fill="both", expand=True)
            canvas.bind("<Enter>", lambda e, c=canvas: c.bind_all(
                "<MouseWheel>", lambda ev, c=c: c.yview_scroll(int(-ev.delta / 120), "units")))
            canvas.bind("<Leave>", lambda e: canvas.unbind_all("<MouseWheel>"))
            state["tabs"][p["name"]] = {"outer": outer, "canvas": canvas, "inner": inner,
                                        "rendered": False}
        if state["people"]:
            first = state["people"][0]["name"]
            tree.selection_set(first)
            tree.focus(first)
            show_person(first)

    def load(path=None):
        if path is None:
            saves = list_saves()
            if not saves:
                messagebox.showerror(APP_NAME, "未找到存档文件。\n请确认游戏已运行过，或手动选择存档。")
                return
            path = saves[0]
        try:
            save = load_save(path)
            people = build_people(save, db)
        except Exception as e:
            messagebox.showerror(APP_NAME, "读取存档失败：\n%s\n\n%s" % (path, e))
            return
        state["save"] = save
        state["people"] = people
        state["slots_now"] = sel_from_slots(people)
        state["sel"] = sel_from_slots(people)
        state["selected"] = set(p["name"] for p in people if not p["missing"])
        state["plan_names"] = set()
        lbl_save.configure(text="存档：%s   保存时间：%s   地图：%s" % (
            os.path.basename(path),
            time.strftime("%Y-%m-%d %H:%M:%S", time.localtime(save["info"]["file_time"])),
            save["info"].get("map_name", "")))
        rebuild_tabs()
        update_status()

    def reload_preserving(path, names):
        """写入后重新载入存档，但保留本次配置的角色勾选，不重置成全选。"""
        keep = set(names)
        load(path)
        if not state["save"]:
            return
        valid = {p["name"] for p in state["people"] if not p["missing"] and p["name"] in keep}
        if valid:
            state["selected"] = valid
            sync_check_vars()
            update_status()

    def reset_current():
        if not state["save"]:
            return
        state["sel"] = copy_sel(state["slots_now"])
        sync_vars()
        update_status()

    def pick_people():
        if not state["save"]:
            return
        chosen = choose_people(state["selected"], state["plan_names"], "选择要配置的角色")
        if chosen is not None:
            state["selected"] = chosen
            sync_check_vars()
            update_status()

    def choose_save():
        cur = os.path.dirname(state["save"]["path"]) if state["save"] else os.path.join(
            os.environ.get("LOCALAPPDATA", ""), "Wandering_Sword", "Saved")
        p = filedialog.askopenfilename(title="选择存档文件", initialdir=cur,
                                       filetypes=[("存档", "*.sav"), ("所有文件", "*.*")])
        if p:
            load(p)

    def plan_char_names(plan):
        chars = plan.get("characters", plan) if isinstance(plan, dict) else {}
        names = {p["name"] for p in state["people"] if not p["missing"]}
        return {n for n in chars if n in names}

    def choose_people(initial=None, plan_names=None, title="选择要配置的角色"):
        """弹窗勾选本次要应用/写入配置的角色；取消返回 None。"""
        plan_names = set(plan_names or ())
        win = tk.Toplevel(root)
        win.title(title)
        win.geometry("460x560")
        win.transient(root)
        win.grab_set()
        tk.Label(win, text="勾选要配置的角色（未勾选的角色保持存档原样）",
                 font=("Microsoft YaHei UI", 11, "bold")).pack(anchor="w", padx=14, pady=(12, 2))
        tk.Label(win, text="● 上阵  ○ 在队  · 标记「方案中有」表示导入的方案包含该角色",
                 fg="#666", font=("Microsoft YaHei UI", 9)).pack(anchor="w", padx=14, pady=(0, 6))
        mid = tk.Frame(win)
        mid.pack(fill="both", expand=True, padx=12)
        canvas = tk.Canvas(mid, highlightthickness=0)
        vsb = ttk.Scrollbar(mid, orient="vertical", command=canvas.yview)
        inner = tk.Frame(canvas)
        item = canvas.create_window((0, 0), window=inner, anchor="nw")
        inner.bind("<Configure>", lambda e: canvas.configure(scrollregion=canvas.bbox("all")))
        canvas.bind("<Configure>", lambda e: canvas.itemconfigure(item, width=e.width))
        vsb.pack(side="right", fill="y")
        canvas.pack(side="left", fill="both", expand=True)
        vars_ = {}
        init = set(initial) if initial is not None else set(state["selected"])
        for p in state["people"]:
            if p["missing"]:
                continue
            name = p["name"]
            tag = "● 上阵" if p.get("active") else "○ 在队"
            extra = "  · 方案中有" if name in plan_names else ""
            v = tk.BooleanVar(value=(name in init))
            vars_[name] = v
            tk.Checkbutton(inner, text="%s  %s%s" % (tag, name, extra), variable=v,
                           anchor="w", font=("Microsoft YaHei UI", 10)).pack(fill="x", pady=2)
        btns = tk.Frame(win)
        btns.pack(fill="x", padx=12, pady=10)
        def set_all(val):
            for v in vars_.values():
                v.set(val)
        tk.Button(btns, text="全选", command=lambda: set_all(True)).pack(side="left")
        tk.Button(btns, text="全不选", command=lambda: set_all(False)).pack(side="left", padx=(6, 0))
        tk.Button(btns, text="仅方案中有", command=lambda: [v.set(nm in plan_names) for nm, v in vars_.items()]).pack(
            side="left", padx=(6, 0))
        result = {"value": None}
        def on_ok():
            result["value"] = {nm for nm, v in vars_.items() if v.get()}
            win.destroy()
        def on_cancel():
            win.destroy()
        tk.Button(btns, text="取消", command=on_cancel).pack(side="right")
        tk.Button(btns, text="确定", command=on_ok,
                  font=("Microsoft YaHei UI", 10, "bold")).pack(side="right", padx=(0, 6))
        win.protocol("WM_DELETE_WINDOW", on_cancel)
        root.wait_window(win)
        return result["value"]

    def do_import():
        if not state["save"]:
            return
        p = filedialog.askopenfilename(title="导入配装方案（JSON）",
                                       initialdir=os.path.dirname(state["save"]["path"]),
                                       filetypes=[("JSON 方案", "*.json"), ("所有文件", "*.*")])
        if not p:
            return
        try:
            plan = load_plan_file(p)
            new_sel, warns = sel_from_plan(state["people"], plan)
        except Exception as e:
            messagebox.showerror(APP_NAME, "读取方案失败：\n%s" % e)
            return
        state["sel"] = new_sel
        plan_names = plan_char_names(plan)
        state["plan_names"] = plan_names
        state["selected"] = set(plan_names) if plan_names else set(
            p["name"] for p in state["people"] if not p["missing"])
        sync_vars()
        sync_check_vars()
        update_status()
        chosen = choose_people(state["selected"], plan_names,
                               "选择要配置的角色 · %s" % os.path.basename(p))
        if chosen is not None:
            state["selected"] = chosen
        sync_check_vars()
        update_status()
        msg = "已导入方案：%s" % os.path.basename(p)
        picked = [p["name"] for p in state["people"] if p["name"] in state["selected"]]
        if picked:
            msg += "\n\n本次将配置 %d 人：%s" % (len(picked), "、".join(picked))
        else:
            msg += "\n\n当前未勾选任何角色，应用时不会写入。可点「选择配置角色…」重新勾选。"
        if warns:
            msg += "\n\n提示：\n" + "\n".join("· " + w for w in warns[:12])
            if len(warns) > 12:
                msg += "\n……共 %d 条提示" % len(warns)
        msg += "\n\n请检查各页签选择（多武器角色可切换武器系查看；未勾选的角色保持存档原样），确认无误后点击「应用修改到最新存档」。"
        messagebox.showinfo(APP_NAME, msg)

    def do_export():
        if not state["save"]:
            return
        p = filedialog.asksaveasfilename(title="导出当前配装方案（JSON）",
                                         initialdir=os.path.dirname(state["save"]["path"]),
                                         initialfile="配装方案.json", defaultextension=".json",
                                         filetypes=[("JSON 方案", "*.json"), ("所有文件", "*.*")])
        if not p:
            return
        plan = export_plan(state["people"], state["sel"], db, state["save"]["path"])
        try:
            with open(p, "w", encoding="utf-8") as f:
                json.dump(plan, f, ensure_ascii=False, indent=2)
                f.write("\n")
        except Exception as e:
            messagebox.showerror(APP_NAME, "导出失败：\n%s" % e)
            return
        messagebox.showinfo(APP_NAME, "已导出方案：\n%s" % p)

    def do_apply():
        if not state["save"]:
            return
        saves = list_saves()
        if not saves:
            messagebox.showerror(APP_NAME, "未找到存档文件。")
            return
        latest = saves[0]
        try:
            target = load_save(latest)
            tpeople = build_people(target, db)
        except Exception as e:
            messagebox.showerror(APP_NAME, "读取最新存档失败：\n%s\n\n%s" % (latest, e))
            return

        # 以「角色名 + 武器系 + 槽位选择」对最新存档重新解析；只提交本次勾选的角色
        chosen_names = set(state["selected"])
        if not chosen_names:
            messagebox.showwarning(APP_NAME, "未勾选任何要配置的角色。\n\n请先在页签勾选角色，或点「选择配置角色…」。")
            return
        plan = export_plan(state["people"], state["sel"], db, state["save"]["path"])
        plan["characters"] = {k: v for k, v in plan["characters"].items() if k in {p["name"] for p in tpeople}}
        plan["characters"] = {k: v for k, v in plan["characters"].items() if k in {p["name"] for p in state["people"]}}
        new_sel, warns = sel_from_plan(tpeople, plan)
        target_sel = {n: new_sel[n] for n in chosen_names if n in new_sel}
        if not target_sel:
            messagebox.showwarning(APP_NAME, "勾选的角色不在最新存档的入队名单中，无法写入。")
            return
        errors = validate_selection(tpeople, target_sel)
        if errors:
            messagebox.showerror(APP_NAME, "方案校验失败：\n\n" + "\n".join("· " + e for e in errors[:15]))
            return
        total, per = count_changes(tpeople, sel_from_slots(tpeople), target_sel)

        note = ""
        if os.path.abspath(latest) != os.path.abspath(state["save"]["path"]):
            note = "当前显示的是 %s，最新存档是 %s，将写入最新存档。\n\n" % (
                os.path.basename(state["save"]["path"]), os.path.basename(latest))
        if game_running():
            messagebox.showwarning(APP_NAME, "检测到游戏进程正在运行。\n\n请先完全退出游戏，再点「应用修改到最新存档」，\n否则写入后可能被游戏内存中的旧存档覆盖。")
            return
        if total == 0:
            messagebox.showinfo(APP_NAME, note + "当前选择与最新存档已有装配完全一致，无需写入。")
            if note:
                reload_preserving(latest, chosen_names)
            return
        change_txt = "，".join("%s %d 槽" % (k, v) for k, v in per.items() if v)
        msg = (note + "即将写入：%s\n（%s）\n本次配置角色：%s\n\n改动：%s（共 %d 个槽位）\n\n"
               "写入前会自动备份原存档到 TeamSkillsBackups 目录。\n确定写入吗？") % (
            os.path.basename(latest), time.strftime("%Y-%m-%d %H:%M:%S", time.localtime(os.path.getmtime(latest))),
            "、".join(n for n in chosen_names if n in target_sel),
            change_txt, total)
        if not messagebox.askyesno(APP_NAME, msg):
            return

        try:
            new_b = compute_new_bytes(target, tpeople, target_sel)
            backup = write_save_bytes(latest, target, new_b, backup=True)
            bad = verify_written(latest, target_sel, db)
        except Exception as e:
            messagebox.showerror(APP_NAME, "写入失败：\n%s\n\n（原存档未被修改）" % e)
            return
        if bad:
            messagebox.showerror(APP_NAME, "写入后校验不一致（原存档备份在 %s）：\n\n%s" % (
                backup, "\n".join(bad[:10])))
            return
        reload_preserving(latest, chosen_names)
        messagebox.showinfo(APP_NAME, "写入成功！\n\n存档：%s\n备份：%s\n\n请回到游戏读取该存档；若游戏里显示旧装配，请重新读档。" % (
            latest, backup))

    def do_apply_local_plan():
        """一键应用工具同目录下的本地方案（五人配装方案.json / 配装方案.json）到最新存档。"""
        lp = local_plan_path()
        if not lp:
            messagebox.showerror(APP_NAME, "未找到本地方案文件。\n\n请将「五人配装方案.json」放在工具同一目录：\n%s" % app_dir())
            return
        saves = list_saves()
        if not saves:
            messagebox.showerror(APP_NAME, "未找到存档文件。")
            return
        latest = saves[0]
        try:
            target = load_save(latest)
            tpeople = build_people(target, db)
            plan = load_plan_file(lp)
            new_sel, warns = sel_from_plan(tpeople, plan)
        except Exception as e:
            messagebox.showerror(APP_NAME, "读取本地方案或最新存档失败：\n%s\n\n%s" % (lp, e))
            return

        chosen_names = set(state["selected"])
        if not chosen_names:
            messagebox.showwarning(APP_NAME, "未勾选任何要配置的角色。\n\n请先在页签勾选角色，或点「选择配置角色…」。")
            return
        target_sel = {n: new_sel[n] for n in chosen_names if n in new_sel}
        if not target_sel:
            messagebox.showwarning(APP_NAME, "勾选的角色不在最新存档的入队名单中，无法写入。")
            return
        errors = validate_selection(tpeople, target_sel)
        if errors:
            messagebox.showerror(APP_NAME, "本地方案校验失败：\n\n" + "\n".join("· " + e for e in errors[:15]))
            return
        total, per = count_changes(tpeople, sel_from_slots(tpeople), target_sel)

        if game_running():
            messagebox.showwarning(APP_NAME, "检测到游戏进程正在运行。\n\n请先完全退出游戏，再点「应用最新本地方案」，\n否则写入后可能被游戏内存中的旧存档覆盖。")
            return
        if total == 0:
            messagebox.showinfo(APP_NAME, "本地方案与最新存档已有装配完全一致，无需写入。\n\n方案：%s\n存档：%s" % (
                os.path.basename(lp), os.path.basename(latest)))
            reload_preserving(latest, chosen_names)
            return

        change_txt = "，".join("%s %d 槽" % (k, v) for k, v in per.items() if v)
        msg = ("即将应用本地方案：%s\n写入存档：%s（%s）\n本次配置角色：%s\n\n改动：%s（共 %d 个槽位）\n\n"
               "写入前会自动备份原存档到 TeamSkillsBackups 目录。") % (
            lp, os.path.basename(latest),
            time.strftime("%Y-%m-%d %H:%M:%S", time.localtime(os.path.getmtime(latest))),
            "、".join(n for n in chosen_names if n in target_sel),
            change_txt, total)
        if warns:
            msg += "\n\n提示：\n" + "\n".join("· " + w for w in warns[:12])
            if len(warns) > 12:
                msg += "\n……共 %d 条提示" % len(warns)
        msg += "\n\n确定写入吗？"
        if not messagebox.askyesno(APP_NAME, msg):
            return

        try:
            new_b = compute_new_bytes(target, tpeople, target_sel)
            backup = write_save_bytes(latest, target, new_b, backup=True)
            bad = verify_written(latest, target_sel, db)
        except Exception as e:
            messagebox.showerror(APP_NAME, "写入失败：\n%s\n\n（原存档未被修改）" % e)
            return
        if bad:
            messagebox.showerror(APP_NAME, "写入后校验不一致（原存档备份在 %s）：\n\n%s" % (
                backup, "\n".join(bad[:10])))
            return
        reload_preserving(latest, chosen_names)
        messagebox.showinfo(APP_NAME, "本地方案应用成功！\n\n存档：%s\n备份：%s\n\n请回到游戏读取该存档；若游戏里显示旧装配，请重新读档。" % (
            latest, backup))

    ttk.Button(top, text="应用修改到最新存档", style="Accent.TButton",
               command=lambda: do_apply()).pack(side="right", padx=(6, 0))
    ttk.Button(top, text="应用最新本地方案", command=lambda: do_apply_local_plan()).pack(side="right", padx=(6, 0))
    ttk.Button(top, text="导出方案…", command=lambda: do_export()).pack(side="right", padx=(6, 0))
    ttk.Button(top, text="导入方案…", command=lambda: do_import()).pack(side="right", padx=(6, 0))
    ttk.Button(top, text="选择存档…", command=lambda: choose_save()).pack(side="right", padx=(6, 0))
    ttk.Button(top, text="刷新最新存档", command=lambda: load(None)).pack(side="right")

    tree.bind("<<TreeviewSelect>>", on_person_selected)
    load(initial_save if initial_save else None)
    if initial_plan and state["save"]:
        try:
            plan = load_plan_file(initial_plan)
            new_sel, warns = sel_from_plan(state["people"], plan)
            plan_names = plan_char_names(plan)
            state["sel"] = new_sel
            state["plan_names"] = plan_names
            state["selected"] = set(plan_names) if plan_names else set(
                p["name"] for p in state["people"] if not p["missing"])
            sync_vars()
            sync_check_vars()
            update_status()
            root.title("%s · 已导入 %s（已选 %d 人，可点「选择配置角色…」调整）" % (
                APP_TITLE, os.path.basename(initial_plan),
                len([n for n in state["selected"] if n in state["slots_now"]])))
            if warns:
                messagebox.showwarning(APP_NAME, "已导入方案：%s\n\n提示：\n%s" % (
                    os.path.basename(initial_plan), "\n".join("· " + w for w in warns[:12])))
        except Exception as e:
            messagebox.showerror(APP_NAME, "导入方案失败：\n%s\n\n%s" % (initial_plan, e))
    root.after(250, lambda: show_about(True))
    root.mainloop()


def main():
    for stream_name in ("stdout", "stderr"):
        try:
            stream = getattr(sys, stream_name)
            if stream is not None and hasattr(stream, "reconfigure"):
                stream.reconfigure(encoding="utf-8", errors="replace")
        except Exception:
            pass
    db = SkillDB()
    args = sys.argv[1:]
    if any(a in args for a in ("--text", "--export-plan", "--apply-plan")):
        return cli_main(args)
    save_path = None
    if "--save" in args:
        i = args.index("--save")
        if i + 1 < len(args):
            save_path = args[i + 1]
    plan_path = None
    if "--plan" in args:
        i = args.index("--plan")
        if i + 1 < len(args):
            plan_path = args[i + 1]
    run_gui(db, save_path, plan_path)
    return 0


if __name__ == "__main__":
    sys.exit(main())