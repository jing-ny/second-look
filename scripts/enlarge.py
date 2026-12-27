"""Enlarge a panel before SIFT, with a limit on its size, so that one large panel cannot use up the memory (issue #46).

Small panels are enlarged UP times (3x). SIFT needs about 235 bytes for each pixel it is given, so a panel that would come
out above MAX_SIFT_MP megapixels is enlarged less, and one that is above it already is made smaller. Points found on the
result are divided by the factor returned here, so all coordinates stay in the pixels of the original panel."""
import cv2
UP = 3
MAX_SIFT_MP = 8      # about 1.9 GB for SIFT. Measured in docs/METHOD.md, "Memory"

def factor(w, h):
    return UP if w * h * UP * UP <= MAX_SIFT_MP * 1e6 else (MAX_SIFT_MP * 1e6 / (w * h)) ** 0.5

def enlarge(g):
    """(enlarged grey panel, factor used)"""
    f = factor(g.shape[1], g.shape[0])
    return cv2.resize(g, None, fx=f, fy=f, interpolation=cv2.INTER_CUBIC if f >= 1 else cv2.INTER_AREA), f
