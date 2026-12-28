import cv2, numpy as np
im = cv2.imread('F:/jhcse/recovery_work/qc_source_clay/SRC_leftprofile.jpg')
H, W = im.shape[:2]; S = 0.22; cz = 1.515
c = im.copy()
def to_px(y, z):
    # left view camera at +X: image right = +y
    i = (y) * W / S + 380 - 0.5; j = 380 - (z - cz) * H / S - 0.5
    return int(round(i)), int(round(j))
for y in np.arange(-0.12, 0.121, 0.02):
    i, _ = to_px(y, 1.4); cv2.line(c, (i, 0), (i, H), (0, 200, 0), 1); cv2.putText(c, '%.2f' % y, (i + 2, H - 6), cv2.FONT_HERSHEY_SIMPLEX, 0.42, (0, 255, 255), 1)
for z in np.arange(1.38, 1.701, 0.02):
    _, j = to_px(0, z); cv2.line(c, (0, j), (W, j), (0, 200, 0), 1); cv2.putText(c, '%.2f' % z, (2, j - 2), cv2.FONT_HERSHEY_SIMPLEX, 0.42, (0, 255, 255), 1)
cv2.imwrite('F:/jhcse/recovery_work/clay_left_grid.jpg', c, [cv2.IMWRITE_JPEG_QUALITY, 92])
