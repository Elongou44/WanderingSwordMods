#!/usr/bin/env python3
"""Parse ALL rows/fields of Quests.uexp into quest_full.json.

Correctly decodes RequirementSetting structs (RequestRequirements / FinishingRequirements /
OptionRequirementsN) and arrays of settings. Used as the game-parameter source of truth
for QuestRadar rules, replacing hand-maintained conditions wherever the asset stores them.
"""
import json
import pathlib
import re
import struct

BASE = pathlib.Path(__file__).resolve().parent
UASSET = BASE / "Quests.uasset"
UEXP = BASE / "Quests.uexp"

PROP_TYPES = {
    "IntProperty", "FloatProperty", "BoolProperty", "NameProperty", "StrProperty",
    "TextProperty", "StructProperty", "ArrayProperty", "EnumProperty", "ByteProperty",
    "ObjectProperty", "SoftObjectProperty", "MapProperty", "SetProperty",
}


def load_names(fn):
    d = open(fn, "rb").read()
    off = 8
    struct.unpack_from("<iii", d, off)
    off += 12
    nc = struct.unpack_from("<i", d, off)[0]
    off += 4 + nc * 20
    off += 4  # total
    flen = struct.unpack_from("<i", d, off)[0]
    off += 4 + flen
    off += 4  # flags
    namecount, nameoff = struct.unpack_from("<ii", d, off)
    p = nameoff
    names = []
    for _ in range(namecount):
        l = struct.unpack_from("<i", d, p)[0]
        p += 4
        if l < 0:
            n = -l
            s = d[p:p + n * 2].decode("utf-16le", errors="replace").rstrip("\x00")
            p += n * 2
        else:
            s = d[p:p + l].decode("latin1").rstrip("\x00")
            p += l
        names.append(s)
        p += 4
    return names


names = load_names(UASSET)
e = open(UEXP, "rb").read()


def nm(i):
    return names[i] if 0 <= i < len(names) else "?%d" % i


def is_prop(p):
    if p + 24 > len(e):
        return False
    ni, _ = struct.unpack_from("<ii", e, p)
    ti, _ = struct.unpack_from("<ii", e, p + 8)
    return 0 <= ni < len(names) and 0 <= ti < len(names) and nm(ti) in PROP_TYPES


def read_ftext(p):
    flags = struct.unpack_from("<i", e, p)[0]
    p += 4
    hist = e[p]
    p += 1
    if hist != 0:
        return "", "", "", p

    def rf(p):
        l = struct.unpack_from("<i", e, p)[0]
        p += 4
        if l == 0:
            return "", p
        if l < 0:
            n = -l
            s = e[p:p + n * 2].decode("utf-16le", "replace").rstrip("\x00")
            p += n * 2
        else:
            s = e[p:p + l].decode("latin1").rstrip("\x00")
            p += l
        return s, p

    ns, p = rf(p)
    key, p = rf(p)
    src, p = rf(p)
    return ns, key, src, p


def read_soft_object(p, size):
    """SoftObjectProperty: FName asset path (8) + FString subpath."""
    end = p + size
    try:
        idx = struct.unpack_from("<i", e, p)[0]
        path = nm(idx)
        # subpath string starts at p+8? try FString len
        l = struct.unpack_from("<i", e, p + 8)[0]
        sub = ""
        if 0 < l < 300 and p + 12 + l <= end:
            sub = e[p + 12:p + 12 + l].decode("latin1", "replace").rstrip("\x00")
        return {"path": path, "sub": sub}
    except Exception:
        return {}


def parse_requirement_array(off, size):
    """ArrayProperty payload: count + ONE StructProperty tag whose body holds `count` struct bodies back-to-back.

    UE4.27 serializes a tagged TArray<FStruct> as:
      int32 count | FPropertyTag(StructProperty, size=total body) | body of struct1 | body of struct2 ...
    Each struct body is a tagged-property block terminated by a "None" FName.
    """
    if size < 4:
        return []
    cnt = struct.unpack_from("<i", e, off)[0]
    if cnt <= 0 or cnt > 64:
        return []
    out = []
    p = off + 4
    end = off + size
    if p + 24 > end:
        return []
    ni, _ = struct.unpack_from("<ii", e, p)
    ti, _ = struct.unpack_from("<ii", e, p + 8)
    sz, _ = struct.unpack_from("<ii", e, p + 16)
    if not (0 <= ni < len(names) and 0 <= ti < len(names)) or nm(ti) != "StructProperty":
        return []
    p2 = p + 24
    sn = nm(struct.unpack_from("<i", e, p2)[0])
    # struct name (8) + guid (16) + hasGuid (1) = 25
    fp = p2 + 25
    fend = fp + sz
    if fend > end:
        fend = end
    q = fp
    for _ in range(cnt):
        if q + 24 > fend:
            break
        fields = {}
        while q + 24 <= fend:
            qni, _ = struct.unpack_from("<ii", e, q)
            qti, _ = struct.unpack_from("<ii", e, q + 8)
            qsz, _ = struct.unpack_from("<ii", e, q + 16)
            qn, qt = nm(qni), nm(qti)
            if qn == "None":
                q += 8
                break
            if qsz < 0 or qsz > 100000 or not (0 <= qni < len(names)) or not (0 <= qti < len(names)):
                break
            q2 = q + 24
            extra = 1
            val = None
            if qt == "StructProperty":
                extra = 25
            elif qt == "BoolProperty":
                extra = 2
                val = bool(e[q2])
            elif qt in ("EnumProperty", "ByteProperty"):
                extra = 9
                # EnumName FName (8) + 1 pad + value FName (8)
                val = nm(struct.unpack_from("<i", e, q2 + 9)[0])
            elif qt == "IntProperty":
                val = struct.unpack_from("<i", e, q2 + 1)[0]
            elif qt == "FloatProperty":
                val = round(struct.unpack_from("<f", e, q2 + 1)[0], 3)
            elif qt == "NameProperty":
                val = nm(struct.unpack_from("<i", e, q2 + 1)[0])
            fields[qn] = val
            q = q2 + extra + qsz
        if fields:
            typ = str(fields.get("Type", "")).split("::")[-1]
            out.append({
                "type": typ,
                "id": fields.get("Id", 0),
                "num": fields.get("Num", 0),
                "struct": sn,
            })
        else:
            break
    return out


def parse_int_array(off, size):
    if size < 4:
        return []
    cnt = struct.unpack_from("<i", e, off)[0]
    if cnt <= 0 or cnt * 4 + 4 > size or cnt > 1000:
        return []
    return list(struct.unpack_from("<%di" % cnt, e, off + 4))


def parse_dlg_array(off, size):
    """Read first ints/FNames of dialog-id struct arrays conservatively."""
    if size < 4:
        return []
    cnt = struct.unpack_from("<i", e, off)[0]
    if cnt <= 0 or cnt > 200:
        return []
    # Dialog rows are structs with an Id field; scan the payload for plausible small ints is
    # unsafe, so just keep count and raw size for now (detailed dialog parsing is separate).
    return {"count": cnt}


def parse_actions_array(off, size):
    """FinishedActions / OptionActions: ActionSetting array with Type/Id/Num."""
    return parse_requirement_array(off, size)


# find first row start
start = None
for k in range(0, min(len(e), 200000)):
    ni, _ = struct.unpack_from("<ii", e, k)
    if 0 <= ni < len(names) and re.fullmatch(r"\d{4,5}", names[ni]) and is_prop(k + 8):
        start = k
        break
if start is None:
    raise SystemExit("no row start found")

REQ_FIELDS = ["RequestRequirements", "FinishingRequirements",
              "OptionRequirements1", "OptionRequirements2", "OptionRequirements3",
              "OptionRequirements4", "OptionRequirements5"]
ACT_FIELDS = ["FinishedActions", "OptionActions1", "OptionActions2", "OptionActions3",
              "OptionActions4", "OptionActions5"]

p = start
out = {}
rows_parsed = 0
while p + 8 <= len(e):
    ni, _ = struct.unpack_from("<ii", e, p)
    rn = nm(ni)
    if not is_prop(p + 8):
        break
    props = {}
    p += 8
    while p + 24 <= len(e):
        ni2, _ = struct.unpack_from("<ii", e, p)
        ti, _ = struct.unpack_from("<ii", e, p + 8)
        size, _ = struct.unpack_from("<ii", e, p + 16)
        name, typ = nm(ni2), nm(ti)
        if name == "None":
            p += 8
            break
        if size < 0 or size > 4000000 or not (0 <= ni2 < len(names)) or not (0 <= ti < len(names)):
            p = len(e)
            break
        p3 = p + 24
        extra = 1
        val = None
        if typ == "StructProperty":
            extra = 25
        elif typ == "BoolProperty":
            extra = 2
            val = bool(e[p3])
        elif typ in ("EnumProperty", "ByteProperty"):
            extra = 9
            val = nm(struct.unpack_from("<i", e, p3 + 9)[0])
        elif typ == "IntProperty":
            val = struct.unpack_from("<i", e, p3 + 1)[0]
        elif typ == "FloatProperty":
            val = round(struct.unpack_from("<f", e, p3 + 1)[0], 3)
        elif typ == "NameProperty":
            val = nm(struct.unpack_from("<i", e, p3 + 1)[0])
        elif typ == "StrProperty":
            try:
                l = struct.unpack_from("<i", e, p3 + 1)[0]
                val = e[p3 + 5:p3 + 5 + l].decode("latin1", "replace")
            except Exception:
                val = ""
        elif typ == "TextProperty":
            try:
                ns, key, src, _ = read_ftext(p3 + 1)
                val = src or ""
            except Exception:
                val = ""
        elif typ == "SoftObjectProperty":
            val = read_soft_object(p3, extra + size)
        elif typ == "ArrayProperty":
            inn = nm(struct.unpack_from("<i", e, p3)[0])
            extra = 9
            off = p3 + extra
            if name in REQ_FIELDS:
                val = parse_requirement_array(off, size)
            elif name in ACT_FIELDS:
                val = parse_actions_array(off, size)
            elif name in ("RequestNPCIds", "FinishNPCIds", "ProcessingNPCIds"):
                val = parse_int_array(off, size)
            elif inn == "IntProperty":
                val = parse_int_array(off, size)
            elif name in ("RequestDlgs", "FinishingDlgs", "OptionDlgs1", "OptionDlgs2", "OptionDlgs3",
                          "OptionDlgs4", "OptionDlgs5", "ProcessingDlgs1", "ProcessingDlgs2",
                          "ProcessingDlgs3", "ProcessedDlgs1", "ProcessedDlgs2", "ProcessedDlgs3"):
                val = parse_dlg_array(off, size)
            else:
                val = {"inner": inn, "size": size}
        props[name] = val
        p = p3 + extra + size
    rows_parsed += 1
    qid = props.get("QuestId")
    if isinstance(qid, int):
        out[str(qid)] = {
            "row": rn,
            "qid": qid,
            "owner": props.get("OwnerQuestId", 0) or 0,
            "name": props.get("Name", "") or "",
            "desc": props.get("Descript", "") or "",
            "entry": props.get("EntryText", "") or "",
            "class": props.get("ClassFlag", ""),
            "type": props.get("QuestType", 0),
            "auto_req": props.get("bAutoRequest", False),
            "auto_fin": props.get("bAutoFinish", False),
            "map_name": props.get("MapName", "") or "",
            "blueprint": props.get("Blueprint", {}),
            "req_npc": props.get("RequestNPCIds", []) or [],
            "fin_npc": props.get("FinishNPCIds", []) or [],
            "req": props.get("RequestRequirements", []) or [],
            "fin_req": props.get("FinishingRequirements", []) or [],
            "opt_reqs": [props.get("OptionRequirements%d" % i, []) or [] for i in range(1, 6)],
            "opt_actions": [props.get("OptionActions%d" % i, []) or [] for i in range(1, 6)],
            "finished_actions": props.get("FinishedActions", []) or [],
            "request_dlgs": props.get("RequestDlgs", []),
            "finishing_dlgs": props.get("FinishingDlgs", []),
            "params": [props.get("Parameters%d" % i, "") for i in range(1, 6)],
        }

print("rows parsed", rows_parsed, "quests", len(out))
from collections import Counter
rc = Counter()
for q in out.values():
    for r in q["req"] + q["fin_req"]:
        rc[r["type"]] += 1
print("requirement types:", rc)
for qid in ("13401", "13405", "11701", "13201", "13501", "18001"):
    q = out.get(qid)
    print(qid, "req", q and q["req"], "fin_req", q and q["fin_req"], "map", q and q["map_name"],
          "bp", q and q["blueprint"])
json.dump(out, open(BASE / "quest_full.json", "w", encoding="utf-8"), ensure_ascii=False)
print("saved quest_full.json")