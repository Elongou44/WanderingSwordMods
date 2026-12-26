#!/usr/bin/env python3
"""Generic DataTable (.uasset + .uexp) parser for the game's condition tables.

Writes:
  npc_talks.json   <- NPCTalks.uexp
  global_triggers.json <- GlobalTrigger.uexp
  trigger_dlgs.json <- TriggerDlgs.uexp
  quest_dlgs.json  <- QuestDlgs.uexp (dialog text content; large)
"""
import json
import pathlib
import struct

BASE = pathlib.Path(__file__).resolve().parent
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
    off += 4
    flen = struct.unpack_from("<i", d, off)[0]
    off += 4 + flen
    off += 4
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


def parse_table(name, max_rows=100000):
    names = load_names(BASE / (name + ".uasset"))
    e = open(BASE / (name + ".uexp"), "rb").read()
    N = len(names)

    def nm(i):
        return names[i] if 0 <= i < N else "?%d" % i

    def valid_prop(p):
        if p + 24 > len(e):
            return False
        ni, _ = struct.unpack_from("<ii", e, p)
        ti, _ = struct.unpack_from("<ii", e, p + 8)
        return 0 <= ni < N and 0 <= ti < N and nm(ti) in PROP_TYPES

    def read_ftext(p, size):
        try:
            p0 = p + 1
            hist = e[p0 + 4]
            if hist != 0:
                return ""
            q = p0 + 5

            def rf(q):
                l = struct.unpack_from("<i", e, q)[0]
                q += 4
                if l == 0:
                    return "", q
                if l < 0:
                    n = -l
                    return e[q:q + n * 2].decode("utf-16le", "replace").rstrip("\x00"), q + n * 2
                return e[q:q + l].decode("latin1", "replace").rstrip("\x00"), q + l

            _, q = rf(q)
            _, q = rf(q)
            src, q = rf(q)
            return src
        except Exception:
            return ""

    def parse_props(p, end, depth=0):
        out = {}
        while p + 24 <= end:
            ni, _ = struct.unpack_from("<ii", e, p)
            ti, _ = struct.unpack_from("<ii", e, p + 8)
            sz, _ = struct.unpack_from("<ii", e, p + 16)
            pname, ptype = nm(ni), nm(ti)
            if pname == "None":
                return out, p + 8, True
            if not (0 <= ni < N and 0 <= ti < N) or sz < 0 or sz > 4000000:
                return out, p, False
            p2 = p + 24
            extra = 1
            val = None
            if ptype == "StructProperty":
                sname = nm(struct.unpack_from("<i", e, p2)[0])
                extra = 25
                sub, _, _ = parse_props(p2 + 25, min(p2 + 25 + sz, end), depth + 1)
                val = {"struct": sname, "fields": sub}
            elif ptype == "ArrayProperty":
                inn = nm(struct.unpack_from("<i", e, p2)[0])
                extra = 9
                off = p2 + 9
                cnt = struct.unpack_from("<i", e, off)[0] if off + 4 <= len(e) else 0
                val = {"inner": inn, "count": cnt, "size": sz}
                if off + 4 <= len(e) and 0 < cnt <= 10000:
                    aend = min(off + sz, end)
                    if inn == "StructProperty":
                        arr = []
                        ap = off + 4
                        # Element format: full StructProperty tag list per element
                        ok = True
                        for _ in range(cnt):
                            if ap + 24 > aend or not valid_prop(ap):
                                ok = False
                                break
                            ati = struct.unpack_from("<i", e, ap + 8)[0]
                            asz = struct.unpack_from("<i", e, ap + 16)[0]
                            if nm(ati) != "StructProperty" or asz < 0 or asz > 4000000:
                                ok = False
                                break
                            ap2 = ap + 24
                            asn = nm(struct.unpack_from("<i", e, ap2)[0])
                            sub, _, _ = parse_props(ap2 + 25, min(ap2 + 25 + asz, aend), depth + 1)
                            arr.append({"struct": asn, "fields": sub})
                            ap = ap2 + 25 + asz
                        if ok or arr:
                            val["items"] = arr
                    elif inn == "IntProperty":
                        if cnt * 4 + 4 <= sz:
                            val["items"] = list(struct.unpack_from("<%di" % cnt, e, off + 4))
                    elif inn == "TextProperty":
                        # skip detailed text parsing
                        pass
            elif ptype in ("EnumProperty", "ByteProperty"):
                en = nm(struct.unpack_from("<i", e, p2)[0])
                extra = 9
                val = nm(struct.unpack_from("<i", e, p2 + 9)[0])
            elif ptype == "IntProperty":
                val = struct.unpack_from("<i", e, p2 + 1)[0]
            elif ptype == "FloatProperty":
                val = round(struct.unpack_from("<f", e, p2 + 1)[0], 3)
            elif ptype == "BoolProperty":
                extra = 2
                val = bool(e[p2])
            elif ptype == "NameProperty":
                val = nm(struct.unpack_from("<i", e, p2 + 1)[0])
            elif ptype == "StrProperty":
                try:
                    l = struct.unpack_from("<i", e, p2 + 1)[0]
                    val = e[p2 + 5:p2 + 5 + l].decode("latin1", "replace")
                except Exception:
                    val = ""
            elif ptype == "TextProperty":
                val = read_ftext(p2, sz)
            out[pname] = {"type": ptype, "value": val}
            p = p2 + extra + sz
        return out, p, False

    # find first row: FName key + valid property list ending in None
    start = None
    for p in range(0, min(len(e), 20000)):
        if p + 8 > len(e) or not valid_prop(p + 8):
            continue
        ni = struct.unpack_from("<i", e, p)[0]
        no = struct.unpack_from("<i", e, p + 4)[0]
        if not (0 <= ni < N) or no != 0:
            continue
        sub, nxt, ended = parse_props(p + 8, len(e))
        if ended and len(sub) > 0:
            start = p
            break
    if start is None:
        print(name, "no row start")
        return {}

    rows = {}
    p = start
    while p + 8 <= len(e) and len(rows) < max_rows:
        ni, no = struct.unpack_from("<ii", e, p)
        key = nm(ni)
        if not (0 <= ni < N) or no != 0 or not valid_prop(p + 8):
            break
        sub, nxt, ended = parse_props(p + 8, len(e))
        if not sub or not ended:
            break
        rows[key] = sub
        p = nxt
    print(name, "rows", len(rows), "end", hex(p), "len", len(e))
    return rows


def simplify(obj):
    """Turn {'type':..., 'value':...} trees into plain values for inspection."""
    if isinstance(obj, dict) and set(obj.keys()) == {"type", "value"}:
        v = obj["value"]
        if obj["type"] == "StructProperty" and isinstance(v, dict):
            return simplify(v.get("fields", {}))
        if isinstance(v, dict) and "items" in v:
            return [simplify(x) for x in v["items"]]
        if isinstance(v, dict) and v.get("count", 0) == 0:
            return []
        return v
    if isinstance(obj, dict):
        return {k: simplify(v) for k, v in obj.items()}
    if isinstance(obj, list):
        return [simplify(x) for x in obj]
    return obj


if __name__ == "__main__":
    for name, outname in [
        ("NPCTalks", "npc_talks.json"),
        ("GlobalTrigger", "global_triggers.json"),
        ("TriggerDlgs", "trigger_dlgs.json"),
        ("QuestDlgs", "quest_dlgs.json"),
    ]:
        rows = parse_table(name)
        json.dump(simplify(rows), open(BASE / outname, "w", encoding="utf-8"), ensure_ascii=False)
        print("saved", outname)