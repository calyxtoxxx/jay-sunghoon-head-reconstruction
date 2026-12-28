import numpy as np, cv2, json, sys

class TPS:
    def __init__(self, src, dst, reg=1e-6):
        # maps src points -> dst points (both Nx2)
        self.src = np.asarray(src, np.float64); dst = np.asarray(dst, np.float64)
        N = len(src)
        self.dst = dst
        d = np.linalg.norm(self.src[:, None] - self.src[None], axis=2)
        K = np.where(d > 0, d * d * np.log(np.maximum(d, 1e-12)), 0.0)
        K += np.eye(N) * reg
        P = np.hstack([np.ones((N, 1)), self.src])
        A = np.zeros((N + 3, N + 3)); A[:N, :N] = K; A[:N, N:] = P; A[N:, :N] = P.T
        self.w = np.zeros((N + 3, 2))
        for c in range(2):
            b = np.concatenate([dst[:, c], np.zeros(3)])
            self.w[:, c] = np.linalg.solve(A, b)
    def __call__(self, pts):
        pts = np.asarray(pts, np.float64).reshape(-1, 2)
        out = np.zeros((len(pts), 2))
        for s in range(0, len(pts), 20000):
            p = pts[s:s + 20000]
            d = np.linalg.norm(p[:, None] - self.src[None], axis=2)
            U = d * d * np.log(np.maximum(d, 1e-12))
            out[s:s + 20000] = U @ self.w[:len(self.src)] + self.w[len(self.src)] + p @ self.w[len(self.src) + 1:]
        return out

def load_lm(path):
    d = json.load(open(path)); return np.array(d['landmarks'])[:, :2], d['width'], d['height']

if __name__ == '__main__':
    # front plate space: ortho front camera, S=0.24 m wide, centre (0.045, z=1.47), plate res P
    P = int(sys.argv[1]); out = sys.argv[2]
    closeup = cv2.imread('F:/jhcse/jay/sunghoon/refs/closeup.jpg')
    lmc, wc, hc = load_lm('F:/jhcse/recovery_work/lm_closeup.json')
    lmr, wr, hr = load_lm('F:/jhcse/recovery_work/lm_srcfront.json')
    # src render px -> closeup px
    tps = TPS(lmr, lmc, reg=1e-4)
    # TPS residual at landmarks
    pred = tps(lmr); res = np.linalg.norm(pred - lmc, axis=1)
    print('tps landmark residual px: mean %.3f max %.3f' % (res.mean(), res.max()))
    S = 0.24; wpp = S / P
    xs = 0.045 + (np.arange(P) + 0.5 - P / 2) * wpp
    zs = 1.47 + (P / 2 - (np.arange(P) + 0.5)) * wpp
    XX, ZZ = np.meshgrid(xs, zs.astype(np.float32))
    # world (x,z) -> render px: render px = (x - 0.045)/S*1200 + 600 ; py = 600 - (z-1.47)/S*1200
    rpx = (XX - 0.045) / S * 1200 + 600; rpy = 600 - (ZZ - 1.47) / S * 1200
    q = tps(np.stack([rpx.ravel(), rpy.ravel()], 1))
    qx = q[:, 0].reshape(P, P).astype(np.float32); qy = q[:, 1].reshape(P, P).astype(np.float32)
    warped = cv2.remap(closeup, qx, qy, cv2.INTER_LINEAR, borderMode=cv2.BORDER_CONSTANT, borderValue=(0, 0, 0))
    cv2.imwrite(out + '_warped.png', warped)
    # jacobian check: flag folding (negative det)
    dx = np.gradient(qx, axis=1); dy = np.gradient(qy, axis=1); ex = np.gradient(qx, axis=0); ey = np.gradient(qy, axis=0)
    det = dx * ey - dy * ex
    fold = (det <= 0)
    print('fold fraction', fold.mean(), 'in closeup bounds frac', ((qx >= 0) & (qx < wc) & (qy >= 0) & (qy < hc)).mean())
    vis = cv2.cvtColor(warped, cv2.COLOR_BGR2RGB)
    # mark folded pixels red
    vis[fold] = (255, 0, 0)
    cv2.imwrite(out + '_diag.jpg', cv2.cvtColor(vis, cv2.COLOR_RGB2BGR))
    np.savez(out + '_map.npz', qx=qx, qy=qy, xs=xs, zs=zs, P=P, S=S)
