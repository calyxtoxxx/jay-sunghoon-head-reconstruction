"""v7.1 P1e - PROFILE sculpting session 5: pull the recessed nasal-base / upper-lip-root contour forward
with Grab strokes STARTED ON THE CURRENT SURFACE (10 px inside the clay silhouette).  Real GUI input."""
import sys, os, time, json, traceback
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from v7lib import *
from gui_ctl_v7 import BlenderGUI

g = BlenderGUI(workdir=JAY, log_path=os.path.join(JAY, 'logs', 'p1e_side_nasalbase_forward.json'))
try:
    launch(g, WORK_BLEND)
    s = Session(g); s.cur_view = 'side'; s.cur_W, s.cur_H = 735, 780
    s.view('side'); s.enter_sculpt(); s.ensure_symmetry(True)
    s.set_brush('g', 'Grab'); s.set_fields(size=56, strength=0.58)
    s.shot('p1e_00_side_before.png')
    for size, strength, pts, why in [
        (56, 0.58, [(553, 528), (562, 529), (572, 529)], 'nasal base / upper lip root forward (Grab pass 1)'),
        (50, 0.52, [(552, 538), (561, 539), (570, 539)], 'upper lip top forward (Grab pass 2)'),
        (54, 0.54, [(552, 566), (560, 567), (568, 567)], 'upper lip / mouth corner forward'),
        (44, 0.48, [(549, 512), (556, 513), (562, 514)], 'columella underside small forward'),
    ]:
        s.set_fields(size=size, strength=strength)
        ok = s.stroke(pts, dur=0.62, why=why)
        print('%-52s changed=%s' % (why, ok), flush=True); time.sleep(0.12)
    s.shot('p1e_01_side_after_grabs.png')
    s.set_brush('s', 'Smooth'); s.set_fields(size=40, strength=0.32)
    print('Smooth changed=%s' % s.stroke([(566, 522), (565, 534), (563, 545)], dur=0.8, why='Smooth nasal base / upper lip transition'), flush=True)
    s.nudge(); s.relock_frame('after p1e')
    s.shot('p1e_02_side_after_smooth.png')
    s.save(); s.snapshot('v71_p1e_profile.blend')
    print('P1E_DONE', flush=True)
except Exception:
    traceback.print_exc()
finally:
    g.close()
