"""Build VigorFree_P.pak: fishing costs 0 + consult (请教) JingLi cost/requirement 0.

BP_ConsultSystem_Base bytecode contains two float literals:
  5171:  60.0  (JingLi >= 60 requirement)
  8507: -60.0  (JingLi - 60 deduction)
Both are zeroed in the Skills/BP script uexp; Skills.uexp data table is included unchanged
for consistency with the original VigorFree pak layout.
"""
import os, struct, shutil, repak

BASE = os.path.dirname(os.path.abspath(__file__))
os.chdir(BASE)

src = bytearray(open('bp_BP_ConsultSystem_Base.uexp', 'rb').read())
for off, expect in ((5171, 60.0), (8507, -60.0)):
    got = struct.unpack_from('<f', src, off + 1)[0]
    assert abs(got - expect) < 1e-6, (off, got)
    struct.pack_into('<f', src, off + 1, 0.0)
open('BP_ConsultSystem_Base_new.uexp', 'wb').write(src)

out_dir = 'pakroot_vigor'
os.makedirs(out_dir, exist_ok=True)
# Fishing (existing free fishing)
shutil.copyfile('tables/Fishing.uasset', os.path.join(out_dir, 'Fishing.uasset'))
shutil.copyfile('Fishing_new.uexp', os.path.join(out_dir, 'Fishing.uexp'))
# Consult system blueprint
shutil.copyfile('bp_BP_ConsultSystem_Base.uasset', os.path.join(out_dir, 'BP_ConsultSystem_Base.uasset'))
shutil.copyfile('BP_ConsultSystem_Base_new.uexp', os.path.join(out_dir, 'BP_ConsultSystem_Base.uexp'))

old = repak.PakBuilder().reader('VigorFree_P.pak')
ver = old.version
out = 'VigorFree_P.pak'
if os.path.exists(out):
    shutil.copyfile(out, 'backup/VigorFree_P.pak.consult_backup')
w = repak.PakBuilder().writer(out, version=ver, mount_point='../../../')
for name in ('Fishing.uasset', 'Fishing.uexp'):
    w.write_file('Wandering_Sword/Content/JH/Tables/' + name, open(os.path.join(out_dir, name), 'rb').read())
for name in ('BP_ConsultSystem_Base.uasset', 'BP_ConsultSystem_Base.uexp'):
    w.write_file('Wandering_Sword/Content/JH/Core/GameSystem/' + name, open(os.path.join(out_dir, name), 'rb').read())
w.write_index()
print('built', out, os.path.getsize(out))
r = repak.PakBuilder().reader(out)
print('files:', r.files())
print('consult floats:', [struct.unpack_from('<f', open('BP_ConsultSystem_Base_new.uexp','rb').read(), o+1)[0] for o in (5171,8507)])