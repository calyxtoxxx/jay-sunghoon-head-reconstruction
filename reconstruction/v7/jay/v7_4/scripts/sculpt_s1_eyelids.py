"""v7.4 S1 - GUI sculpting on the orbital region (Priority 1): reduce upper-lid rim puffiness/thickness,
improve upper-lid fold -> brow transition, lower lid + tear-trough transition, soften sharp canthal
joins, reduce heavy brow shelf / glabella.  FRONT then THREE-QUARTER, X symmetry ON; real GUI strokes."""
import sys, os, time, json, traceback
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from v7lib import *
from gui_ctl_v7 import BlenderGUI

g = BlenderGUI(workdir=JAY, log_path=os.path.join(JAY, 'logs', 's1_eyelids_brow.json'))
try:
    launch(g, WORK_BLEND)
    s = Session(g)
    # ---------------- FRONT ----------------
    s.cur_view = 'front'; s.cur_W, s.cur_H = 825, 780
    s.view('front'); s.enter_sculpt(); s.ensure_symmetry(True); s.shot('s1_00_front_before.png')
    s.set_brush('v', 'Draw'); s.ensure_symmetry(True); s.set_direction('SUBTRACT')
    for size, strength, pts, why in [
        (30, 0.22, [(452, 404), (476, 398), (506, 396), (532, 402)], 'upper-lid rim puffiness SUBTRACT pass 1'),
        (26, 0.18, [(460, 401), (482, 397), (508, 396), (530, 401)], 'upper-lid rim puffiness SUBTRACT pass 2'),
        (40, 0.22, [(456, 382), (488, 372), (522, 368), (552, 378)], 'heavy brow shelf SUBTRACT pass 1'),
        (34, 0.18, [(464, 378), (496, 370), (530, 370)], 'brow shelf SUBTRACT pass 2'),
        (28, 0.20, [(402, 392), (402, 397), (402, 401)], 'glabella heaviness SUBTRACT'),
    ]:
        s.set_fields(size=size, strength=strength)
        print('%-46s changed=%s' % (why, s.stroke(pts, dur=0.85, why=why)), flush=True); time.sleep(0.08)
    s.set_direction('ADD')
    for size, strength, pts, why in [
        (34, 0.16, [(452, 446), (476, 452), (504, 451)], 'lower-lid / tear-trough support ADD'),
        (28, 0.16, [(444, 390), (476, 382), (512, 378), (544, 386)], 'upper fold ridge lift ADD (natural fold)'),
    ]:
        s.set_fields(size=size, strength=strength)
        print('%-46s changed=%s' % (why, s.stroke(pts, dur=0.85, why=why)), flush=True); time.sleep(0.08)
    s.set_brush('s', 'Smooth')
    for size, strength, pts, dur, why in [
        (34, 0.36, [(452, 403), (478, 397), (508, 395), (532, 401)], 0.9, 'Smooth upper-lid rim'),
        (48, 0.38, [(450, 382), (480, 372), (512, 368), (546, 376)], 1.0, 'Smooth brow shelf / fold transition'),
        (40, 0.34, [(454, 443), (480, 448), (508, 447), (530, 441)], 0.9, 'Smooth lower lid'),
        (30, 0.42, [(442, 428), (448, 432), (452, 437)], 0.7, 'Smooth inner canthus join'),
        (30, 0.42, [(540, 422), (547, 426), (553, 431)], 0.7, 'Smooth outer canthus join'),
        (50, 0.34, [(402, 390), (399, 400), (402, 410)], 0.8, 'Smooth glabella blend'),
    ]:
        s.set_fields(size=size, strength=strength)
        print('%-46s changed=%s' % (why, s.stroke(pts, dur=dur, why=why)), flush=True)
    s.nudge(); s.relock_frame('front done'); s.shot('s1_01_front_after.png')

    # ---------------- THREE-QUARTER ----------------
    s.view('threequarter'); s.cur_view = 'threequarter'; s.cur_W, s.cur_H = 765, 735; s.relock_frame('tq')
    s.set_brush('v', 'Draw'); s.set_direction('SUBTRACT')
    for size, strength, pts, why in [
        (38, 0.22, [(352, 368), (386, 356), (422, 350), (452, 354)], 'TQ brow shelf SUBTRACT'),
        (28, 0.18, [(366, 384), (396, 374), (430, 372), (452, 378)], 'TQ upper-lid rim SUBTRACT'),
    ]:
        s.set_fields(size=size, strength=strength)
        print('%-46s changed=%s' % (why, s.stroke(pts, dur=0.85, why=why)), flush=True); time.sleep(0.08)
    s.set_brush('s', 'Smooth'); s.set_fields(size=48, strength=0.38)
    for pts, dur, why in [
        ([(356, 372), (388, 360), (422, 354), (452, 356)], 1.0, 'TQ brow shelf blend'),
        ([(364, 388), (394, 378), (430, 376), (454, 382)], 0.9, 'TQ lid-fold / brow transition blend'),
        ([(366, 432), (396, 438), (430, 436), (450, 430)], 0.9, 'TQ lower lid blend'),
        ([(340, 404), (346, 412), (352, 418)], 0.7, 'TQ inner canthus blend'),
    ]:
        print('%-46s changed=%s' % (why, s.stroke(pts, dur=dur, why=why)), flush=True)
    s.nudge(); s.relock_frame('tq done'); s.shot('s1_02_tq_after.png')
    s.save(); s.snapshot('v74_s1_eyelids.blend')
    print('S1_DONE', flush=True)
except Exception:
    traceback.print_exc()
finally:
    g.close()
