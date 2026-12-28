"""Assemble the recovery delivery report metrics. python gen_report.py <delivery_dir> <work_dir>
Reads verification JSONs produced by the Blender steps and writes reports/delivery_manifest.json with hashes + sizes.
"""
import sys, os, json, hashlib
D, W = sys.argv[1], sys.argv[2]
def sha(p):
    h = hashlib.sha256()
    with open(p, 'rb') as f:
        for b in iter(lambda: f.read(1 << 20), b''): h.update(b)
    return h.hexdigest().upper()
man = {'files': {}}
for rel in ['Sunghoon_Recovery_FaceFit_V1.blend', 'Sunghoon_Recovery_FaceFit_V1.glb', 'textures/SUNGHOON_RECOVERY_SKIN_ATLAS.jpg']:
    p = os.path.join(D, rel)
    if os.path.exists(p): man['files'][rel] = {'bytes': os.path.getsize(p), 'sha256': sha(p)}
src = r'F:\jhcse\jay\sunghoon\Sunghoon_HANDS_ON_FINAL.blend'
if os.path.exists(src): man['source_checkpoint'] = {'path': src, 'bytes': os.path.getsize(src), 'sha256': sha(src)}
for name in ['verify_blend.json', 'verify_glb.json', 'bake_stats.json']:
    for base in (os.path.join(D, 'reports'), W, os.path.join(W, 'bake')):
        p = os.path.join(base, name)
        if os.path.exists(p):
            man[name] = json.load(open(p)); break
json.dump(man, open(os.path.join(D, 'reports', 'delivery_manifest.json'), 'w'), indent=1)
print(json.dumps(man['files'], indent=1))
