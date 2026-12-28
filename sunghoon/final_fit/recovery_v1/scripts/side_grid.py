import cv2, numpy as np
im = cv2.imread('F:/jhcse/jay/sunghoon/refs/side.jpg')
x0, x1, y0, y1 = 560, 1000, 240, 700
c = im[y0:y1, x0:x1].copy()
c = cv2.resize(c, None, fx=2, fy=2, interpolation=cv2.INTER_CUBIC)
for x in range((x0 // 25) * 25, x1, 25):
    if x < x0: continue
    col = (0, 255, 0) if x % 100 == 0 else (90, 90, 90)
    cv2.line(c, ((x - x0) * 2, 0), ((x - x0) * 2, c.shape[0]), col, 1)
    if x % 50 == 0: cv2.putText(c, str(x), ((x - x0) * 2 + 2, 14), cv2.FONT_HERSHEY_SIMPLEX, 0.45, (0, 255, 255), 1)
for y in range((y0 // 25) * 25, y1, 25):
    if y < y0: continue
    col = (0, 255, 0) if y % 100 == 0 else (90, 90, 90)
    cv2.line(c, (0, (y - y0) * 2), (c.shape[1], (y - y0) * 2), col, 1)
    if y % 50 == 0: cv2.putText(c, str(y), (2, (y - y0) * 2 - 2), cv2.FONT_HERSHEY_SIMPLEX, 0.45, (0, 255, 255), 1)
cv2.imwrite('F:/jhcse/recovery_work/side_grid.jpg', c, [cv2.IMWRITE_JPEG_QUALITY, 92])
print(c.shape)
