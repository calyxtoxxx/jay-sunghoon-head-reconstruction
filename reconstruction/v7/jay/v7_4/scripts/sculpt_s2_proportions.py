"""v7.4 S2 - GUI sculpting: face proportion corrections (Priority 2) with X symmetry ON, followed by
controlled asymmetric corrections (Priority 4, X symmetry OFF).  Views: front -> side -> threequarter.
Real GUI strokes; the hair collection is separate and untouched by body sculpting."""
import sys, os, time, json, traceback
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from v7lib import *
from gui_ctl_v7 import BlenderGUI

g = BlenderGUI(workdir=JAY, log_path=os.path.join(JAY, 'logs', 's2_proportions_asym.json'))
try:
    launch(g, WORK_BLEND)
    s = Session(g)
    # ================= FRONT (symmetric) =================
    s.cur_view = 'front'; s.cur_W, s.cur_H = 825, 780
    s.view('front'); s.enter_sculpt(); s.ensure_symmetry(True); s.shot('s2_00_front_before.png')
    s.set_brush('g', 'Grab')
    for size, strength, pts, why in [
        (140, 0.42, [(430, 182), (430, 189), (430, 196)], 'front: crown top slightly lower'),
        (116, 0.42, [(548, 286), (541, 288), (533, 290)], 'front: upper-face / skull width reduce'),
        (108, 0.42, [(578, 336), (571, 338), (564, 340)], 'front: temple width reduce'),
        (72, 0.42, [(552, 577), (558, 578), (563, 579)], 'front: jaw side slightly wider (less pinched lower face)'),
        (60, 0.40, [(430, 656), (438, 658), (446, 660)], 'front: chin side slightly wider'),
    ]:
        s.set_fields(size=size, strength=strength)
        print('%-66s changed=%s' % (why, s.stroke(pts, dur=0.65, why=why)), flush=True); time.sleep(0.08)
    s.set_brush('v', 'Draw'); s.set_direction('SUBTRACT')
    for size, strength, pts, why in [
        (36, 0.20, [(456, 384), (488, 375), (522, 372), (552, 382)], 'front: brow shelf projection reduce'),
        (28, 0.20, [(430, 514), (438, 522), (432, 530)], 'front: alar flare reduce (mirrored)'),
    ]:
        s.set_fields(size=size, strength=strength)
        print('%-66s changed=%s' % (why, s.stroke(pts, dur=0.85, why=why)), flush=True); time.sleep(0.08)
    s.set_direction('ADD')
    for size, strength, pts, why in [
        (22, 0.24, [(398, 505), (398, 511), (398, 516)], 'front: nose tip definition ADD'),
        (64, 0.18, [(470, 532), (482, 548), (492, 562)], 'front: cheek hollow soften ADD (mirrored)'),
        (28, 0.22, [(398, 568), (389, 566), (379, 568), (366, 574)], 'front: upper lip / cupid bow ADD'),
        (30, 0.22, [(398, 592), (388, 596), (378, 598), (366, 596)], 'front: lower lip volume ADD'),
    ]:
        s.set_fields(size=size, strength=strength)
        print('%-66s changed=%s' % (why, s.stroke(pts, dur=0.85, why=why)), flush=True); time.sleep(0.08)
    s.set_brush('s', 'Smooth')
    for size, strength, pts, dur, why in [
        (46, 0.34, [(454, 384), (486, 375), (520, 371), (550, 380)], 0.95, 'front: brow shelf blend'),
        (60, 0.38, [(548, 580), (526, 604), (498, 626)], 0.95, 'front: jaw side blend'),
        (62, 0.38, [(414, 660), (432, 662), (452, 656)], 0.85, 'front: chin side blend'),
        (44, 0.28, [(432, 518), (438, 524), (440, 530)], 0.8, 'front: alar / nose side blend'),
        (44, 0.28, [(472, 534), (482, 548), (490, 560)], 0.85, 'front: cheek hollow blend'),
    ]:
        s.set_fields(size=size, strength=strength)
        print('%-66s changed=%s' % (why, s.stroke(pts, dur=dur, why=why)), flush=True)
    s.nudge(); s.relock_frame('front done'); s.shot('s2_01_front_after.png')

    # ================= SIDE (symmetric) =================
    s.view('side'); s.cur_view = 'side'; s.cur_W, s.cur_H = 735, 780; s.relock_frame('side'); s.ensure_symmetry(True)
    s.set_brush('g', 'Grab'); s.set_fields(size=150, strength=0.46)
    print('%-66s changed=%s' % ('side: crown top down', s.stroke([(470, 140), (470, 147), (470, 154)], dur=0.65, why='side: crown top down (cranium height)')), flush=True)
    s.set_brush('v', 'Draw'); s.set_direction('SUBTRACT'); s.set_fields(size=26, strength=0.20)
    print('%-66s changed=%s' % ('side: dorsal convexity shave', s.stroke([(584, 434), (588, 452), (594, 468)], dur=0.85, why='side: nasal bridge convexity shave SUBTRACT')), flush=True)
    s.set_fields(size=24, strength=0.18)
    print('%-66s changed=%s' % ('side: bulbous tip top reduce', s.stroke([(598, 488), (602, 491), (605, 494)], dur=0.7, why='side: bulbous tip top reduce SUBTRACT')), flush=True)
    s.set_direction('ADD'); s.set_fields(size=22, strength=0.22)
    print('%-66s changed=%s' % ('side: tip point define', s.stroke([(606, 497), (610, 498), (614, 499)], dur=0.65, why='side: nose tip point define ADD')), flush=True)
    s.set_fields(size=34, strength=0.20)
    print('%-66s changed=%s' % ('side: chin pad / mentolabial', s.stroke([(544, 632), (550, 636), (556, 638)], dur=0.75, why='side: chin pad support ADD')), flush=True)
    s.set_brush('s', 'Smooth'); s.set_fields(size=42, strength=0.32)
    for pts, dur, why in [
        ([(546, 610), (550, 618), (552, 627)], 0.8, 'side: mentolabial blend'),
        ([(578, 430), (586, 452), (594, 470)], 0.85, 'side: nasal bridge blend'),
    ]:
        print('%-66s changed=%s' % (why, s.stroke(pts, dur=dur, why=why)), flush=True)
    s.nudge(); s.relock_frame('side done'); s.shot('s2_02_side_after.png')

    # ================= THREE-QUARTER (symmetric) =================
    s.view('threequarter'); s.cur_view = 'threequarter'; s.cur_W, s.cur_H = 765, 735; s.relock_frame('tq'); s.ensure_symmetry(True)
    s.set_brush('g', 'Grab')
    for size, strength, pts, why in [
        (140, 0.42, [(262, 240), (270, 244), (278, 248)], 'TQ: cranium mid-side rounding reduce'),
        (118, 0.42, [(252, 290), (260, 294), (268, 297)], 'TQ: temple / upper-face width reduce'),
    ]:
        s.set_fields(size=size, strength=strength)
        print('%-66s changed=%s' % (why, s.stroke(pts, dur=0.65, why=why)), flush=True); time.sleep(0.08)
    s.set_brush('v', 'Draw'); s.set_direction('ADD')
    for size, strength, pts, why in [
        (64, 0.18, [(326, 522), (360, 540), (396, 546)], 'TQ: cheek hollow soften ADD'),
        (34, 0.24, [(402, 527), (430, 534), (456, 530)], 'TQ: upper lip ADD'),
        (36, 0.26, [(408, 546), (434, 552), (458, 548)], 'TQ: lower lip ADD'),
        (40, 0.24, [(288, 530), (320, 564), (360, 592), (402, 616), (436, 630)], 'TQ: mandible border ADD'),
    ]:
        s.set_fields(size=size, strength=strength)
        print('%-66s changed=%s' % (why, s.stroke(pts, dur=0.9, why=why)), flush=True); time.sleep(0.08)
    s.set_direction('SUBTRACT'); s.set_fields(size=60, strength=0.20)
    print('%-66s changed=%s' % ('TQ: jowl plane SUBTRACT', s.stroke([(344, 562), (376, 580), (404, 592)], dur=0.85, why='TQ: jowl plane SUBTRACT')), flush=True)
    s.set_brush('i', 'Inflate'); s.set_direction('ADD'); s.set_fields(size=56, strength=0.24)
    print('%-66s changed=%s' % ('TQ: zygomatic prominence', s.stroke([(326, 466), (362, 456), (400, 448), (432, 444)], dur=0.9, why='TQ: zygomatic prominence Inflate')), flush=True)
    s.set_brush('s', 'Smooth'); s.set_fields(size=96, strength=0.48)
    for pts, dur, why in [
        ([(306, 480), (344, 498), (386, 504)], 0.95, 'TQ: cheek plane lump blend'),
        ([(272, 286), (288, 262), (302, 240)], 0.95, 'TQ: temple-cranium blend'),
    ]:
        print('%-66s changed=%s' % (why, s.stroke(pts, dur=dur, why=why)), flush=True)
    s.set_fields(size=56, strength=0.30)
    for pts, dur, why in [
        ([(300, 548), (340, 574), (384, 596), (420, 610)], 0.95, 'TQ: jawline blend'),
        ([(412, 538), (436, 542), (458, 536)], 0.8, 'TQ: lip line blend'),
    ]:
        print('%-66s changed=%s' % (why, s.stroke(pts, dur=dur, why=why)), flush=True)
    s.nudge(); s.relock_frame('tq done'); s.shot('s2_03_tq_after.png')
    s.save(); s.snapshot('v74_s2_proportions.blend')

    # ================= CONTROLLED ASYMMETRY (X symmetry OFF; front view) =================
    s.view('front'); s.cur_view = 'front'; s.cur_W, s.cur_H = 825, 780; s.relock_frame('front')
    s.ensure_symmetry(False)
    s.set_brush('v', 'Draw'); s.set_direction('ADD')
    for size, strength, pts, why in [
        (30, 0.18, [(512, 371), (530, 374), (546, 380), (558, 386)], 'ASYM: subject-left (+X) outer brow slightly higher / arched (as in reference)'),
        (24, 0.16, [(282, 401), (300, 397), (322, 399), (336, 404)], 'ASYM: subject-right (-X) upper lid slightly lower -> slightly narrower eye opening (reference asymmetry)'),
        (22, 0.18, [(444, 574), (451, 570), (457, 566)], 'ASYM: subject-left (+X) mouth corner slightly lifted'),
    ]:
        s.set_fields(size=size, strength=strength)
        print('%-66s changed=%s' % (why, s.stroke(pts, dur=0.8, why=why)), flush=True); time.sleep(0.08)
    s.set_brush('i', 'Inflate'); s.set_direction('ADD'); s.set_fields(size=52, strength=0.16)
    print('%-66s changed=%s' % ('ASYM: +X cheekbone slightly fuller', s.stroke([(478, 468), (500, 464), (522, 460)], dur=0.85, why='ASYM: subject-left (+X) cheekbone slightly fuller')), flush=True)
    s.set_brush('s', 'Smooth'); s.set_fields(size=36, strength=0.26)
    print('%-66s changed=%s' % ('ASYM: brow tail blend', s.stroke([(516, 372), (536, 376), (554, 384)], dur=0.7, why='ASYM: brow tail blend')), flush=True)
    s.nudge(); s.relock_frame('asym done'); s.shot('s2_04_front_after_asym.png')
    s.save(); s.snapshot('v74_s3_final.blend')
    print('S2_DONE', flush=True)
except Exception:
    traceback.print_exc()
finally:
    g.close()
