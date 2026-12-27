"""A small classic OCR (PP-OCRv4, 15 MB, runs on the processor) next to Patram. It supplies no amount, no bill number and no date. It does two jobs:
its text is offered to Patram as guesses, which Patram accepts or refuses token by token, and its digits are a second witness."""
import os
import re
import sys

import numpy as np

SEP = {"td": "</td><td>", "th": "</th><th>", "|": " | "}
ROW = {"td": "</td></tr><tr><td>", "th": "</th></tr><tr><td>", "|": "\n"}


class Small:
    def __init__(self, threads=8):
        extra = os.environ.get("BAHI_PACKAGES")  # a folder with rapidocr, when it is not installed
        if extra and extra not in sys.path:
            sys.path.append(extra)
        from rapidocr_onnxruntime import RapidOCR
        self.ocr = RapidOCR(intra_op_num_threads=threads)

    def __call__(self, img):
        """Rows from top to bottom, each a list of [text, score, box] from left to right. The box is in thousandths of the picture."""
        found, _ = self.ocr(np.asarray(img.convert("RGB"))[:, :, ::-1], use_cls=False)
        boxes, size = [], np.array([img.width, img.height]) / 1000
        for quad, text, score in found or []:
            q = np.asarray(quad, float)
            boxes.append((q[:, 1].mean(), np.ptp(q[:, 1]), q[:, 0].min(), text, round(float(score), 3), [int(v) for v in (*(q.min(0) / size), *(q.max(0) / size))]))
        rows = []
        for b in sorted(boxes):
            if rows and b[0] - rows[-1][-1][0] < 0.5 * min(b[1], rows[-1][-1][1]):
                rows[-1].append(b)
            else:
                rows.append([b])
        return [[list(b[3:]) for b in sorted(r, key=lambda b: b[2])] for r in rows]

    def boxes(self, img, size=800):
        """Where text stands, without reading it: boxes in pixels."""
        k = min(1.0, size / max(img.size))
        found, _ = self.ocr(np.asarray(img.convert("RGB").resize((max(1, round(img.width * k)), max(1, round(img.height * k)))))[:, :, ::-1], use_cls=False, use_rec=False)
        return [tuple(int(v / k) for v in (*np.min(q, 0), *np.max(q, 0))) for q in (np.asarray(q, float) for q in found or [])]

    def line(self, img):
        """How well one cut-out line can be read: number of characters x certainty, 0 when the reader is unsure."""
        found, _ = self.ocr(np.asarray(img.convert("RGB"))[:, :, ::-1], use_det=False, use_cls=False)
        return sum(len(text) * score for text, score in ((x[-2], float(x[-1])) for x in found or []) if score > 0.8)

    def letters(self, img):
        """One line, character by character: [(character, {character: probability})]. It shows where the reader hesitates."""
        r = self.ocr.text_rec
        a = np.asarray(img.convert("RGB"))[:, :, ::-1]
        shape = r.resize_norm_img(a, max(r.rec_image_shape[2] / r.rec_image_shape[1], a.shape[1] / a.shape[0]))
        p, names = r.session(shape[None].astype(np.float32))[0][0], r.postprocess_op.character
        k = p.argmax(1)
        return [(names[k[i]], {names[j]: float(p[i][j]) for j in np.argsort(-p[i])[:8] if j}) for i in range(len(k)) if k[i] and (i == 0 or k[i] != k[i - 1])]


def bare(s):
    """Letters and digits only, without tags, spaces and column marks."""
    return re.sub(r"<[^<>]*>|[\s|]", "", s)


def spaced(s):
    """The small OCR glues words together. Puts spaces back where print nearly always has them."""
    s = re.sub(r"(?<=[A-Za-z)\].])([:&@(])", r" \1", s)
    s = re.sub(r"([:&@,)])(?=[A-Za-z0-9(])", r"\1 ", s)
    s = re.sub(r"(?<=[a-z])(?=[A-Z])|(?<=[A-Za-z]\.)(?=[A-Z][A-Za-z])|(?<=[A-Z]{3})(?=\d+\.\d\d)", " ", s)
    return re.sub(r"(?<=\d), (?=\d{2,3}\b)", ",", s)


class Guesser:
    """Finds the place in the small OCR's text that matches what Patram wrote last, and offers what follows there."""

    def __init__(self, rows, words, encode, fallback=(), k=16):
        self.words, self.encode, self.k, self.pool = words, encode, k, list(fallback)
        self.items = [(re.sub(r"\s", "", t), last == len(r) - 1) for r in rows for last, (t, *_) in enumerate(r) if t.strip()]
        self.text, self.start, self.item = "", [], []
        for n, (t, _) in enumerate(self.items):
            self.start.append(len(self.text))
            self.item += [n] * len(t)
            self.text += t
        self.at, self.done, self.raw = 0, 0, b""

    def piece(self, i, skip, out):
        """The rest of an item after its first `skip` characters, with spaces put back."""
        full, n = spaced(self.items[i][0]), 0
        for j, c in enumerate(full):
            if n == skip:
                return full[j:].lstrip() if out[-1:] in " \n>" else full[j:]
            n += c != " "
        return ""

    def follow(self, out):
        """Text that should come next, or None."""
        shape = "|" if " | " in out[-600:] else "\n"
        tag = re.findall(r"<(/?)(t[dhr]|table)>", out[-400:])
        if tag and out.rfind("<table") > out.rfind("</table"):
            shape = next((t for c, t in reversed(tag) if t in ("td", "th")), "td")
        opened = bool(re.search(r"<t[dh]>\s*$|\| $|\n$", out)) or not out
        if not opened and re.search(r"<[^>]*$", out[-12:]):
            return None  # inside a tag: the general guess knows how it goes on
        tail = bare(out[-120:])[-24:]
        for n in (12, 8, 5, 4, 3):
            if len(tail) < n:
                continue
            j = self.text.find(tail[-n:], max(0, self.at - 40))
            if j < 0 and n >= 8:
                j = self.text.find(tail[-n:])
            if j >= 0:
                break
        else:
            return None
        p = j + n
        self.at = p
        if p >= len(self.text):
            return None
        i = self.item[p]
        inside = p > self.start[i]
        s, q = "", p
        while len(s) < 60 and i < len(self.items):
            if not inside and not opened:
                s += (ROW if self.items[i - 1][1] else SEP).get(shape, "\n") if i else ""
            s += self.piece(i, q - self.start[i] if inside else 0, out)
            i, inside, opened = i + 1, False, False
        return s

    def __call__(self, ids, _):
        from .engine import guess
        self.raw += b"".join(b"" if t in self.words.special else self.words.raw(t) for t in ids[self.done:])
        self.done = len(ids)
        out = self.raw.decode("utf-8", "ignore")
        s = self.follow(out) if out else None
        if s:
            return self.encode(s)[:self.k]
        return guess(ids, self.pool, 8)
