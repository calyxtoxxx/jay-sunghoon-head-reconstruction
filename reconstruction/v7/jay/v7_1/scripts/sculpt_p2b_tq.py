"""v7.1 P2b - THREE-QUARTER sculpting session 2 (calibrated threequarter view, real GUI input):
cheek fullness (Draw SUBTRACT hollow), zygomatic prominence (Inflate), midface support (Draw ADD),
jaw transition (Draw SUBTRACT + ADD jawline), chin pad, lip volume restore, temple / upper-face width
(Grab).  X symmetry ON."""
import sys, os, time, json, traceback
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from v7lib import *
from gui_ctl_v7 import BlenderGUI

g = BlenderGUI(workdir=JAY, log_path=os.path.join(JAY, 'logs', 'p2b_tq_shape.json'))
try:
    launch(g, WORK_BLEND)
    s = Session(g); s.cur_view = 'threequarter'; s.cur_W, s.cur_H = 765, 735
    s.view('threequarter'); s.enter_sculpt(); s.ensure_symmetry(True)
    s.shot('p2b_00_tq_before.png')

    # ---- Grab: temple / upper-face width and upper cranium rounding
    s.set_brush('g', 'Grab'); s.ensure_symmetry(True)
    for size, strength, pts, why in [
        (120, 0.50, [(232, 290), (238, 292), (244, 294)], 'temple width reduce (near side, mirrored)'),
        (116, 0.50, [(240, 320), (246, 322), (252, 324)], 'temple lower width reduce'),
        (140, 0.46, [(290, 205), (297, 207), (304, 210)], 'upper cranium side rounding reduce'),
        (130, 0.42, [(257, 258), (263, 260), (269, 262)], 'cranium mid-side rounding reduce'),
    ]:
        s.set_fields(size=size, strength=strength)
        print('%-46s changed=%s' % (why, s.stroke(pts, dur=0.65, why=why)), flush=True); time.sleep(0.1)
    s.shot('p2b_01_tq_after_temple_grabs.png')

    # ---- Draw SUBTRACT: buccal hollow + jaw-side plane
    s.set_brush('v', 'Draw'); s.ensure_symmetry(True); s.set_direction('SUBTRACT')
    s.set_fields(size=76, strength=0.30)
    for i, pts in enumerate([[(305, 500), (345, 520), (390, 528), (425, 525)], [(330, 542), (370, 556), (405, 560)]]):
        print('buccal hollow %d changed=%s' % (i + 1, s.stroke(pts, dur=0.95, why='TQ buccal hollow SUBTRACT pass %d' % (i + 1))), flush=True)
    s.set_fields(size=70, strength=0.24)
    print('jaw side plane   changed=%s' % s.stroke([(332, 575), (372, 596), (410, 610)], dur=0.9, why='TQ jaw-side plane SUBTRACT'), flush=True)
    s.shot('p2b_02_tq_after_hollow.png')

    # ---- Draw ADD: midface support, jawline, chin pad, lips
    s.set_direction('ADD'); s.set_fields(size=62, strength=0.24)
    print('midface support  changed=%s' % s.stroke([(360, 490), (400, 488), (435, 484)], dur=0.85, why='TQ midface (malar/paranasal) support ADD'), flush=True)
    s.set_fields(size=46, strength=0.28)
    print('jawline ADD      changed=%s' % s.stroke([(286, 530), (318, 565), (360, 595), (406, 620), (440, 634)], dur=1.1, why='TQ mandible border ADD'), flush=True)
    s.set_fields(size=44, strength=0.24)
    print('chin pad ADD     changed=%s' % s.stroke([(452, 600), (466, 618), (478, 626)], dur=0.7, why='TQ chin pad ADD'), flush=True)
    s.set_fields(size=38, strength=0.28)
    print('upper lip ADD    changed=%s' % s.stroke([(432, 527), (462, 533), (495, 533), (522, 526)], dur=0.9, why='TQ upper lip volume ADD'), flush=True)
    print('lower lip ADD    changed=%s' % s.stroke([(442, 546), (468, 552), (497, 552), (518, 545)], dur=0.9, why='TQ lower lip volume ADD'), flush=True)

    # ---- Inflate: zygomatic prominence
    s.set_brush('i', 'Inflate'); s.ensure_symmetry(True); s.set_direction('ADD'); s.set_fields(size=62, strength=0.34)
    print('zygomatic Inflate changed=%s' % s.stroke([(322, 466), (362, 454), (408, 444), (446, 440)], dur=1.0, why='TQ zygomatic prominence Inflate'), flush=True)
    # ---- Smooth: chin notch + lip edges blend
    s.set_brush('s', 'Smooth'); s.ensure_symmetry(True); s.set_fields(size=56, strength=0.42)
    print('chin notch smooth changed=%s' % s.stroke([(438, 632), (462, 641), (486, 634)], dur=0.8, why='TQ chin notch smooth'), flush=True)
    s.set_fields(size=48, strength=0.30)
    print('lip blend         changed=%s' % s.stroke([(438, 538), (470, 543), (500, 542), (520, 535)], dur=0.8, why='TQ lip line blend smooth'), flush=True)
    s.nudge(); s.relock_frame('after p2b'); s.shot('p2b_03_tq_after_shape.png')
    s.save(); s.snapshot('v71_p2b_tq_shape.blend')
    print('P2B_DONE', flush=True)
except Exception:
    traceback.print_exc()
finally:
    g.close()
