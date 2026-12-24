"""v7.1 P2a - THREE-QUARTER sculpting session 1 (calibrated threequarter view, real GUI input):
repair the perioral / nasolabial ridges created by the side-view profile strokes, relax the muzzle
and chin lumps with Smooth, then start soft TQ shaping (cheek hollow SUBTRACT, zygomatic Inflate).
X symmetry ON; all strokes are real viewport drags."""
import sys, os, time, json, traceback
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from v7lib import *
from gui_ctl_v7 import BlenderGUI

g = BlenderGUI(workdir=JAY, log_path=os.path.join(JAY, 'logs', 'p2a_tq_repair.json'))
try:
    launch(g, WORK_BLEND)
    s = Session(g); s.cur_view = 'threequarter'; s.cur_W, s.cur_H = 765, 735
    s.view('threequarter'); s.enter_sculpt(); s.ensure_symmetry(True)
    print('tq frame', [round(v, 1) for v in s.frame], flush=True)
    s.shot('p2a_00_tq_before.png')
    # ---- A. Smooth the perioral / nasolabial ridges and chin lump
    s.set_brush('s', 'Smooth'); s.ensure_symmetry(True); s.set_fields(size=100, strength=0.64)
    smooth_plan = [
        ([(410, 520), (450, 528), (495, 532), (545, 522)], 1.0, 'Smooth across lips / upper muzzle'),
        ([(420, 540), (465, 550), (510, 552), (550, 540)], 1.0, 'Smooth across lower lip / mouth'),
        ([(448, 492), (462, 515), (470, 545), (474, 578)], 0.9, 'Smooth down nose base - philtrum - lip'),
        ([(432, 490), (427, 518), (430, 545), (438, 560)], 0.9, 'Smooth near nasolabial groove'),
        ([(432, 495), (428, 522), (433, 548)], 0.9, 'Smooth near nasolabial groove pass 2'),
        ([(440, 590), (468, 606), (500, 604), (520, 590)], 0.85, 'Smooth chin lumps'),
        ([(415, 505), (455, 512), (500, 515), (545, 505)], 1.0, 'Smooth muzzle upper pass 2'),
    ]
    for pts, dur, why in smooth_plan:
        ok = s.stroke(pts, dur=dur, why=why)
        print('%-44s changed=%s' % (why, ok), flush=True); time.sleep(0.1)
    s.shot('p2a_01_tq_after_smooth.png')
    # ---- B. soft TQ shaping: buccal hollow SUBTRACT + zygomatic Inflate
    s.set_brush('v', 'Draw'); s.ensure_symmetry(True); s.set_direction('SUBTRACT'); s.set_fields(size=72, strength=0.30)
    for i, pts in enumerate([[(312, 505), (352, 520), (398, 522)], [(330, 530), (368, 545), (408, 545)]]):
        ok = s.stroke(pts, dur=0.9, why='Draw SUBTRACT buccal hollow (TQ near cheek) pass %d' % (i + 1))
        print('TQ buccal hollow %d changed=%s' % (i + 1, ok), flush=True)
    s.set_brush('i', 'Inflate'); s.ensure_symmetry(True); s.set_direction('ADD'); s.set_fields(size=68, strength=0.32)
    ok = s.stroke([(328, 468), (368, 458), (412, 450), (440, 448)], dur=1.0, why='Inflate zygomatic prominence (TQ near cheekbone)')
    print('TQ zygomatic inflate changed=%s' % ok, flush=True)
    s.nudge(); s.relock_frame('after p2a'); s.shot('p2a_02_tq_after_shape.png')
    s.save(); s.snapshot('v71_p2a_tq_repair.blend')
    print('P2A_DONE', flush=True)
except Exception:
    traceback.print_exc()
finally:
    g.close()
