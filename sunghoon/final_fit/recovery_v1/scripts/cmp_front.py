import cv2, numpy as np
a = cv2.imread('F:/jhcse/recovery_work/flat_src/SRC_front.png')
b = cv2.imread('F:/jhcse/recovery_work/front_tps_warped.png')
h = min(a.shape[0], b.shape[0]); a = a[:h, :h]; b = b[:h, :h]
# side by side + checker blend
blend = (a.astype(np.float32) * 0.5 + b.astype(np.float32) * 0.5).astype(np.uint8)
cb = a.copy()
for y in range(0, h, 40):
    for x in range(0, h, 40):
        if ((x // 40) + (y // 40)) % 2 == 0: cb[y:y+40, x:x+40] = b[y:y+40, x:x+40]
cv2.imwrite('F:/jhcse/recovery_work/front_cmp_blend.jpg', blend, [cv2.IMWRITE_JPEG_QUALITY, 92])
cv2.imwrite('F:/jhcse/recovery_work/front_cmp_checker.jpg', cb, [cv2.IMWRITE_JPEG_QUALITY, 92])
