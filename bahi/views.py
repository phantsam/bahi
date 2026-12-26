"""Prepares a page for reading: level, without empty paper, in two enlarged halves. Taken from the Track 3 project Gawah."""
import numpy as np
from PIL import Image, ImageFilter


def content_box(img):
    """Rows and columns that hold ink, so that empty paper is not enlarged."""
    g = np.asarray(img.convert("L"), float)
    ink = g < np.median(g) - 60
    ys, xs = np.flatnonzero(ink.mean(1) > 0.004), np.flatnonzero(ink.mean(0) > 0.002)
    if len(ys) < 50 or len(xs) < 50:
        return 0, 0, img.width, img.height
    return max(0, xs[0] - 15), max(0, ys[0] - 15), min(img.width, xs[-1] + 15), min(img.height, ys[-1] + 15)


def tilt(img, most=8.0):
    """Angle in degrees that makes the text lines level: at the right angle, inked and empty rows differ most."""
    small = img.convert("L")
    small = small.resize((700, max(1, round(700 * img.height / img.width))), Image.BILINEAR)
    # strokes are darker than what lies directly around them; wood grain and shadows hardly are
    around = np.asarray(small.filter(ImageFilter.GaussianBlur(9)), float)
    ink = Image.fromarray(((np.asarray(small, float) < around - 28) * 255).astype("uint8"))

    def contrast(a):
        rows = np.asarray(ink.rotate(a, Image.BILINEAR), float)[:, 60:-60].sum(1)
        return float((np.diff(rows) ** 2).sum())

    best = max(np.arange(-most, most + 0.1, 0.5), key=contrast)
    best = max(np.arange(best - 0.4, best + 0.45, 0.1), key=contrast)
    return round(float(best), 1) if abs(best) < most - 0.6 and contrast(best) > 1.1 * contrast(0) else 0.0


def straight(img):
    a = tilt(img)
    paper = tuple(int(x) for x in np.median(np.asarray(img.convert("RGB")).reshape(-1, 3), 0))
    return img.convert("RGB").rotate(a, Image.BICUBIC, expand=True, fillcolor=paper) if a else img


def halves(img):
    """The page, made level, in two enlarged parts, cut at the emptiest place near the middle so that no line is cut."""
    img = straight(img)
    x0, y0, x1, y1 = content_box(img)
    g = np.asarray(img.convert("L").crop((x0, y0, x1, y1)), float)
    ink = (g < np.median(g) - 60).mean(1)
    h = len(ink)
    soft = np.convolve(ink, np.ones(9) / 9, "same")
    mid = np.arange(int(h * 0.35), int(h * 0.65))
    cut = int(mid[np.argmin(soft[mid] + 0.02 * np.abs(mid / h - 0.5))])

    def part(a, b):
        c = img.crop((x0, y0 + a, x1, y0 + b))
        k = max(1.0, min(1.6, 2000 / c.width))
        return c.resize((int(c.width * k), int(c.height * k)), Image.LANCZOS)

    return part(0, cut), part(cut, h)
