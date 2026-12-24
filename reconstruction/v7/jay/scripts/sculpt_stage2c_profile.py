"""Stage 2b GUI sculpt: second side-profile Grab pass with strokes started INSIDE the surface
(current surface u minus 12 ref-px) and dragged to the reference target profile."""
import sys, os, time, json, traceback
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from v7lib import *
from gui_ctl_v7 import BlenderGUI

g = BlenderGUI(workdir=JAY, log_path=os.path.join(JAY, 'logs', 'stage2c_profile.json'))
try:
    launch(g, WORK_BLEND)
    s = Session(g); s.cur_view = 'side'; s.cur_W, s.cur_H = 735, 780; s.calibrate()
    s.cur_view='side'; s.cur_W,s.cur_H=735,780
    s.view('side'); s.enter_sculpt(); s.set_brush('g', 'Grab'); s.ensure_symmetry(True)
    print('side frame', [round(v,1) for v in s.frame], flush=True)
    s.shot('s2c_00_side_before.png')
    plan = [
        # size, strength, waypoints, description
        (120, 0.60, [(548, 244), (557, 244), (566, 244)], 'forehead top forward'),
        (110, 0.55, [(564, 270), (560, 270), (555, 270)], 'forehead upper back'),
        (115, 0.62, [(574, 291), (567, 291), (560, 291)], 'forehead mid back'),
        (112, 0.68, [(588, 322), (574, 322), (560, 322)], 'brow top / frontal bossing back'),
        (118, 0.68, [(584, 350), (571, 351), (558, 352)], 'glabella back'),
        (56, 0.68, [(594, 497), (599, 497), (604, 497)], 'nose tip forward'),
        (56, 0.72, [(587, 516), (571, 517), (555, 517)], 'subnasale / nasal base pull back (pass 1)'),
        (54, 0.66, [(583, 518), (570, 519), (556, 519)], 'subnasale pull back (pass 2)'),
        (100, 0.68, [(560, 548), (548, 549), (536, 550)], 'upper lip top back'),
        (100, 0.68, [(562, 560), (550, 561), (538, 562)], 'upper lip back'),
        (82, 0.62, [(549, 590), (542, 591), (536, 591)], 'lower lip back'),
        (78, 0.62, [(545, 607), (536, 609), (527, 610)], 'lip under / mentolabial back'),
        (98, 0.60, [(542, 630), (534, 631), (527, 632)], 'chin front back'),
        (92, 0.56, [(542, 642), (536, 643), (530, 644)], 'chin lower back'),
    ]
    for size, strength, pts, why in plan:
        s.set_fields(size=size, strength=strength)
        ok = s.stroke(pts, dur=0.62, why=why)
        print('%-45s changed=%s' % (why, ok), flush=True)
        time.sleep(0.12)
    s.nudge(); s.frame = s.detect_frame()
    s.shot('s2c_01_side_after_profile.png')
    s.save(); s.snapshot('v7_s2c_profile.blend')
    print('STAGE2C_DONE', flush=True)
except Exception:
    traceback.print_exc()
finally:
    g.close()
