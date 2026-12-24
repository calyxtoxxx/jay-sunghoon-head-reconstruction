"""v7.1 P1c - PROFILE sculpting session 3 (calibrated SIDE view): finish nose underside/alar-base,
upper lip corner and lower lip contour; reduce brow/glabella projection ~6 mm; smooth the
forehead-brow-nasion transition.  Real GUI Grab + Smooth strokes, X symmetry ON."""
import sys, os, time, json, traceback
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from v7lib import *
from gui_ctl_v7 import BlenderGUI

g = BlenderGUI(workdir=JAY, log_path=os.path.join(JAY, 'logs', 'p1c_side_brow_nose.json'))
try:
    launch(g, WORK_BLEND)
    s = Session(g); s.cur_view = 'side'; s.cur_W, s.cur_H = 735, 780
    s.view('side'); s.enter_sculpt(); s.set_brush('g', 'Grab'); s.ensure_symmetry(True)
    s.shot('p1c_00_side_before.png')
    plan = [
        ('g', 46, 0.56, [(598, 496), (603, 496), (607, 496)], 'nose tip forward to reference tip contour'),
        ('g', 48, 0.56, [(586, 511), (592, 512), (598, 513)], 'nose underside / columella forward'),
        ('g', 54, 0.58, [(570, 521), (577, 522), (584, 522)], 'alar base / nasal base forward (pass 1)'),
        ('g', 50, 0.52, [(550, 566), (557, 567), (563, 567)], 'mouth / upper lip corner contour forward'),
        ('g', 46, 0.52, [(544, 590), (551, 591), (558, 591)], 'lower lip forward to reference contour'),
        ('g', 84, 0.55, [(582, 338), (574, 339), (566, 340)], 'brow / glabella projection back (pass 1)'),
        ('g', 64, 0.50, [(568, 343), (562, 344), (557, 346)], 'glabella projection back (pass 2)'),
        ('g', 92, 0.46, [(572, 288), (568, 289), (564, 289)], 'forehead mid back slightly'),
    ]
    for brush, size, strength, pts, why in plan:
        if brush != 'g':
            s.set_brush(brush, 'Grab')
        s.set_fields(size=size, strength=strength)
        ok = s.stroke(pts, dur=0.62, why=why)
        print('%-52s changed=%s' % (why, ok), flush=True); time.sleep(0.12)
    s.shot('p1c_01_side_after_grabs.png')
    s.set_brush('s', 'Smooth')
    for size, strength, pts, dur, why in [
        (72, 0.42, [(566, 300), (573, 324), (570, 348), (560, 370)], 1.0, 'Smooth forehead-brow-glabella transition'),
        (56, 0.36, [(574, 362), (581, 378), (584, 392)], 0.85, 'Smooth brow to nasion-root transition'),
        (42, 0.32, [(570, 532), (568, 544), (566, 552)], 0.8, 'Smooth nasal base - upper lip transition'),
    ]:
        s.set_fields(size=size, strength=strength)
        print('%-52s changed=%s' % (why, s.stroke(pts, dur=dur, why=why)), flush=True)
    s.nudge(); s.relock_frame('after p1c')
    s.shot('p1c_02_side_after_smooth.png')
    s.save(); s.snapshot('v71_p1c_profile.blend')
    print('P1C_DONE', flush=True)
except Exception:
    traceback.print_exc()
finally:
    g.close()
