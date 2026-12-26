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


def trim(img):
    """Cuts off empty white and black bars around a scan, and a lone page number below or above the photo. They cost resolution."""
    g = np.asarray(img.convert("L").resize((max(1, img.width // 4), max(1, img.height // 4)), Image.BOX), float)
    y0, y1, x0, x1 = 0, g.shape[0], 0, g.shape[1]

    def plain(line):
        """One even tone, or white paper with black bars left and right."""
        end = (line < 12) | (line > 243)
        return bool(line.std() < 4 and end.all() or end.mean() > 0.995 and np.count_nonzero(np.abs(np.diff(line)) > 60) <= 4)

    def lone(rows):
        """Something as narrow as a page number between empty rows: how many rows to skip, else 0."""
        n = next((i for i, r in enumerate(rows) if plain(r)), len(rows))
        if not 0 < n < 0.04 * len(rows):
            return 0
        gap = next((i for i, r in enumerate(rows[n:]) if not plain(r)), 0)
        marked = np.flatnonzero((np.ptp(rows[:n], 0) > 60))
        return n if gap > 0.01 * len(rows) and len(marked) and np.ptp(marked) < 0.08 * rows.shape[1] else 0

    for _ in range(3):  # bars can stand inside bars
        for _ in range(2):
            while y1 - y0 > 60 and plain(g[y0, x0:x1]):
                y0 += 1
            while y1 - y0 > 60 and plain(g[y1 - 1, x0:x1]):
                y1 -= 1
            y0 += lone(g[y0:y1, x0:x1])
            y1 -= lone(g[y0:y1, x0:x1][::-1])
        while x1 - x0 > 60 and plain(g[y0:y1, x0]):
            x0 += 1
        while x1 - x0 > 60 and plain(g[y0:y1, x1 - 1]):
            x1 -= 1
    if (y1 - y0) * (x1 - x0) > 0.95 * g.size:
        return img
    m = 3
    return img.crop((max(0, x0 - m) * 4, max(0, y0 - m) * 4, min(img.width, (x1 + m) * 4), min(img.height, (y1 + m) * 4)))


def upright(img, small=None):
    """Turns a page that lies on its side or on its head. The small OCR also reads words that stand upright like towers, so the shape
    of the text boxes tells whether the page lies on its side; a few long lines, read both ways round, tell which side is up."""
    if small is None:
        return img
    boxes = small.boxes(img)
    if len(boxes) < 4:
        return img
    side = sum(y1 - y0 > x1 - x0 for x0, y0, x1, y1 in boxes) > len(boxes) / 2
    lines = [img.crop(b) for b in sorted(boxes, key=lambda b: -max(b[2] - b[0], b[3] - b[1]))[1:9]]
    first, second = (90, 270) if side else (0, 180)
    a, b = (sum(small.line(x.rotate(turn, expand=True)) for x in lines) for turn in (first, second))
    turn = second if b > 1.5 * a else first
    return img.rotate(turn, expand=True) if turn else img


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
