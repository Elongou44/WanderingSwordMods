#!/usr/bin/env python3
"""Parse UE4.27 cooked Quest_*.uasset/.uexp Kismet bytecode.

The UE4.27 cooked script stream uses 1-byte expression opcodes and serializes
variable/function references as index fields.  Instead of relying on a fully
aligned linear walk, this parser locates every call opcode inside each
UFunction's script payload, validates its import/FName target and parses the
arguments up to EX_EndFunctionParms (0x16).  This is robust for the Quest
blueprints even when an unrelated expression layout differs.

Output: quest_blueprint_logic.json
  row -> {
    "funcs": {function name: [calls...]},
    "calls": [{"func":..., "fn":..., "kind":..., "pos":..., "args":[...]}],
    "finish": [...], "jumps": [...], "checks": [...],
    "dlgs": [...], "seqs": [...], "npcs": [...], "exp_refs": [...]
  }
"""
import glob
import io
import json
import os
import struct
import sys

BASE = os.path.dirname(os.path.abspath(__file__))
UNPACK = os.path.join(BASE, "_quest_unpack")
OUT = os.path.join(BASE, "quest_blueprint_logic.json")

CMP_FUNCS = {
    "EqualEqual_ByteByte", "NotEqual_ByteByte",
    "EqualEqual_IntInt", "NotEqual_IntInt",
    "Greater_IntInt", "GreaterEqual_IntInt",
    "Less_IntInt", "LessEqual_IntInt",
    "EqualEqual_StrStr", "NotEqual_StrStr",
}
SKIP_FUNCS = {
    "ExecuteUbergraph", "GetDifficultyMode",
}


def read_fstring(b, p):
    n = struct.unpack_from('<i', b, p)[0]
    p += 4
    if n == 0:
        return '', p
    if n < 0:
        s = b[p:p + (-n) * 2].decode('utf-16le', 'replace').rstrip('\0')
        p += -n * 2
    else:
        s = b[p:p + n].decode('latin1', 'replace').rstrip('\0')
        p += n
    return s, p


def parse_package(uasset_path):
    u = open(uasset_path, 'rb').read()
    tag, legacy, leg3, ue4, lic = struct.unpack_from('<Iiiii', u, 0)
    p = 20
    ncv = struct.unpack_from('<i', u, p)[0]
    p += 4 + ncv * 20
    total = struct.unpack_from('<i', u, p)[0]
    p += 4
    folder, p = read_fstring(u, p)
    flags = struct.unpack_from('<I', u, p)[0]
    p += 4
    namecount, nameoff = struct.unpack_from('<ii', u, p)
    p += 8
    sop_count, sop_off = struct.unpack_from('<ii', u, p)
    p += 8
    exp_count, exp_off, imp_count, imp_off = struct.unpack_from('<iiii', u, p)
    names = []
    q = nameoff
    for _ in range(namecount):
        s, q = read_fstring(u, q)
        q += 4
        names.append(s)

    def fn(off):
        i, n = struct.unpack_from('<ii', u, off)
        base = names[i] if 0 <= i < len(names) else '?%d' % i
        return base if n == 0 else '%s_%d' % (base, n - 1)

    imports = []
    for k in range(imp_count):
        o = imp_off + 28 * k
        imports.append({
            'class_package': fn(o), 'class_name': fn(o + 8),
            'outer': struct.unpack_from('<i', u, o + 16)[0],
            'name': fn(o + 20),
        })
    exports = []
    for k in range(exp_count):
        o = exp_off + 104 * k
        class_idx, super_idx, template_idx, outer_idx = struct.unpack_from('<iiii', u, o)
        name = fn(o + 16)
        serial_size = struct.unpack_from('<i', u, o + 28)[0]
        serial_offset = struct.unpack_from('<i', u, o + 36)[0]
        exports.append({
            'idx': k + 1, 'class_idx': class_idx, 'super_idx': super_idx,
            'outer_idx': outer_idx, 'name': name,
            'size': serial_size, 'offset': serial_offset,
        })
    return u, names, imports, exports


def ref_name(ref, imports, exports):
    if ref < 0:
        i = -ref - 1
        if i < len(imports):
            return imports[i]['name']
        return '?imp%d' % (-ref)
    if 0 < ref <= len(exports):
        return exports[ref - 1]['name']
    return 'ref%d' % ref


def simp_arg(a):
    if not isinstance(a, dict):
        return a
    k = a.get('k')
    if k in ('int', 'float', 'byte'):
        return a.get('v')
    if k in ('str', 'name', 'obj', 'ustr'):
        v = a.get('v', '')
        if isinstance(v, str):
            v = v.rstrip('\0')
        return {'str': v}
    if k == 'bool':
        return bool(a.get('v'))
    if k == 'var':
        return {'var': a.get('name')}
    if k == 'call':
        return {'fn': a.get('fn'), 'args': [simp_arg(x) for x in a.get('args', [])]}
    if k == 'let':
        return {'let': [simp_arg(a.get('l')), simp_arg(a.get('r'))]}
    if k in ('struct', 'setarray', 'setcoll', 'collconst'):
        return {'k': k, 'elems': [simp_arg(x) for x in a.get('elems', [])]}
    return {'k': k}


class ArgParser:
    """Parses expression arguments starting exactly at a call's first argument."""

    def __init__(self, d, names, imports, exports):
        self.d = d
        self.names = names
        self.imports = imports
        self.exports = exports

    def name(self, idx, num=0):
        if 0 <= idx < len(self.names):
            s = self.names[idx]
            return s if num == 0 else '%s_%d' % (s, num - 1)
        return '?%d' % idx

    def expr(self, p, end, depth=0):
        if p >= end or depth > 30:
            return p, {'k': 'err'}
        op = self.d[p]
        p += 1
        if op in (0x00, 0x01, 0x02, 0x48):
            # token(1) + int32(1) + FName(8) + int32(1) = 17 bytes
            if p + 16 <= end:
                idx, num = struct.unpack_from('<ii', self.d, p + 4)
                p += 16
                return p, {'k': 'var', 'name': self.name(idx, num)}
        if op == 0x04:
            p, e = self.expr(p, end, depth + 1)
            return p, {'k': 'return', 'e': e}
        if op == 0x06:
            return p + 4, {'k': 'jump'}
        if op == 0x07:
            p, e = self.expr(p, end, depth + 1)
            return p + 4, {'k': 'jumpifnot', 'e': e}
        if op == 0x0B:
            return p, {'k': 'nothing'}
        if op in (0x0F, 0x14, 0x43, 0x44):
            p, a = self.expr(p, end, depth + 1)
            p, b = self.expr(p, end, depth + 1)
            return p, {'k': 'let', 'l': a, 'r': b}
        if op in (0x19, 0x1A):
            p, obj = self.expr(p, end, depth + 1)
            if p + 4 <= end:
                p += 4
            p, e = self.expr(p, end, depth + 1)
            return p, {'k': 'context', 'obj': obj, 'e': e}
        if op == 0x1B:  # virtual function
            if p + 8 > end:
                return p, {'k': 'err'}
            idx, num = struct.unpack_from('<ii', self.d, p)
            p += 8
            fname = self.name(idx, num)
            args = []
            while p < end and self.d[p] != 0x16:
                prev = p
                p, a = self.expr(p, end, depth + 1)
                args.append(a)
                if p <= prev:
                    break
            if p < end and self.d[p] == 0x16:
                p += 1
            return p, {'k': 'call', 'fn': fname, 'args': args}
        if op in (0x1C, 0x68):
            if p + 4 > end:
                return p, {'k': 'err'}
            ref = struct.unpack_from('<i', self.d, p)[0]
            p += 4
            fname = ref_name(ref, self.imports, self.exports)
            args = []
            while p < end and self.d[p] != 0x16:
                prev = p
                p, a = self.expr(p, end, depth + 1)
                args.append(a)
                if p <= prev:
                    break
            if p < end and self.d[p] == 0x16:
                p += 1
            return p, {'k': 'call', 'fn': fname, 'args': args}
        if op in (0x45, 0x46):
            if op == 0x45:
                if p + 8 > end:
                    return p, {'k': 'err'}
                idx, num = struct.unpack_from('<ii', self.d, p)
                p += 8
                fname = self.name(idx, num)
            else:
                ref = struct.unpack_from('<i', self.d, p)[0] if p + 4 <= end else 0
                p += 4
                fname = ref_name(ref, self.imports, self.exports)
            args = []
            while p < end and self.d[p] != 0x16:
                prev = p
                p, a = self.expr(p, end, depth + 1)
                args.append(a)
                if p <= prev:
                    break
            if p < end and self.d[p] == 0x16:
                p += 1
            return p, {'k': 'call', 'fn': 'local:' + fname, 'args': args}
        if op == 0x1D:
            v = struct.unpack_from('<i', self.d, p)[0] if p + 4 <= end else 0
            return p + 4, {'k': 'int', 'v': v}
        if op == 0x1E:
            v = struct.unpack_from('<f', self.d, p)[0] if p + 4 <= end else 0
            return p + 4, {'k': 'float', 'v': round(v, 4)}
        if op == 0x1F:
            q = self.d.find(b'\0', p, end)
            if q < 0:
                q = end - 1
            return q + 1, {'k': 'str', 'v': self.d[p:q].decode('latin1', 'replace')}
        if op == 0x20:
            v = struct.unpack_from('<i', self.d, p)[0] if p + 4 <= end else 0
            return p + 4, {'k': 'obj', 'v': ref_name(v, self.imports, self.exports)}
        if op == 0x21:
            if p + 8 > end:
                return p, {'k': 'err'}
            idx, num = struct.unpack_from('<ii', self.d, p)
            p += 8
            return p, {'k': 'name', 'v': self.name(idx, num)}
        if op == 0x22:
            return p + 12, {'k': 'rot'}
        if op == 0x23:
            return p + 12, {'k': 'vec'}
        if op == 0x24:
            return p + 1, {'k': 'byte', 'v': self.d[p] if p < end else 0}
        if op in (0x25, 0x26):
            return p, {'k': 'int', 'v': op - 0x25}
        if op == 0x27:
            return p, {'k': 'bool', 'v': True}
        if op == 0x28:
            return p, {'k': 'bool', 'v': False}
        if op == 0x29:
            return p + 4, {'k': 'text'}
        if op in (0x2A, 0x2D):
            return p, {'k': 'none'}
        if op == 0x2B:
            return p + 40, {'k': 'transform'}
        if op == 0x2C:
            return p + 1, {'k': 'int', 'v': self.d[p] if p < end else 0}
        if op == 0x2E:
            if p + 4 <= end:
                p += 4
            p, e = self.expr(p, end, depth + 1)
            return p, {'k': 'cast', 'e': e}
        if op == 0x2F:
            # struct const: struct ref/name + trailing byte + elements
            p += 8
            elems = []
            while p < end and self.d[p] != 0x30:
                prev = p
                p, e = self.expr(p, end, depth + 1)
                elems.append(e)
                if p <= prev:
                    break
            if p < end:
                p += 1
            return p, {'k': 'struct', 'elems': elems}
        if op == 0x30:
            return p, {'k': 'endstruct'}
        if op == 0x31:
            p, lv = self.expr(p, end, depth + 1)
            elems = []
            while p < end and self.d[p] != 0x32:
                prev = p
                p, e = self.expr(p, end, depth + 1)
                elems.append(e)
                if p <= prev:
                    break
            if p < end:
                p += 1
            return p, {'k': 'setarray', 'l': lv, 'elems': elems}
        if op == 0x32:
            return p, {'k': 'endarray'}
        if op == 0x34:
            n = struct.unpack_from('<i', self.d, p)[0] if p + 4 <= end else 0
            p += 4
            ln = max(0, min(n, (end - p) // 2))
            return p + ln * 2, {'k': 'ustr'}
        if op == 0x35:
            return p + 8, {'k': 'int64'}
        if op in (0x36, 0x37):
            return p + 8, {'k': 'num'}
        if op == 0x38:
            return p + 1, {'k': 'castop'}
        if op in (0x39, 0x3B):
            p, lv = self.expr(p, end, depth + 1)
            elems = []
            endop = 0x3A if op == 0x39 else 0x3C
            while p < end and self.d[p] != endop:
                prev = p
                p, e = self.expr(p, end, depth + 1)
                elems.append(e)
                if p <= prev:
                    break
            if p < end:
                p += 1
            return p, {'k': 'setcoll', 'elems': elems}
        if op in (0x3A, 0x3C, 0x3E, 0x40):
            return p, {'k': 'endcoll'}
        if op in (0x3D, 0x3F):
            while p < end and self.d[p] not in (0x3E, 0x40):
                prev = p
                p, e = self.expr(p, end, depth + 1)
                if p <= prev:
                    break
            if p < end:
                p += 1
            return p, {'k': 'collconst'}
        if op == 0x42:
            p += 4
            p, e = self.expr(p, end, depth + 1)
            return p, {'k': 'member', 'e': e}
        if op == 0x4C:
            return p + 4, {'k': 'pushflow'}
        if op == 0x4D:
            return p, {'k': 'popflow'}
        if op == 0x4E:
            p, e = self.expr(p, end, depth + 1)
            return p, {'k': 'computedjump', 'e': e}
        if op == 0x4F:
            p, e = self.expr(p, end, depth + 1)
            return p, {'k': 'popifnot', 'e': e}
        if op == 0x50:
            return p, {'k': 'break'}
        if op == 0x53:
            return p, {'k': 'end'}
        if op == 0x64:
            p, a = self.expr(p, end, depth + 1)
            p, b = self.expr(p, end, depth + 1)
            return p, {'k': 'letpersist', 'l': a, 'r': b}
        return p, {'k': 'unknown', 'op': op}


def _arg_sane(a, first=False):
    if isinstance(a, (int, float, str, bool)):
        return True
    if isinstance(a, dict):
        if 'var' in a:
            v = a['var']
            return bool(v) and '?' not in v and '/' not in v and len(v) <= 80
        if 'str' in a:
            s = a['str']
            return len(s) <= 160
        if 'fn' in a:
            fn = a.get('fn') or ''
            if '/' in fn or '?' in fn or len(fn) > 80:
                return False
            args = a.get('args') or []
            return len(args) <= 12 and all(_arg_sane(x) for x in args)
        k = a.get('k')
        if k == 'unknown':
            return first
        if k in ('struct', 'setarray', 'setcoll'):
            elems = a.get('elems') or []
            return len(elems) <= 12 and all(_arg_sane(x) for x in elems)
        return False
    return False


def parse_function_calls(e, names, imports, exports, st, end):
    ap = ArgParser(e, names, imports, exports)
    calls = []
    p = st
    while p < end:
        op = e[p]
        fn = None
        kind = None
        apos = None
        if op == 0x68 and p + 5 <= end:
            ref = struct.unpack_from('<i', e, p + 1)[0]
            if -len(imports) <= ref < 0:
                fn = ref_name(ref, imports, exports)
                kind = 'math'
                apos = p + 5
        elif op == 0x1C and p + 5 <= end:
            ref = struct.unpack_from('<i', e, p + 1)[0]
            if -len(imports) <= ref < 0:
                fn = ref_name(ref, imports, exports)
                kind = 'final'
                apos = p + 5
        elif op == 0x1B and p + 9 <= end:
            idx, num = struct.unpack_from('<ii', e, p + 1)
            if 0 <= idx < len(names):
                fn = names[idx] if num == 0 else '%s_%d' % (names[idx], num - 1)
                kind = 'virtual'
                apos = p + 9
        elif op in (0x45, 0x46):
            if op == 0x45 and p + 9 <= end:
                idx, num = struct.unpack_from('<ii', e, p + 1)
                if 0 <= idx < len(names):
                    fn = 'local:' + (names[idx] if num == 0 else '%s_%d' % (names[idx], num - 1))
                    kind = 'local'
                    apos = p + 9
            elif op == 0x46 and p + 5 <= end:
                ref = struct.unpack_from('<i', e, p + 1)[0]
                if -len(imports) <= ref < 0 or 0 < ref <= len(exports):
                    fn = 'local:' + ref_name(ref, imports, exports)
                    kind = 'local'
                    apos = p + 5
        if fn and kind:
            q = apos
            args = []
            ok = True
            steps = 0
            while q < end and e[q] != 0x16:
                prev = q
                try:
                    q, a = ap.expr(q, end)
                except Exception:
                    ok = False
                    break
                args.append(simp_arg(a))
                steps += 1
                if q <= prev or steps > 80:
                    ok = False
                    break
            if ok and q < end and e[q] == 0x16 and not any(isinstance(a, dict) and a.get('k') == 'err' for a in args):
                if (len(args) <= 12
                        and all(_arg_sane(a, first=(i == 0)) for i, a in enumerate(args))):
                    if fn not in ('Activate', 'IsValid', 'GetGameInstanceSubsystem', 'GetNPCManager'):
                        calls.append({'fn': fn, 'kind': kind, 'pos': p - st, 'args': args})
        p += 1
    return calls


def find_script_ranges(payload):
    """Candidate (start, end) of the Kismet script stream inside an export."""
    eos = payload.rfind(b'\x53')
    if eos < 0:
        return None
    starts = []
    for p in range(0, max(0, eos - 4)):
        if p + 4 > len(payload):
            break
        s = struct.unpack_from('<i', payload, p)[0]
        if s > 0 and p + 4 + s == eos + 1:
            starts.append(p + 4)
    if not starts:
        return None
    return starts[0], eos + 1


def parse_one(row):
    ua = os.path.join(UNPACK, 'Quest_%s.uasset' % row)
    ue = os.path.join(UNPACK, 'Quest_%s.uexp' % row)
    if not (os.path.exists(ua) and os.path.exists(ue)):
        return None
    u, names, imports, exports = parse_package(ua)
    e = open(ue, 'rb').read()
    ual = len(u)
    func_imp = next((i for i, x in enumerate(imports) if x.get('name') == 'Function'), None)
    func_ref = -(func_imp + 1) if func_imp is not None else None
    out = {'funcs': {}, 'calls': [], 'jumps': [], 'finish': [], 'checks': [],
           'dlgs': [], 'seqs': [], 'npcs': [], 'maps': []}
    for x in exports:
        if func_ref is not None and x['class_idx'] != func_ref:
            continue
        off = x['offset'] - ual
        size = x['size']
        if off < 0 or off + size > len(e):
            continue
        payload = e[off:off + size]
        rng = find_script_ranges(payload)
        if not rng:
            continue
        st, en = off + rng[0], off + rng[1]
        calls = parse_function_calls(e, names, imports, exports, st, en)
        if not calls:
            continue
        for c in calls:
            c['func'] = x['name']
        out['funcs'][x['name']] = calls
        out['calls'].extend(calls)
    # derive structured highlights from calls
    for c in out['calls']:
        fn = c['fn']
        args = c['args']
        if fn == 'JumpStep':
            ints = [a for a in args if isinstance(a, int)]
            if ints:
                out['jumps'].append({'func': c['func'], 'args': ints})
        elif fn == 'FinishQuest':
            out['finish'].append({'func': c['func'], 'kind': 'FinishQuest', 'args': args})
        elif fn in CMP_FUNCS:
            # record comparisons that mention a GetQuestStep result
            flat = json.dumps(args, ensure_ascii=False)
            if 'GetQuestStep' in flat:
                out['checks'].append({'func': c['func'], 'fn': fn, 'args': args})
        elif fn == 'GetQuestStep':
            ints = [a for a in args if isinstance(a, int)]
            if ints:
                out['checks'].append({'func': c['func'], 'fn': fn, 'args': ints})
        elif fn in ('OpenDlg', 'OpenRequestDlg'):
            out['dlgs'].append(args)
        elif fn == 'PlaySequence':
            out['seqs'].append(args)
        elif fn in ('HealthNPCById', 'ChangeFightMap'):
            out['npcs'].append(args)
    return out


def main():
    rows = sorted(
        int(os.path.basename(p)[6:-7])
        for p in glob.glob(os.path.join(UNPACK, 'Quest_*.uasset'))
        if os.path.basename(p)[6:-7].isdigit()
    )
    result = {}
    for i, row in enumerate(rows):
        try:
            r = parse_one(str(row))
        except Exception as ex:
            print('ERR', row, ex)
            continue
        if r and r['calls']:
            result[str(row)] = r
    json.dump(result, open(OUT, 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':'))
    total_calls = sum(len(v['calls']) for v in result.values())
    print('rows parsed:', len(result), 'rows with calls:', sum(1 for v in result.values() if v['calls']),
          'calls:', total_calls, 'wrote', OUT)


if __name__ == '__main__':
    if len(sys.argv) > 1 and sys.argv[1] == '--test':
        sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')
        for r in ('12571', '12437'):
            print('====', r)
            x = parse_one(r)
            for c in x['calls']:
                print(c['func'], c['fn'], c['args'])
        sys.exit()
    main()