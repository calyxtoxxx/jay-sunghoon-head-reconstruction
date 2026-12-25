"""v7.3 S2 - GUI sculpting: brow shelf, glabella, upper orbital hood, infraorbital transition.
Calibrated FRONT view then THREE-QUARTER view; real viewport strokes via gui_ctl_v7; X symmetry ON."""
import sys, os, time, json, traceback
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from v7lib import *
from gui_ctl_v7 import BlenderGUI

g = BlenderGUI(workdir=JAY, log_path=os.path.join(JAY, 'logs', 's2_brow_orbit.json'))
try:
    launch(g, WORK_BLEND)
    s = Session(g)
    # ---------------- FRONT ----------------
    s.cur_view = 'front'; s.cur_W, s.cur_H = 825, 780
    s.view('front'); s.enter_sculpt(); s.ensure_symmetry(True)
    print('front frame', [round(v, 1) for v in s.frame], flush=True)
    s.shot('s2_00_front_before.png')
    s.set_brush('v', 'Draw'); s.ensure_symmetry(True); s.set_direction('ADD')
    plan = [
        (38, 0.30, [(452, 391), (480, 379), (512, 373), (545, 382)], 'brow shelf ridge ADD (pass 1)'),
        (32, 0.28, [(462, 386), (492, 377), (524, 375), (552, 386)], 'brow shelf ridge ADD (pass 2)'),
        (30, 0.26, [(474, 378), (506, 370), (540, 378)], 'brow arch crest ADD'),
        (34, 0.22, [(452, 404), (478, 398), (510, 397), (538, 402)], 'upper orbital hood ADD (between brow and lid crease)'),
        (40, 0.22, [(462, 448), (492, 452), (524, 446)], 'infraorbital support ADD (lower orbital transition into cheek)'),
        (24, 0.24, [(401, 388), (401, 394), (401, 399)], 'glabella bridge of brow ridge ADD'),
    ]
    for size, strength, pts, why in plan:
        s.set_fields(size=size, strength=strength)
        print('%-64s changed=%s' % (why, s.stroke(pts, dur=0.9, why=why)), flush=True); time.sleep(0.1)
    s.shot('s2_01_front_after_brow.png')
    s.set_brush('s', 'Smooth')
    for size, strength, pts, dur, why in [
        (48, 0.32, [(455, 386), (488, 377), (522, 373), (552, 383)], 1.0, 'Smooth brow ridge top blend'),
        (40, 0.30, [(462, 392), (492, 386), (524, 384), (548, 392)], 0.9, 'Smooth brow lower edge blend'),
        (44, 0.30, [(462, 447), (494, 451), (524, 445)], 0.9, 'Smooth infraorbital blend'),
    ]:
        s.set_fields(size=size, strength=strength)
        print('%-64s changed=%s' % (why, s.stroke(pts, dur=dur, why=why)), flush=True)
    s.nudge(); s.relock_frame('front done'); s.shot('s2_02_front_after.png')

    # ---------------- THREE-QUARTER ----------------
    s.view('threequarter'); s.cur_W, s.cur_H = 765, 735; s.relock_frame('tq')
    s.set_brush('v', 'Draw'); s.set_direction('ADD')
    for size, strength, pts, why in [
        (34, 0.26, [(352, 368), (378, 356), (404, 352)], 'TQ brow arch (near side, mirrored): ADD'),
        (34, 0.24, [(360, 374), (388, 362), (416, 358)], 'TQ brow ridge second pass ADD'),
    ]:
        s.set_fields(size=size, strength=strength)
        print('%-64s changed=%s' % (why, s.stroke(pts, dur=0.85, why=why)), flush=True); time.sleep(0.1)
    s.set_brush('s', 'Smooth'); s.set_fields(size=52, strength=0.32)
    print('%-64s changed=%s' % ('TQ brow blend', s.stroke([(350, 370), (380, 358), (410, 352), (436, 352)], dur=1.0, why='TQ brow ridge blend')), flush=True)
    s.nudge(); s.relock_frame('tq done'); s.shot('s2_03_tq_after.png')
    s.save(); s.snapshot('v73_s2_brow_orbit.blend')
    print('S2_DONE', flush=True)
except Exception:
    traceback.print_exc()
finally:
    g.close()
