"""v7.3 S5 - GUI sculpting: lips (volume, cupid's bow, corners), chin pad, mentolabial crease, jaw border,
gonial angle, jowl reduction (priority 5).  FRONT -> SIDE -> THREE-QUARTER; real GUI strokes, X symmetry ON."""
import sys, os, time, json, traceback
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from v7lib import *
from gui_ctl_v7 import BlenderGUI

g = BlenderGUI(workdir=JAY, log_path=os.path.join(JAY, 'logs', 's5_jaw_chin_lips.json'))
try:
    launch(g, WORK_BLEND)
    s = Session(g)
    # ---------------- FRONT ----------------
    s.view('front'); s.cur_view = 'front'; s.cur_W, s.cur_H = 825, 780; s.relock_frame('front')
    s.enter_sculpt(); s.ensure_symmetry(True); s.shot('s5_00_front_before.png')
    s.set_brush('v', 'Draw'); s.set_direction('ADD')
    plan = [
        (28, 0.30, [(398, 569), (389, 566), (379, 568), (366, 574)], 'front: upper lip ADD with cupid-bow (centre->corner, mirrored)'),
        (32, 0.30, [(398, 592), (388, 596), (378, 598), (366, 596)], 'front: lower lip ADD (centre->corner, mirrored)'),
        (22, 0.26, [(364, 573), (356, 571), (348, 568)], 'front: mouth corner lift ADD (subtle)'),
        (40, 0.24, [(398, 641), (389, 648), (381, 652)], 'front: chin pad ADD'),
        (40, 0.24, [(548, 572), (520, 600), (488, 626), (456, 648)], 'front: mandible border ADD (mirrored)'),
        (46, 0.20, [(452, 500), (446, 520), (436, 536)], 'front: nasolabial / buccal transition ADD (soft)'),
    ]
    for size, strength, pts, why in plan:
        s.set_fields(size=size, strength=strength)
        print('%-76s changed=%s' % (why, s.stroke(pts, dur=0.9, why=why)), flush=True); time.sleep(0.08)
    s.set_brush('s', 'Smooth')
    for size, strength, pts, dur, why in [
        (38, 0.28, [(360, 579), (380, 576), (398, 574)], 0.8, 'front: upper lip top blend'),
        (44, 0.30, [(520, 598), (488, 624), (458, 646)], 0.95, 'front: mandible border blend'),
        (50, 0.30, [(452, 500), (444, 520), (434, 536)], 0.9, 'front: nasolabial/buccal blend'),
    ]:
        s.set_fields(size=size, strength=strength)
        print('%-76s changed=%s' % (why, s.stroke(pts, dur=dur, why=why)), flush=True)
    s.nudge(); s.relock_frame('front done'); s.shot('s5_01_front_after.png')

    # ---------------- SIDE ----------------
    s.view('side'); s.cur_view = 'side'; s.cur_W, s.cur_H = 735, 780; s.relock_frame('side')
    s.set_brush('v', 'Draw'); s.set_direction('ADD')
    for size, strength, pts, why in [
        (36, 0.22, [(545, 620), (550, 616), (556, 612)], 'side: soften mentolabial crease (Draw ADD, local)'),
        (34, 0.20, [(545, 636), (551, 639), (558, 640)], 'side: chin pad forward/support (Draw ADD)'),
    ]:
        s.set_fields(size=size, strength=strength)
        print('%-76s changed=%s' % (why, s.stroke(pts, dur=0.8, why=why)), flush=True); time.sleep(0.08)
    s.set_brush('s', 'Smooth')
    for size, strength, pts, dur, why in [
        (44, 0.34, [(548, 610), (551, 620), (552, 630)], 0.9, 'side: mentolabial blend'),
        (66, 0.34, [(506, 566), (530, 596), (542, 630)], 0.95, 'side: jaw/cheek lower blend'),
    ]:
        s.set_fields(size=size, strength=strength)
        print('%-76s changed=%s' % (why, s.stroke(pts, dur=dur, why=why)), flush=True)
    s.nudge(); s.relock_frame('side done'); s.shot('s5_02_side_after.png')

    # ---------------- THREE-QUARTER ----------------
    s.view('threequarter'); s.cur_view = 'threequarter'; s.cur_W, s.cur_H = 765, 735; s.relock_frame('tq')
    s.shot('s5_03_tq_before.png')
    s.set_brush('v', 'Draw'); s.set_direction('ADD')
    plan = [
        (40, 0.26, [(286, 528), (318, 562), (358, 590), (402, 614), (438, 628)], 'TQ: mandible border ADD'),
        (40, 0.24, [(262, 512), (282, 530), (300, 552)], 'TQ: gonial angle ADD (near side, mirrored)'),
        (38, 0.24, [(400, 527), (428, 534), (456, 530)], 'TQ: upper lip ADD'),
        (38, 0.26, [(408, 546), (434, 552), (460, 548)], 'TQ: lower lip ADD'),
        (42, 0.22, [(444, 590), (456, 606), (470, 618)], 'TQ: chin pad ADD'),
    ]
    for size, strength, pts, why in plan:
        s.set_fields(size=size, strength=strength)
        print('%-76s changed=%s' % (why, s.stroke(pts, dur=0.9, why=why)), flush=True); time.sleep(0.08)
    s.set_direction('SUBTRACT'); s.set_fields(size=66, strength=0.22)
    print('%-76s changed=%s' % ('TQ: jowl plane SUBTRACT', s.stroke([(342, 560), (376, 578), (406, 590)], dur=0.9, why='TQ Draw SUBTRACT jowl plane')), flush=True)
    s.set_brush('s', 'Smooth')
    for size, strength, pts, dur, why in [
        (60, 0.32, [(300, 548), (340, 576), (384, 598), (420, 612)], 1.0, 'TQ jawline blend'),
        (48, 0.30, [(404, 532), (436, 538), (462, 534)], 0.85, 'TQ lip line blend'),
        (52, 0.30, [(350, 556), (380, 574), (404, 586)], 0.9, 'TQ jowl blend'),
    ]:
        s.set_fields(size=size, strength=strength)
        print('%-76s changed=%s' % (why, s.stroke(pts, dur=dur, why=why)), flush=True)
    s.nudge(); s.relock_frame('tq done'); s.shot('s5_04_tq_after.png')
    s.save(); s.snapshot('v73_s5_jaw_chin_lips.blend')
    print('S5_DONE', flush=True)
except Exception:
    traceback.print_exc()
finally:
    g.close()
