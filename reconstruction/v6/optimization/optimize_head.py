#!/usr/bin/env python
"""V6 multi-view constrained FFD geometry optimizer for Jay / Sunghoon.
Consumes fixed calibrated cameras (front, three-quarter, side for facial constraints; back for hair stage/QA),
weighted visible landmarks from all facial views, reference visible-face signed-distance fields,
Canny edge fields, and a cubic B-spline deformation cage.

Usage:
  python optimize_head.py --char jay
Outputs:
  reconstruction/v6/optimization/work/<char>_stage0_base.npz / stageA / stageB / final .npz
  reconstruction/v6/<char>/optimization_log.json
  reconstruction/v6/<char>/landmark_report.json
"""
import os, sys, json, time, argparse, math
from pathlib import Path
import numpy as np
from scipy.interpolate import BSpline
from scipy.sparse import coo_matrix
from scipy.optimize import least_squares

HERE = Path(__file__).resolve().parent
V6 = HERE.parent
ROOT = V6.parents[1]
sys.path.insert(0, str(HERE))
import v6_common as C

WORK = HERE / 'work'
FIELDS = WORK / 'fields'
CHAR_OUT = {c: V6 / c for c in ('jay', 'sunghoon')}

# FFD cage / regularization defaults
LATTICE = (6, 5, 7)          # nx, ny, nz control nodes -> 210 controls / 630 variables
BBOX_LO = np.array([-0.136, -0.172, 1.288])
BBOX_HI = np.array([0.136, 0.082, 1.548])
BOUNDS_MM = np.array([24.0, 30.0, 22.0])  # per-axis control displacement bounds

CFG = dict(
    views_facial=['front', 'threequarter', 'side'],
    view_landmark_weight={'front': 1.0, 'threequarter': 0.80, 'side': 0.65},
    w_landmark=1.0,
    w_silhouette=1.05,
    w_edge=0.075,
    w_smooth_abs=0.65, sigma_abs_mm=10.0,
    w_smooth_grad=0.60, sigma_grad_mm=8.0,
    max_nfev_phaseA=60, max_nfev_phaseB=90,
)

# --------------------------------------------------------------------------- FFD
def bspline_1d(u, n, p=3):
    knots = np.r_[np.zeros(p + 1), np.linspace(0, 1, n - p + 1)[1:-1], np.ones(p + 1)]
    return BSpline.design_matrix(np.clip(u, 0.0, 1.0), knots, p, extrapolate=True).toarray()

def smoothstep(e0, e1, x):
    t = np.clip((x - e0) / (e1 - e0), 0.0, 1.0)
    return t * t * (3.0 - 2.0 * t)

class FFDCage:
    def __init__(self, coords, lattice=LATTICE, bbox_lo=BBOX_LO, bbox_hi=BBOX_HI):
        self.coords = coords; self.lattice = lattice; self.lo = bbox_lo; self.hi = bbox_hi
        nx, ny, nz = lattice; self.nx, self.ny, self.nz = nx, ny, nz; self.M = nx * ny * nz
        u = (coords[:, 0] - bbox_lo[0]) / (bbox_hi[0] - bbox_lo[0])
        v = (coords[:, 1] - bbox_lo[1]) / (bbox_hi[1] - bbox_lo[1])
        w = (coords[:, 2] - bbox_lo[2]) / (bbox_hi[2] - bbox_lo[2])
        Bx = bspline_1d(u, nx); By = bspline_1d(v, ny); Bz = bspline_1d(w, nz)
        # tensor-product basis rows: index = (i*ny + j)*nz + k
        B = (Bx[:, :, None, None] * By[:, None, :, None] * Bz[:, None, None, :]).reshape(len(coords), self.M)
        # keep neck base / lower bust anchored; face and chin fully active
        self.region = smoothstep(1.296, 1.330, coords[:, 2])
        self.B = (B * self.region[:, None]).astype(np.float64)
        self.B_anchor_cache = {}
        # neighbour edges (grid adjacency)
        edges = []
        for i in range(nx):
            for j in range(ny):
                for k in range(nz):
                    a = (i * ny + j) * nz + k
                    if i + 1 < nx: edges.append((a, ((i + 1) * ny + j) * nz + k))
                    if j + 1 < ny: edges.append((a, (i * ny + (j + 1)) * nz + k))
                    if k + 1 < nz: edges.append((a, (i * ny + j) * nz + (k + 1)))
        self.edges = np.array(edges, dtype=np.int64)
    def anchor_basis(self, idx, weights):
        # anchor basis row from sparse vertex weights
        return weights @ self.B[idx]
    def deform(self, delta):
        D = delta.reshape(self.M, 3)
        return self.coords + self.B @ D

# --------------------------------------------------------------------------- bilinear field sampling
def bilinear(img, u, v):
    H, W = img.shape
    u = np.clip(u, 0, W - 1.001); v = np.clip(v, 0, H - 1.001)
    x0 = np.floor(u).astype(int); y0 = np.floor(v).astype(int); x1 = x0 + 1; y1 = y0 + 1
    fx = u - x0; fy = v - y0
    return (img[y0, x0] * (1 - fx) * (1 - fy) + img[y0, x1] * fx * (1 - fy) + img[y1, x0] * (1 - fx) * fy + img[y1, x1] * fx * fy)

# --------------------------------------------------------------------------- boundary anchors
def compute_boundary(D, coords, n_bins=54):
    """Pick fixed contiguous image-row extrema on the given mesh as silhouette boundary anchors for each facial view."""
    cage = D['cage']; boundary = {}
    for view in D['cfg']['views_facial']:
        f = D['fields'][view]; cam = D['cam_sel'][view]
        P2 = C.project_points(coords, cam); H, W = f['sdf'].shape
        cand = np.where((coords[:, 2] > 1.318) & (coords[:, 2] < 1.500) & (cage.region > 0.4))[0]
        P2c = P2[cand]; inb = (P2c[:, 0] > 2) & (P2c[:, 0] < W - 3) & (P2c[:, 1] > 2) & (P2c[:, 1] < H - 3)
        cand = cand[inb]; P2c = P2c[inb]
        s0 = bilinear(f['sdf'], P2c[:, 0], P2c[:, 1]); valid = (s0 > -45) & (s0 < 80)
        cand = cand[valid]; P2c = P2c[valid]
        vs = P2c[:, 1]; edges = np.linspace(vs.min(), vs.max(), n_bins + 1); sel = []
        for b in range(n_bins):
            inbin = np.where((vs >= edges[b]) & (vs <= edges[b + 1]))[0]
            if len(inbin) == 0: continue
            for extremum in (inbin[np.argmin(P2c[inbin, 0])], inbin[np.argmax(P2c[inbin, 0])]):
                px = P2c[extremum]; ix, iy = int(round(px[0])), int(round(px[1]))
                if f['ignore'][np.clip(iy, 0, H - 1), np.clip(ix, 0, W - 1)]: continue
                if extremum in sel: continue
                sel.append(int(extremum))
        sel = cand[np.array(sorted(set(sel)), dtype=int)]
        boundary[view] = dict(verts=sel, B=cage.B[sel], weight=1.0)
        print(f'  {view}: boundary anchors={len(sel)}', flush=True)
    return boundary

# --------------------------------------------------------------------------- data assembly
def prepare_char(char, cfg=CFG):
    base = C.load_base(char); co0 = base['verts']; anchors = C.AnchorLibrary(char, base)
    cams = json.load(open(V6 / 'camera_calibration' / f'cameras_{char}.json'))
    cam_sel = {v: cams['views'][v]['selected'] for v in C.VIEWS}
    cage = FFDCage(co0)
    # unique canonical anchor list needed by landmark constraints
    cons_all = {}
    used_anchor_names = []
    for view in cfg['views_facial']:
        cons = C.collect_view_constraints(char, view, anchors, allow_occluded=False, include_hair=False)
        cons_all[view] = cons
        for c in cons:
            if c['name'] not in used_anchor_names: used_anchor_names.append(c['name'])
    rest_anchor_positions = []
    Ba = []
    for name in used_anchor_names:
        idx, w, off = anchors.specs[name]
        rest_anchor_positions.append(w @ co0[idx] + off)
        Ba.append(cage.anchor_basis(idx, w))
    rest_anchor_positions = np.array(rest_anchor_positions); Ba = np.array(Ba)
    aindex = {n: i for i, n in enumerate(used_anchor_names)}
    # landmark row list per view
    lm_rows = []
    for view in cfg['views_facial']:
        cam = cam_sel[view]; vw = cfg['view_landmark_weight'][view]
        for c in cons_all[view]:
            lm_rows.append(dict(view=view, name=c['name'], raw_name=c['raw_name'], anchor=aindex[c['name']], target=c['point2d'].astype(float),
                                weight=float(c['weight'] * vw), confidence=c['confidence'], status=c['status']))
    # reference fields
    fields = {}
    for view in cfg['views_facial']:
        f = np.load(FIELDS / f'{char}_{view}.npz')
        fields[view] = dict(sdf=f['sdf'].astype(np.float64), edge=f['edge_edt'].astype(np.float64), ignore=f['ignore'].astype(bool), face=f['face_mask'].astype(np.uint8), labels=f['labels'])
    D = dict(char=char, base=base, co0=co0, anchors=anchors, cams=cams, cam_sel=cam_sel, cage=cage, used_anchor_names=used_anchor_names,
             rest_anchor_positions=rest_anchor_positions, Ba=Ba, lm_rows=lm_rows, fields=fields, cfg=cfg)
    D['boundary'] = compute_boundary(D, co0)
    for view in cfg['views_facial']:
        print(f'  {view}: landmark constraints={len(cons_all[view])}', flush=True)
    return D

# --------------------------------------------------------------------------- objective residuals
class Problem:
    def __init__(self, D):
        self.D = D; self.cfg = D['cfg']; self.cage = D['cage']
        # precompute arrays for fast evaluation
        self.lm = D['lm_rows']
        self.lm_anchor_idx = np.array([r['anchor'] for r in self.lm], dtype=int)
        self.lm_target = np.array([r['target'] for r in self.lm], dtype=float)
        self.lm_w = np.array([r['weight'] for r in self.lm], dtype=float)
        self.lm_by_view = {v: np.array([i for i, r in enumerate(self.lm) if r['view'] == v], dtype=int) for v in self.cfg['views_facial']}
        self.bound = D['boundary']; self.fields = D['fields']
        # regularization operators
        M = self.cage.M; edges = self.cage.edges
        self.M = M
        # gradient residual indices rows: for each edge and axis -> (3*E) rows
        E = len(edges)
        rows = []; cols = []; vals = []
        for ei, (a, b) in enumerate(edges):
            rows += [ei, ei]; cols += [a, b]; vals += [1.0, -1.0]
        self.Ledges = coo_matrix((vals, (rows, cols)), shape=(E, M)).tocsr()
    def residuals(self, delta, include_sil=True, include_edge=True):
        cfg = self.cfg; cage = self.cage
        Dmat = delta.reshape(self.M, 3)
        anc = self.D['rest_anchor_positions'] + self.D['Ba'] @ Dmat
        residuals = []; meta = {}
        # landmark residuals
        r_lm = []
        lm_errs = {}
        for view in cfg['views_facial']:
            idxs = self.lm_by_view[view]
            proj = C.project_points(anc[self.lm_anchor_idx[idxs]], self.D['cam_sel'][view])
            err = proj - self.lm_target[idxs]
            r = (err * np.sqrt(self.lm_w[idxs])[:, None]).ravel() * np.sqrt(cfg['w_landmark'])
            r_lm.append(r)
            e = np.linalg.norm(err, axis=1)
            lm_errs[view] = dict(mean=float(np.average(e, weights=self.lm_w[idxs])), rms=float(np.sqrt(np.average(e * e, weights=self.lm_w[idxs]))), max=float(e.max()), n=int(len(e)))
        r_lm = np.concatenate(r_lm) if r_lm else np.zeros(0)
        residuals.append(r_lm); meta['landmark'] = lm_errs
        # silhouette + edge residuals
        sil_stats = {}; edge_stats = {}
        r_sil = []; r_edge = []
        for view in cfg['views_facial']:
            b = self.bound[view]; f = self.fields[view]; cam = self.D['cam_sel'][view]
            co = self.D['co0'][b['verts']] + b['B'] @ Dmat
            px = C.project_points(co, cam)
            sdf = bilinear(f['sdf'], px[:, 0], px[:, 1])
            edt = bilinear(f['edge'], px[:, 0], px[:, 1])
            if include_sil:
                r_sil.append(np.sqrt(cfg['w_silhouette'] * b['weight']) * sdf)
            if include_edge:
                r_edge.append(np.sqrt(cfg['w_edge'] * b['weight']) * np.minimum(edt, 60.0))
            sil_stats[view] = dict(mean_abs_sdf=float(np.mean(np.abs(sdf))), rms_sdf=float(np.sqrt(np.mean(sdf * sdf))), mean_sdf=float(np.mean(sdf)), n=int(len(sdf)), mean_abs_edge=float(np.mean(edt)))
        r_sil = np.concatenate(r_sil) if r_sil else np.zeros(0)
        r_edge = np.concatenate(r_edge) if r_edge else np.zeros(0)
        residuals.append(r_sil); residuals.append(r_edge); meta['silhouette'] = sil_stats
        # smoothness: absolute control displacement + neighbour differences
        sig_abs = cfg['sigma_abs_mm'] / 1000.0; sig_grad = cfg['sigma_grad_mm'] / 1000.0
        r_abs = np.sqrt(cfg['w_smooth_abs']) * (delta / sig_abs)
        r_grad = np.sqrt(cfg['w_smooth_grad']) * (np.concatenate([self.Ledges @ Dmat[:, ax] for ax in range(3)]) / sig_grad)
        residuals += [r_abs, r_grad]
        meta['smoothness_abs_rms_mm'] = float(np.sqrt(np.mean((delta * 1000.0) ** 2)))
        meta['smoothness'] = dict(abs_norm=float(np.linalg.norm(r_abs)), grad_norm=float(np.linalg.norm(r_grad)))
        # mesh/cage stats
        co_new = self.D['co0'] + cage.B @ Dmat
        disp = co_new - self.D['co0']; dn = np.linalg.norm(disp, axis=1) * 1000.0
        meta['deformation'] = dict(vertex_mean_mm=float(dn.mean()), vertex_rms_mm=float(np.sqrt(np.mean(dn * dn))), vertex_p95_mm=float(np.percentile(dn, 95)),
                                   vertex_max_mm=float(dn.max()), control_rms_mm=float(np.sqrt(np.mean((delta.reshape(-1, 3) * 1000.0) ** 2))),
                                   control_max_mm=float(np.abs(delta).max() * 1000.0), moved_gt_1mm=int((dn > 1.0).sum()))
        r = np.concatenate([a.ravel() for a in residuals])
        return r, meta

SUMMARY_KEYS = ['landmark', 'silhouette', 'deformation', 'smoothness_abs_rms_mm']

def run_phase(prob, x0, name, include_sil, include_edge, max_nfev, bounds_m):
    D = prob.D; cfg = D['cfg']; log = []; t0 = time.time()
    x0 = np.clip(x0, -bounds_m, bounds_m)
    def fun(x):
        r, _ = prob.residuals(x, include_sil=include_sil, include_edge=include_edge)
        return r
    def metrics(x):
        r, meta = prob.residuals(x, include_sil=include_sil, include_edge=include_edge)
        obj = 0.5 * float(np.dot(r, r)); meta['objective'] = obj; meta['residual_norm'] = float(np.linalg.norm(r)); return meta
    def cb(xk):
        m = metrics(xk); m['iteration'] = len(log); log.append(m)
        if len(log) % 5 == 0 or len(log) == 1:
            lm = m['landmark']; sil = m['silhouette']
            print(f"  [{name}] it={m['iteration']:03d} obj={m['objective']:.1f} lmRMS(f/tq/s)={lm['front']['rms']:.1f}/{lm['threequarter']['rms']:.1f}/{lm['side']['rms']:.1f} "
                  f"sil(f/tq/s)={sil['front']['mean_abs_sdf']:.1f}/{sil['threequarter']['mean_abs_sdf']:.1f}/{sil['side']['mean_abs_sdf']:.1f} "
                  f"disp_mean={m['deformation']['vertex_mean_mm']:.2f}mm", flush=True)
    m0 = metrics(x0); m0['iteration'] = 0; log.append(m0)
    print(f"  [{name}] start obj={m0['objective']:.1f} lmRMS={m0['landmark']['front']['rms']:.1f}/{m0['landmark']['threequarter']['rms']:.1f}/{m0['landmark']['side']['rms']:.1f} "
          f"sil={m0['silhouette']['front']['mean_abs_sdf']:.1f}/{m0['silhouette']['threequarter']['mean_abs_sdf']:.1f}/{m0['silhouette']['side']['mean_abs_sdf']:.1f}", flush=True)
    res = least_squares(fun, x0, bounds=(-bounds_m, bounds_m), method='trf', x_scale='jac', loss='linear', max_nfev=max_nfev,
                        ftol=1e-5, xtol=1e-5, gtol=1e-5, verbose=0, callback=cb)
    mf = metrics(res.x); mf['iteration'] = len(log); log.append(mf)
    print(f"  [{name}] done status={res.status} {res.message} nfev={res.nfev} njev={res.njev} obj={mf['objective']:.1f} lmRMS={mf['landmark']['front']['rms']:.1f}/{mf['landmark']['threequarter']['rms']:.1f}/{mf['landmark']['side']['rms']:.1f} "
          f"sil={mf['silhouette']['front']['mean_abs_sdf']:.1f}/{mf['silhouette']['threequarter']['mean_abs_sdf']:.1f}/{mf['silhouette']['side']['mean_abs_sdf']:.1f} disp_mean={mf['deformation']['vertex_mean_mm']:.2f}mm", flush=True)
    info = dict(status=int(res.status), message=str(res.message), nfev=int(res.nfev), njev=int(res.njev), njev_total=None, optimality=float(res.optimality), elapsed_s=round(time.time() - t0, 2),
                log=log)
    return res.x, info, mf

def landmark_report(prob, delta):
    """Per-view, per-landmark deviation rows + summary in pixels and IOD units."""
    D = prob.D; anc = D['rest_anchor_positions'] + D['Ba'] @ delta.reshape(prob.M, 3)
    out = {}
    for view in D['cfg']['views_facial']:
        idxs = prob.lm_by_view[view]; cam = D['cam_sel'][view]
        proj = C.project_points(anc[prob.lm_anchor_idx[idxs]], cam)
        rows = []
        for k, i in enumerate(idxs):
            r = prob.lm[i]; e = proj[k] - r['target']; dist = float(np.linalg.norm(e))
            rows.append(dict(name=r['name'], raw_name=r['raw_name'], confidence=r['confidence'], status=r['status'], weight=round(r['weight'], 4),
                             target_px=[round(float(r['target'][0]), 2), round(float(r['target'][1]), 2)], projected_px=[round(float(proj[k, 0]), 2), round(float(proj[k, 1]), 2)],
                             error_px=round(dist, 2)))
        w = np.array([r['weight'] for r in rows]); errs = np.array([r['error_px'] for r in rows])
        out[view] = dict(mean_px=float(np.average(errs, weights=w)), rms_px=float(np.sqrt(np.average(errs ** 2, weights=w))), max_px=float(errs.max()), n=len(rows), rows=rows)
    return out

def save_stage(D, delta, tag, path):
    D['cage'].coords  # noqa
    co_new = D['co0'] + D['cage'].B @ delta.reshape(D['cage'].M, 3)
    np.savez_compressed(path, verts=co_new.astype(np.float64), delta=delta.astype(np.float64), cage_coords=D['co0'].astype(np.float64),
                        lattice=np.array(D['cage'].lattice), bbox_lo=D['cage'].lo, bbox_hi=D['cage'].hi, tag=np.array([tag]))
    return co_new

def main():
    ap = argparse.ArgumentParser(); ap.add_argument('--char', required=True); ap.add_argument('--phaseA-nfev', type=int, default=CFG['max_nfev_phaseA']); ap.add_argument('--phaseB-nfev', type=int, default=CFG['max_nfev_phaseB']); ap.add_argument('--phaseC-nfev', type=int, default=45); args = ap.parse_args()
    char = args.char; cfg = dict(CFG)
    outdir = CHAR_OUT[char]; outdir.mkdir(parents=True, exist_ok=True)
    t_all = time.time()
    print(f'=== v6 optimizer {char} ===', flush=True)
    D = prepare_char(char, cfg); prob = Problem(D)
    cage = D['cage']; M = cage.M
    xs = np.array([-0.05, 0.05]); ys = np.array([-0.14, 0.06]); zs = np.array([1.30, 1.54])
    bounds_m = np.tile(np.array([BOUNDS_MM[0], BOUNDS_MM[1], BOUNDS_MM[2]]) / 1000.0, M)
    x0 = np.zeros(3 * M)
    save_stage(D, x0, 'stage0_base', WORK / f'{char}_stage0_base.npz')
    # baseline metrics
    r0, meta0 = prob.residuals(x0, include_sil=True, include_edge=True); meta0['objective'] = 0.5 * float(np.dot(r0, r0))
    print(f"baseline: obj={meta0['objective']:.1f} lmRMS(f/tq/s)={meta0['landmark']['front']['rms']:.1f}/{meta0['landmark']['threequarter']['rms']:.1f}/{meta0['landmark']['side']['rms']:.1f} "
          f"sil={meta0['silhouette']['front']['mean_abs_sdf']:.1f}/{meta0['silhouette']['threequarter']['mean_abs_sdf']:.1f}/{meta0['silhouette']['side']['mean_abs_sdf']:.1f}", flush=True)
    phases = []
    # Phase A: landmarks + smoothness only
    xA, infoA, metaA = run_phase(prob, x0, 'phaseA_landmark_smooth', include_sil=False, include_edge=False, max_nfev=args.phaseA_nfev, bounds_m=bounds_m)
    save_stage(D, xA, 'stageA_landmark_smooth', WORK / f'{char}_stageA_landmark_smooth.npz'); phases.append(dict(name='phaseA_landmark_smooth', info=infoA, config=dict(include_sil=False, include_edge=False)))
    # Phase B: full multi-view objective
    xB, infoB, metaB = run_phase(prob, xA, 'phaseB_full', include_sil=True, include_edge=True, max_nfev=args.phaseB_nfev, bounds_m=bounds_m)
    save_stage(D, xB, 'stageB_full', WORK / f'{char}_stageB_full.npz'); phases.append(dict(name='phaseB_full', info=infoB, config=dict(include_sil=True, include_edge=True)))
    # Phase C: re-select silhouette boundary anchors on the deformed mesh (outer-loop boundary refresh) and refine
    coB = D['co0'] + cage.B @ xB.reshape(M, 3)
    print('  re-anchoring silhouette boundary on deformed mesh...', flush=True)
    D['boundary'] = compute_boundary(D, coB); prob.bound = D['boundary']
    xC, infoC, metaC = run_phase(prob, xB, 'phaseC_reanchored_full', include_sil=True, include_edge=True, max_nfev=args.phaseC_nfev, bounds_m=bounds_m)
    save_stage(D, xC, 'stageC_full', WORK / f'{char}_stageC_full.npz'); phases.append(dict(name='phaseC_reanchored_full', info=infoC, config=dict(include_sil=True, include_edge=True, boundary_reanchored=True)))
    save_stage(D, xC, 'final', WORK / f'{char}_final_ffd.npz')
    lm_rep = landmark_report(prob, xC)
    json.dump(lm_rep, open(outdir / 'landmark_report.json', 'w'), indent=1)
    # log
    def strip_log(info):
        return dict(status=info['status'], message=info['message'], nfev=info['nfev'], njev=info['njev'], optimality=info['optimality'], elapsed_s=info['elapsed_s'], iterations=info['log'])
    log = dict(schema='v6-multiview-optimization-log-v1', character=char, created=time.strftime('%Y-%m-%d %H:%M:%S'), elapsed_s=round(time.time() - t_all, 2),
               method='Regularized cubic B-spline FFD cage (6x5x7=210 nodes, 630 control DOF); fixed calibrated orthographic cameras; weighted multi-view landmark + signed-distance silhouette + Canny edge + smoothness terms; SciPy least_squares (TRF)',
               config=cfg, camera_calibration=f'reconstruction/v6/camera_calibration/cameras_{char}.json', cameras_used_facial=cfg['views_facial'],
               camera_note='Cameras frozen at calibrated values for every evaluation; no per-iteration or per-view scale/translation optimization.',
               inputs=dict(base_verts=int(len(D['co0'])), constraints=len(D['lm_rows']), boundary_anchors={v: int(len(D['boundary'][v]['verts'])) for v in cfg['views_facial']},
                           anchor_names=D['used_anchor_names'], field_files=[f'reconstruction/v6/optimization/work/fields/{char}_{v}.npz' for v in C.VIEWS]),
               baseline=meta0, phases=[dict(name=p['name'], config=p['config'], **strip_log(p['info'])) for p in phases], final=metaC,
               final_landmark_summary={v: {k: lm_rep[v][k] for k in ('mean_px', 'rms_px', 'max_px', 'n')} for v in lm_rep},
               finite_difference_step='SciPy default (~sqrt(eps)); variables clipped to +/-24/30/22 mm per axis')
    json.dump(log, open(outdir / 'optimization_log.json', 'w'), indent=1)
    print('WROTE', outdir / 'optimization_log.json', 'and', outdir / 'landmark_report.json', 'elapsed', round(time.time() - t_all, 1), 's', flush=True)

if __name__ == '__main__':
    main()

