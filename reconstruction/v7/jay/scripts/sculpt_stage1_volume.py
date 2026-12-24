"""Stage 1 GUI sculpt: volume & silhouette, FRONT view Grab pass (real mouse strokes)."""
import sys, os, time, json, shutil, traceback
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from v7lib import *
from gui_ctl_v7 import BlenderGUI

g = BlenderGUI(workdir=JAY, log_path=os.path.join(JAY, 'logs', 'stage1_volume.json'))
try:
    launch(g, WORK_BLEND)
    s = Session(g); s.cur_view = 'front'; s.cur_W, s.cur_H = 825, 780; s.calibrate()
    s.view('front')
    s.enter_sculpt()
    s.set_brush('g', 'Grab')
    info = s.set_fields(size=150, strength=0.70)
    print('after fields', json.dumps(info), flush=True)
    s.ensure_symmetry(True)
    s.shot('s1_00_front_before_grab.png')
    plan = [
        # (ref-pixel waypoints, duration, description)
        ([(606, 492), (594, 494), (582, 498)], 0.60, 'cheek side upper inward'),
        ([(609, 512), (596, 516), (581, 519)], 0.60, 'cheek side mid inward'),
        ([(592, 536), (580, 541), (567, 544)], 0.60, 'cheek/jaw side inward'),
        ([(568, 568), (559, 573), (550, 577)], 0.55, 'jaw mid inward'),
        ([(539, 604), (532, 607), (524, 611)], 0.55, 'jaw lower inward'),
        ([(452, 646), (443, 651), (432, 656)], 0.55, 'chin side narrow (mirrored)'),
        ([(592, 468), (586, 470), (578, 473)], 0.50, 'upper cheek/temple width reduce'),
    ]
    for pts, dur, why in plan:
        ok = s.stroke(pts, dur=dur, why=why)
        print('stroke', why, 'changed=', ok, flush=True)
        time.sleep(0.15)
    # chin tip: two short downward pulls at centre with smaller brush
    s.set_fields(size=110, strength=0.75)
    for i in range(2):
        ok = s.stroke([(398, 668), (398, 680), (398, 692)], dur=0.6, why='chin tip downward pull %d' % (i + 1))
        print('chin pull', i + 1, 'changed=', ok, flush=True)
    s.nudge(); s.frame = s.detect_frame()
    s.shot('s1_01_front_after_grab.png')
    s.blend_path = WORK_BLEND
    s.save(); s.snapshot('v7_s1_volume_grab.blend')
    # side view inspection + profile grab pass
    s.view('side'); s.cur_W, s.cur_H = 735, 780
    s.shot('s1_02_side_after_front_grab.png')
    print('STAGE1_PART1_DONE', flush=True)
except Exception:
    traceback.print_exc()
finally:
    g.close()
