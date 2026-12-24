"""Stage 4a GUI sculpt (correction loop 1): sharpen Jay-specific planes after render comparison.
Front calibrated view, X symmetry ON: Grab (alae, chin, outer eye corners), Draw ADD (nose bridge/tip,
lips, jawline), Draw SUBTRACT (buccal hollow), Inflate (brow)."""
import sys, os, time, json, traceback
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from v7lib import *
from gui_ctl_v7 import BlenderGUI

g = BlenderGUI(workdir=JAY, log_path=os.path.join(JAY, 'logs', 'stage4a_correct.json'))
try:
    launch(g, WORK_BLEND)
    s = Session(g); s.cur_view = 'front'; s.cur_W, s.cur_H = 825, 780
    s.view('front'); s.enter_sculpt()
    s.shot('s4a_00_front_before.png')

    # ---- Grab: alar pinch, outer eye corner lift, chin shape ----
    s.set_brush('g', 'Grab'); s.ensure_symmetry(True); s.set_fields(size=38, strength=0.78)
    for i in range(2):
        print('alae pinch %d changed=%s' % (i + 1, s.stroke([(447, 521), (441, 520), (435, 519)], dur=0.5, why='alar pinch inward pass %d' % (i + 1))), flush=True)
    s.set_fields(size=46, strength=0.62)
    print('outer eye corner changed=%s' % s.stroke([(510, 424), (516, 421), (522, 417)], dur=0.45, why='lift outer eye corner (sharper almond)'), flush=True)
    print('outer eye lower changed=%s' % s.stroke([(512, 440), (518, 436), (524, 432)], dur=0.45, why='tighten outer lower lid corner'), flush=True)
    s.set_fields(size=72, strength=0.58)
    print('chin side widen changed=%s' % s.stroke([(430, 670), (438, 667), (446, 664)], dur=0.5, why='widen/smooth chin side (less pointed)'), flush=True)
    print('chin tip shorten changed=%s' % s.stroke([(398, 684), (398, 680), (398, 676)], dur=0.45, why='shorten chin tip'), flush=True)

    # ---- Draw ADD: nose bridge + tip, lips, jawline ----
    s.set_brush('v', 'Draw'); s.ensure_symmetry(True); s.set_direction('ADD')
    s.set_fields(size=30, strength=0.42)
    print('bridge 1 changed=%s' % s.stroke([(398, 420), (398, 444), (399, 468), (399, 492)], dur=0.9, why='Draw bridge ridge ADD pass 1'), flush=True)
    print('bridge 2 changed=%s' % s.stroke([(398, 438), (398, 462), (399, 486), (399, 498)], dur=0.8, why='Draw bridge ridge ADD pass 2'), flush=True)
    s.set_fields(size=26, strength=0.42)
    print('tip changed=%s' % s.stroke([(398, 497), (398, 505), (398, 513)], dur=0.5, why='Draw nose tip ADD'), flush=True)
    s.set_fields(size=32, strength=0.42)
    print('upper lip changed=%s' % s.stroke([(356, 575), (378, 569), (398, 567), (420, 569), (442, 575)], dur=0.9, why='Draw upper lip volume ADD'), flush=True)
    print('lower lip changed=%s' % s.stroke([(366, 594), (384, 599), (398, 601), (414, 599), (430, 594)], dur=0.85, why='Draw lower lip volume ADD'), flush=True)
    s.set_fields(size=44, strength=0.34)
    print('jawline changed=%s' % s.stroke([(552, 566), (526, 596), (492, 626), (458, 650)], dur=1.0, why='Draw mandible border ADD'), flush=True)
    s.shot('s4a_01_front_after_add_subtract_before_hollow.png')

    # ---- Draw SUBTRACT: buccal hollow (lean cheek) ----
    s.set_direction('SUBTRACT'); s.set_fields(size=66, strength=0.42)
    print('hollow 1 changed=%s' % s.stroke([(540, 512), (505, 532), (474, 550)], dur=0.85, why='Draw buccal hollow SUBTRACT pass 1'), flush=True)
    print('hollow 2 changed=%s' % s.stroke([(522, 540), (494, 556), (468, 570)], dur=0.8, why='Draw buccal hollow SUBTRACT pass 2'), flush=True)

    # ---- Inflate brow ridge ----
    s.set_brush('i', 'Inflate'); s.ensure_symmetry(True); s.set_direction('ADD')
    s.set_fields(size=48, strength=0.30)
    print('brow inflate changed=%s' % s.stroke([(452, 389), (488, 379), (526, 377), (552, 386)], dur=0.9, why='Inflate brow ridge'), flush=True)
    s.shot('s4a_02_front_after_corrections.png')
    s.nudge(); s.relock_frame('after stage4a')
    s.save(); s.snapshot('v7_s4a_corrected_front.blend')
    print('STAGE4A_DONE', flush=True)
except Exception:
    traceback.print_exc()
finally:
    g.close()
