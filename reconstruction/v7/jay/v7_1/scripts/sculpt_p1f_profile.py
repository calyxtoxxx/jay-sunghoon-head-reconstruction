"""v7.1 P1f - PROFILE sculpting session 6 (calibrated SIDE view): stronger brow / glabella reduction and
forehead-brow transition blend.  Real GUI Grab + Smooth strokes, X symmetry ON."""
import sys, os, time, json, traceback
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from v7lib import *
from gui_ctl_v7 import BlenderGUI

g = BlenderGUI(workdir=JAY, log_path=os.path.join(JAY, 'logs', 'p1f_side_brow.json'))
try:
    launch(g, WORK_BLEND)
    s = Session(g); s.cur_view = 'side'; s.cur_W, s.cur_H = 735, 780
    s.view('side'); s.enter_sculpt(); s.ensure_symmetry(True)
    s.set_brush('g', 'Grab'); s.shot('p1f_00_side_before.png')
    for size, strength, pts, why in [
        (116, 0.60, [(578, 338), (567, 339), (556, 341)], 'brow / glabella back (large Grab pass 1)'),
        (92, 0.56, [(566, 347), (558, 348), (550, 349)], 'glabella back (Grab pass 2)'),
        (102, 0.50, [(572, 314), (565, 315), (558, 316)], 'frontal brow-top back'),
    ]:
        s.set_fields(size=size, strength=strength)
        print('%-46s changed=%s' % (why, s.stroke(pts, dur=0.68, why=why)), flush=True); time.sleep(0.12)
    s.shot('p1f_01_side_after_brow_grabs.png')
    s.set_brush('s', 'Smooth')
    for size, strength, pts, why in [
        (78, 0.44, [(562, 296), (569, 320), (566, 345), (556, 366)], 'Smooth forehead-brow-glabella transition'),
        (58, 0.36, [(568, 360), (575, 376), (579, 390)], 'Smooth brow to nasion root'),
    ]:
        s.set_fields(size=size, strength=strength)
        print('%-46s changed=%s' % (why, s.stroke(pts, dur=1.0, why=why)), flush=True)
    s.nudge(); s.relock_frame('after p1f'); s.shot('p1f_02_side_after_smooth.png')
    s.save(); s.snapshot('v71_p1f_profile.blend')
    print('P1F_DONE', flush=True)
except Exception:
    traceback.print_exc()
finally:
    g.close()
