"""Shared v6 multi-view utilities: base mesh loading, semantic 3D landmark anchors, calibrated camera projection.
All paths relative to the repository root. No v5 files are modified.
"""
import os, json, math
import numpy as np
from pathlib import Path

HERE = Path(__file__).resolve().parent
V6 = HERE.parent
ROOT = V6.parents[1]

CHAR_CFG = {
    'jay':      dict(near='R', side_yaw=+90.0, tq_yaw=+28.0, back_yaw=180.0, tq_sign=+1.0),
    'sunghoon': dict(near='L', side_yaw=-90.0, tq_yaw=-23.0, back_yaw=180.0, tq_sign=-1.0),
}
VIEWS = ['front', 'threequarter', 'side', 'back']
D2R = math.pi / 180.0

# MP FaceMesh ids that are mapped to MPFB vertices in tools/facefit-mpfb/data/mp_to_mpfb.json
DIRECT_MP = {
    'eye_inner_R': 133, 'eye_outer_R': 33, 'eye_inner_L': 362, 'eye_outer_L': 263,
    'nose_nasion': 168, 'nose_bridge_mid': 6, 'nose_alar_R': 98, 'nose_alar_L': 327,
    'nose_subnasale': 2, 'nose_tip': 1,
    'mouth_corner_R': 61, 'mouth_corner_L': 291, 'cupid_bow_R': 37, 'cupid_bow_L': 267,
    'lip_upper_top_center': 0, 'lip_seam_center': 13, 'lip_lower_bottom_center': 17,
    'chin_menton': 152, 'jaw_gonion_R': 172, 'jaw_gonion_L': 397,
}

def _sgn(side): return -1.0 if side == 'R' else 1.0

def load_base(char):
    d = np.load(ROOT / 'reconstruction' / 'v6' / 'optimization' / 'work' / f'{char}_base.npz', allow_pickle=True)
    base = dict(verts=d['verts'].astype(np.float64), faces=d['faces'], tris=d['tris'].astype(np.int64), normals=d['normals'])
    base['mp_map'] = {int(k): int(v) for k, v in zip(d['mp_point_ids'], d['mp_vertex_idx'])}
    return base

# --------------------------------------------------------------------------- triangle closest-point helper
def _closest_point_on_triangle(p, a, b, c):
    """Ericson's closest point on triangle; returns barycentric (u,v,w) and point."""
    ab = b - a; ac = c - a; ap = p - a
    d1 = np.dot(ab, ap); d2 = np.dot(ac, ap)
    if d1 <= 0 and d2 <= 0: return np.array([1.0, 0.0, 0.0]), a
    bp = p - b; d3 = np.dot(ab, bp); d4 = np.dot(ac, bp)
    if d3 >= 0 and d4 <= d3: return np.array([0.0, 1.0, 0.0]), b
    vc = d1 * d4 - d3 * d2
    if vc <= 0 and d1 >= 0 and d3 <= 0:
        v = d1 / (d1 - d3 + 1e-30); return np.array([1 - v, v, 0.0]), a + v * ab
    cp = p - c; d5 = np.dot(ab, cp); d6 = np.dot(ac, cp)
    if d6 >= 0 and d5 <= d6: return np.array([0.0, 0.0, 1.0]), c
    vb = d5 * d2 - d1 * d6
    if vb <= 0 and d2 >= 0 and d6 <= 0:
        w = d2 / (d2 - d6 + 1e-30); return np.array([1 - w, 0.0, w]), a + w * ac
    va = d3 * d6 - d5 * d4
    if va <= 0 and (d4 - d3) >= 0 and (d5 - d6) >= 0:
        w = (d4 - d3) / ((d4 - d3) + (d5 - d6) + 1e-30); return np.array([0.0, 1 - w, w]), b + w * (c - b)
    denom = 1.0 / (va + vb + vc + 1e-30)
    v = vb * denom; w = vc * denom
    return np.array([1 - v - w, v, w]), a + ab * v + ac * w

class AnchorLibrary:
    """Semantic 3D landmarks attached to the base skin via sparse vertex weights (+ optional rest offset).
    Deformations of the mesh therefore move the landmarks consistently.
    """
    def __init__(self, char, base):
        self.char = char; self.cfg = CHAR_CFG[char]; self.base = base
        co = base['verts']; tris = base['tris']; self.tris = tris
        self.tri_coords = co[tris]; self.centroids = self.tri_coords.mean(axis=1)
        try:
            from scipy.spatial import cKDTree
            self.tree = cKDTree(self.centroids)
        except Exception:
            self.tree = None
        self.specs = {}  # name -> (idx array, weights array, offset)
        self._build()
    def _query(self, g, k=48):
        k = min(k, len(self.tris))
        if self.tree is not None:
            dists, idxs = self.tree.query(g, k=k); return np.atleast_1d(idxs)
        d2 = np.sum((self.centroids - g[None, :]) ** 2, axis=1)
        return np.argpartition(d2, k - 1)[:k]
    def _nearest_surface(self, guide, k=48):
        g = np.asarray(guide, float)
        idxs = self._query(g, k)
        best = None
        for ti in np.atleast_1d(idxs):
            tri = self.tri_coords[int(ti)]
            bary, pt = _closest_point_on_triangle(g, tri[0], tri[1], tri[2])
            d = np.linalg.norm(pt - g)
            if best is None or d < best[0]:
                best = (d, int(ti), bary, pt)
        d, ti, bary, pt = best
        return self.specs_add(f'surf_{ti}_{d:.5f}', self.tris[ti], bary, np.zeros(3)), d
    def specs_add(self, name, idx, w, offset=None):
        self.specs[name] = (np.asarray(idx, int), np.asarray(w, float), np.zeros(3) if offset is None else np.asarray(offset, float))
        return name
    def add_guide(self, name, guide):
        # calls nearest surface and stores under semantic name
        g = np.asarray(guide, float)
        idxs = self._query(g, 48)
        best = None
        for ti in np.atleast_1d(idxs):
            tri = self.tri_coords[int(ti)]
            bary, pt = _closest_point_on_triangle(g, tri[0], tri[1], tri[2])
            d = np.linalg.norm(pt - g)
            if best is None or d < best[0]: best = (d, int(ti), bary, pt)
        d, ti, bary, pt = best
        self.specs[name] = (self.tris[ti].copy(), bary.copy(), np.zeros(3))
        self.guide_dists = getattr(self, 'guide_dists', {}); self.guide_dists[name] = float(d)
        return float(d)
    def _build(self):
        mp = self.base['mp_map']; co = self.base['verts']
        for name, mpid in DIRECT_MP.items():
            if mpid in mp: self.specs_add(name, [mp[mpid]], [1.0])
        # derived eye centers: midpoint of inner/outer corners, slightly raised to iris centre
        for side in ('R', 'L'):
            ii, iw, io = self.specs[f'eye_inner_{side}']; oi, ow, oo = self.specs[f'eye_outer_{side}']
            self.specs[f'eye_center_{side}'] = (np.array([ii[0], oi[0]]), np.array([0.5, 0.5]), np.zeros(3))
            self.eye_center_z_offset = getattr(self, 'eye_center_z_offset', 0.0)
            # store z offset separately as constant applied to center after averaging corners
            self.specs[f'eye_center_{side}'] = (np.array([ii[0], oi[0]]), np.array([0.5, 0.5]), np.array([0.0, 0.0, 0.0022]))
        # guide-based eyelid rims
        for side in ('R', 'L'):
            s = _sgn(side); cx = 0.0308 * s
            self.add_guide(f'eye_upper_lid_{side}', (cx, -0.133, 1.4392))
            self.add_guide(f'eye_lower_lid_{side}', (cx, -0.132, 1.4268))
        # brows
        brow_guides = {
            'inner': (0.011, -0.140, 1.4510), 'peak': (0.032, -0.141, 1.4526),
            'outer': (0.051, -0.132, 1.4510), 'tail': (0.060, -0.118, 1.4472),
        }
        for side in ('R', 'L'):
            s = _sgn(side)
            for part, (gx, gy, gz) in brow_guides.items():
                for band, dz in (('upper', 0.0028), ('lower', -0.0018)):
                    name = f'brow_{part}_{band}_{side}'
                    if part == 'tail' and band == 'upper': name = f'brow_tail_{side}'
                    if part == 'tail' and band == 'lower': continue
                    self.add_guide(name, (s * gx, gy, gz + dz))
        # nostril ring / alar base guides
        for side in ('R', 'L'):
            s = _sgn(side)
            self.add_guide(f'nostril_bottom_{side}', (s * 0.0075, -0.145, 1.3838))
            self.add_guide(f'nostril_anterior_{side}', (s * 0.0065, -0.147, 1.3855))
            self.add_guide(f'nostril_posterior_{side}', (s * 0.0140, -0.137, 1.3855))
            self.add_guide(f'nostril_top_{side}', (s * 0.0090, -0.144, 1.3880))
            self.add_guide(f'nose_alar_base_{side}', (s * 0.0150, -0.135, 1.3860))
        # midline guides
        self.add_guide('glabella', (0.0, -0.141, 1.4470))
        self.add_guide('chin_pogonion', (0.0, -0.138, 1.3490))
        self.add_guide('cupid_bow_center', (0.0, -0.144, 1.3755))
        # ears: use extreme vertices of the geometric ear flap region as anchors
        for side in ('R', 'L'):
            s = _sgn(side)
            m = (s * co[:, 0] > 0.066) & (co[:, 2] > 1.385) & (co[:, 2] < 1.475) & (co[:, 1] > -0.055)
            ids = np.where(m)[0]
            if len(ids) == 0: continue
            pts = co[ids]
            self.specs_add(f'ear_top_{side}', [ids[np.argmax(pts[:, 2])]], [1.0])
            self.specs_add(f'ear_outer_{side}', [ids[np.argmax(s * pts[:, 0])]], [1.0])
            self.specs_add(f'ear_lobe_{side}', [ids[np.argmin(pts[:, 2])]], [1.0])
            self.add_guide(f'ear_tragus_{side}', (s * 0.074, -0.049, 1.430))
    def has(self, name): return name in self.specs
    def names(self): return sorted(self.specs.keys())
    def rest_positions(self, names=None):
        names = self.names() if names is None else names
        return np.array([self.specs[n][0] @ self.base['verts'][self.specs[n][0]] + self.specs[n][2] if False else (self.specs[n][1] @ self.base['verts'][self.specs[n][0]] + self.specs[n][2]) for n in names])
    def evaluate(self, coords, names=None):
        names = self.names() if names is None else names
        return np.array([self.specs[n][1] @ coords[self.specs[n][0]] + self.specs[n][2] for n in names])

# --------------------------------------------------------------------------- camera model
def rotmat(yaw_deg, pitch_deg, roll_deg):
    th, ph, rh = yaw_deg * D2R, pitch_deg * D2R, roll_deg * D2R
    r = np.array([math.cos(th), -math.sin(th), 0.0])
    up = np.array([0.0, 0.0, 1.0])
    d = np.array([math.sin(th), math.cos(th), 0.0])
    Rb = np.stack([r, -up, d], axis=0)
    Rp = np.array([[1, 0, 0], [0, math.cos(ph), math.sin(ph)], [0, -math.sin(ph), math.cos(ph)]])
    Rr = np.array([[math.cos(rh), -math.sin(rh), 0], [math.sin(rh), math.cos(rh), 0], [0, 0, 1]])
    return Rr @ Rp @ Rb

def project_points(P, cam):
    """cam: dict(yaw,pitch,roll,scale,k,cx,cy,target). Returns Nx2 pixel coords."""
    P = np.asarray(P, float); T = np.asarray(cam.get('target', [0.0, 0.0, 1.43]), float)
    R = rotmat(cam['yaw'], cam['pitch'], cam['roll'])
    Xc = (P - T) @ R.T
    denom = 1.0 + float(cam.get('k', 0.0)) * Xc[:, 2]
    u = cam['cx'] + cam['scale'] * Xc[:, 0] / denom
    v = cam['cy'] + cam['scale'] * Xc[:, 1] / denom
    return np.stack([u, v], axis=1)

def cam_vec_to_dict(vec, prior_yaw, target=(0.0, 0.0, 1.43)):
    yaw, pitch, roll, log_s, k, cx, cy = vec
    return dict(yaw=float(yaw), pitch=float(pitch), roll=float(roll), scale=float(np.exp(log_s)), k=float(k), cx=float(cx), cy=float(cy),
                target=[float(x) for x in target])

def cam_dict_to_vec(cam):
    return np.array([cam['yaw'], cam['pitch'], cam['roll'], math.log(cam['scale']), cam.get('k', 0.0), cam['cx'], cam['cy']], float)

# --------------------------------------------------------------------------- image and landmark helpers
def load_landmarks(char):
    return json.load(open(ROOT / 'landmarks' / f'{char}.json'))

def ref_image_path(char, view):
    return ROOT / 'references' / 'views' / char / f'ref_head_{view}.png'

def side_name_map(char_suffix=None):
    return {}

def canonical_landmark_name(char, view, name):
    """Map a per-view landmark name to a canonical bilateral semantic anchor name."""
    near = CHAR_CFG[char]['near']; far = 'L' if near == 'R' else 'R'
    if view != 'side': return name
    table = {
        'eye_center': f'eye_center_{near}', 'eye_inner': f'eye_inner_{near}', 'eye_outer': f'eye_outer_{near}',
        'eye_upper_lid': f'eye_upper_lid_{near}', 'eye_lower_lid': f'eye_lower_lid_{near}',
        'brow_inner_upper': f'brow_inner_upper_{near}', 'brow_inner_lower': f'brow_inner_lower_{near}',
        'brow_peak_upper': f'brow_peak_upper_{near}', 'brow_peak_lower': f'brow_peak_lower_{near}',
        'brow_outer_upper': f'brow_outer_upper_{near}', 'brow_outer_lower': f'brow_outer_lower_{near}',
        'brow_tail': f'brow_tail_{near}',
        'mouth_corner': f'mouth_corner_{near}', 'jaw_gonion': f'jaw_gonion_{near}',
        'ear_top': f'ear_top_{near}', 'ear_outer': f'ear_outer_{near}', 'ear_tragus': f'ear_tragus_{near}', 'ear_lobe': f'ear_lobe_{near}',
        'nostril_anterior': f'nostril_anterior_{near}', 'nostril_posterior': f'nostril_posterior_{near}',
        'nostril_top': f'nostril_top_{near}', 'nostril_bottom': f'nostril_bottom_{near}', 'nose_alar_base': f'nose_alar_base_{near}',
        'cupid_bow_center': 'cupid_bow_center', 'glabella': 'glabella', 'nose_nasion': 'nose_nasion', 'nose_bridge_mid': 'nose_bridge_mid',
        'nose_tip': 'nose_tip', 'nose_subnasale': 'nose_subnasale', 'lip_upper_top_center': 'lip_upper_top_center',
        'lip_lower_bottom_center': 'lip_lower_bottom_center', 'lip_seam_center': 'lip_seam_center',
        'chin_pogonion': 'chin_pogonion', 'chin_menton': 'chin_menton',
    }
    return table.get(name, name)

CONF_W = {'high': 1.0, 'medium': 0.55, 'low': 0.15}
def status_allowed(status, allow_occluded=False):
    if status in ('visible',): return True
    if allow_occluded and status in ('occluded-approx',): return True
    return False

def collect_view_constraints(char, view, anchors, allow_occluded=False, include_hair=False):
    """Return list of dicts: name(canonical), point2d, weight, raw_name, confidence,status."""
    lm = load_landmarks(char); vd = lm['views'][view]; pts = vd['points']; meta = vd.get('point_meta', {})
    out = []
    for raw, p in pts.items():
        if raw.startswith('skull_') or raw.startswith('hairline') or raw.startswith('nape') or raw.startswith('crown') or raw.startswith('occiput'):
            if not include_hair: continue
        m = meta.get(raw, {}); conf = m.get('confidence', 'medium'); status = m.get('status', 'visible')
        if not status_allowed(status, allow_occluded): continue
        if not include_hair and raw.startswith('skull'): continue
        canon = canonical_landmark_name(char, view, raw)
        if not anchors.has(canon):
            continue
        w = CONF_W.get(conf, 0.4)
        out.append(dict(name=canon, raw_name=raw, point2d=np.asarray(p[:2], float), weight=w, confidence=conf, status=status))
    return out

