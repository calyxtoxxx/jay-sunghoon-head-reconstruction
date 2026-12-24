"""v7.1 P1a - PROFILE sculpting session 1 (calibrated SIDE view, corrected reference alignment):
nasal-base / subnasale pull-back, nose tip preserved/forward, upper lip back, lower lip & philtrum trim.
All strokes are real GUI viewport drags (X symmetry ON); every stroke is checksum-verified."""
import sys, os, time, json, traceback
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from v7lib import *
from gui_ctl_v7 import BlenderGUI

g = BlenderGUI(workdir=JAY, log_path=os.path.join(JAY, 'logs', 'p1a_side_profile.json'))
try:
    launch(g, WORK_BLEND)
    s = Session(g); s.cur_view = 'side'; s.cur_W, s.cur_H = 735, 780
    s.view('side'); s.enter_sculpt(); s.set_brush('g', 'Grab'); s.ensure_symmetry(True)
    print('side frame', [round(v, 1) for v in s.frame], flush=True)
    s.shot('p1a_00_side_before.png')
    plan = [
        (60, 0.62, [(584, 519), (575, 520), (566, 520)], 'nasal base / subnasale pull-back pass 1'),
        (48, 0.58, [(574, 520), (566, 520), (558, 521)], 'nasal base / subnasale pull-back pass 2'),
        (46, 0.60, [(598, 496), (603, 496), (608, 497)], 'nose tip forward (preserve tip position)'),
        (68, 0.56, [(568, 556), (558, 557), (549, 558)], 'upper lip projection back pass 1'),
        (52, 0.50, [(558, 556), (552, 557), (546, 558)], 'upper lip projection back pass 2 (local)'),
        (44, 0.50, [(560, 531), (554, 532), (550, 532)], 'philtrum back slightly'),
        (50, 0.50, [(556, 590), (551, 591), (546, 591)], 'lower lip back slightly'),
    ]
    for size, strength, pts, why in plan:
        s.set_fields(size=size, strength=strength)
        ok = s.stroke(pts, dur=0.62, why=why)
        print('%-50s changed=%s' % (why, ok), flush=True); time.sleep(0.12)
    s.shot('p1a_01_side_after_grabs.png')
    s.set_brush('s', 'Smooth'); s.set_fields(size=44, strength=0.38)
    print('Smooth nasal base -> philtrum changed=%s' % s.stroke([(566, 517), (560, 527), (558, 540)], dur=0.8, why='Smooth nasal base / philtrum transition'), flush=True)
    s.set_fields(size=52, strength=0.34)
    print('Smooth lip top changed=%s' % s.stroke([(566, 540), (560, 552), (556, 566)], dur=0.8, why='Smooth lip top / philtrum transition'), flush=True)
    s.nudge(); s.relock_frame('after p1a')
    s.shot('p1a_02_side_after_smooth.png')
    s.save(); s.snapshot('v71_p1a_profile_nasal_lip.blend')
    print('P1A_DONE', flush=True)
except Exception:
    traceback.print_exc()
finally:
    g.close()
