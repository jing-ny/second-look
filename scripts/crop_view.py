"""Crop a box from an image and save an enlarged copy for viewing.
usage: crop_view.py <in> <x0> <y0> <x1> <y1> <out> [scale]"""
import sys, cv2
a = sys.argv
im = cv2.imread(a[1]); x0, y0, x1, y1 = map(int, a[2:6])
s = int(a[7]) if len(a) > 7 else 4
c = im[y0:y1, x0:x1]
cv2.imwrite(a[6], cv2.resize(c, None, fx=s, fy=s, interpolation=cv2.INTER_NEAREST))
print(c.shape)
