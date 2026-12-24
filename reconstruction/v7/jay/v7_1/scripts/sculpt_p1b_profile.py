"""v7.1 P1b - PROFILE sculpting session 2 (calibrated SIDE view): bring the nose tip / nasal base /
upper lip / lower lip contour onto the objective reference profile silhouette (row-by-row silhouette
diagnostics) and tuck the protruding lower chin contour back.  Real GUI Grab strokes, X symmetry ON."""
import sys, os, time, json, traceback
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from v7lib import *
from gui_ctl_v7 import BlenderGUI

g = BlenderGUI(workdir=JAY, log_path=os.path.join(JAY, 'logs', 'p1b_side_silhouette.json'))
try:
    launch(g, WORK_BLEND)
    s = Session(g); s.cur_view = 'side'; s.cur_W, s.cur_H = 735, 780
    s.view('side'); s.enter_sculpt(); s.set_brush('g', 'Grab'); s.ensure_symmetry(True)
    print('side frame', [round(v, 1) for v in s.frame], flush=True)
    s.shot('p1b_00_side_before.png')
    plan = [
        (46, 0.56, [(600, 496), (604, 496), (608, 496)], 'nose tip forward to reference contour'),
        (50, 0.55, [(591, 511), (596, 512), (601, 513)], 'nose tip underside / columella fill'),
        (56, 0.60, [(579, 521), (587, 522), (594, 522)], 'alar base / nasal base forward to reference contour'),
        (52, 0.50, [(566, 545), (572, 546), (577, 546)], 'upper lip top forward'),
        (60, 0.58, [(562, 557), (570, 558), (577, 558)], 'upper lip forward to reference contour'),
        (46, 0.52, [(553, 590), (559, 591), (565, 591)], 'lower lip forward to reference contour'),
        (70, 0.56, [(545, 660), (539, 662), (533, 663)], 'tuck lower chin contour back (side)'),
        (64, 0.50, [(539, 670), (534, 669), (530, 667)], 'chin bottom tuck up/back'),
    ]
    for size, strength, pts, why in plan:
        s.set_fields(size=size, strength=strength)
        ok = s.stroke(pts, dur=0.62, why=why)
        print('%-58s changed=%s' % (why, ok), flush=True); time.sleep(0.12)
    s.shot('p1b_01_side_after_grabs.png')
    s.set_brush('s', 'Smooth'); s.set_fields(size=44, strength=0.34)
    print('Smooth nasal base / lip top changed=%s' % s.stroke([(572, 532), (570, 542), (568, 552)], dur=0.8, why='Smooth nasal base - lip top transition'), flush=True)
    s.nudge(); s.relock_frame('after p1b')
    s.shot('p1b_02_side_after_smooth.png')
    s.save(); s.snapshot('v71_p1b_profile_silhouette.blend')
    print('P1B_DONE', flush=True)
except Exception:
    traceback.print_exc()
finally:
    g.close()
