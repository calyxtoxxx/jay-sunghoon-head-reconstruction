"""Stage 3b GUI sculpt: blend Stage 3a ridges (Smooth), then soft volume with Inflate and Draw.
Front calibrated view, X symmetry ON."""
import sys, os, time, json, traceback
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from v7lib import *
from gui_ctl_v7 import BlenderGUI

g = BlenderGUI(workdir=JAY, log_path=os.path.join(JAY, 'logs', 'stage3b_soften.json'))
try:
    launch(g, WORK_BLEND)
    s = Session(g); s.cur_view = 'front'; s.cur_W, s.cur_H = 825, 780
    s.view('front'); s.enter_sculpt()
    s.shot('s3b_00_front_before.png')
    # ---- Smooth: melt sharp Clay Strips edges into planes
    s.set_brush('s', 'Smooth'); s.ensure_symmetry(True); s.set_direction('DEFAULT') if False else None
    s.set_fields(size=105, strength=0.62)
    smooth_plan = [
        ([(374, 428), (380, 458), (384, 488), (376, 510)], 0.9, 'Smooth nasal wall ridge into cheek'),
        ([(374, 432), (381, 462), (384, 494)], 0.8, 'Smooth nasal wall ridge pass 2'),
        ([(520, 418), (552, 428), (574, 446)], 0.8, 'Smooth crow-feet / outer orbital crease'),
        ([(522, 444), (553, 449), (572, 455)], 0.8, 'Smooth lower orbital crease outward'),
        ([(452, 482), (498, 471), (555, 458)], 0.85, 'Smooth zygomatic strip line'),
        ([(458, 500), (512, 508), (562, 506)], 0.85, 'Smooth cheek fold upper'),
        ([(462, 524), (515, 534), (565, 530)], 0.85, 'Smooth cheek fold mid'),
        ([(468, 548), (508, 557), (540, 563)], 0.8, 'Smooth cheek fold lower'),
    ]
    for pts, dur, why in smooth_plan:
        print('%-45s changed=%s' % (why, s.stroke(pts, dur=dur, why=why)), flush=True)
    s.shot('s3b_01_front_after_smooth.png')
    # ---- Inflate: soft cheekbone & brow volume
    s.set_brush('i', 'Inflate'); s.ensure_symmetry(True); s.set_direction('ADD')
    s.set_fields(size=74, strength=0.30)
    print('%-45s changed=%s' % ('Inflate cheekbone body',
          s.stroke([(458, 480), (498, 470), (542, 460), (566, 455)], dur=0.95, why='Inflate malar/zygomatic volume')), flush=True)
    s.set_fields(size=52, strength=0.26)
    print('%-45s changed=%s' % ('Inflate brow ridge',
          s.stroke([(456, 388), (492, 379), (530, 378), (554, 386)], dur=0.85, why='Inflate brow ridge volume')), flush=True)
    s.shot('s3b_02_front_after_inflate.png')
    # ---- Draw ADD: lips volume back up, gentle philtrum
    s.set_brush('v', 'Draw'); s.ensure_symmetry(True); s.set_direction('ADD')
    s.set_fields(size=32, strength=0.34)
    print('%-45s changed=%s' % ('Draw upper lip ADD',
          s.stroke([(356, 576), (378, 570), (398, 568), (418, 570), (440, 576)], dur=0.85, why='Draw upper lip volume ADD')), flush=True)
    s.set_fields(size=30, strength=0.34)
    print('%-45s changed=%s' % ('Draw lower lip ADD',
          s.stroke([(366, 594), (384, 599), (398, 601), (414, 599), (430, 594)], dur=0.8, why='Draw lower lip volume ADD')), flush=True)
    s.nudge(); s.relock_frame('after stage3b')
    s.shot('s3b_03_front_after_stage3b.png')
    s.save(); s.snapshot('v7_s3b_soft_planes.blend')
    print('STAGE3B_DONE', flush=True)
except Exception:
    traceback.print_exc()
finally:
    g.close()
