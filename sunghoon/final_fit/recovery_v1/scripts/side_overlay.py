import cv2, numpy as np
clay = cv2.imread('F:/jhcse/recovery_work/qc_source_clay/SRC_rightprofile.jpg')
side = cv2.imread('F:/jhcse/jay/sunghoon/refs/side.jpg')
H, W = clay.shape[:2]; S = 0.22; cz = 1.515
jj, ii = np.mgrid[0:H, 0:W].astype(np.float32)
y = -((ii + 0.5) - 380) * S / W; z = cz + (380 - (jj + 0.5)) * S / H
out = []
for s in (1150, 1300, 1450):
    for yc, zc in ((0.005, 1.492),):
        px = 732 + s * (yc - y); py = 452 - s * (z - zc)
        w = cv2.remap(side, px.astype(np.float32), py.astype(np.float32), cv2.INTER_LINEAR, borderMode=cv2.BORDER_CONSTANT, borderValue=(0, 0, 0))
        mix = cv2.addWeighted(clay, 0.5, w, 0.5, 0)
        cv2.putText(mix, 's=%d ear(%.3f,%.3f)' % (s, yc, zc), (10, 24), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 255, 255), 2)
        out.append(mix)
sheet = np.hstack(out)
cv2.imwrite('F:/jhcse/recovery_work/side_overlay_check.jpg', sheet, [cv2.IMWRITE_JPEG_QUALITY, 92])
print(sheet.shape)
