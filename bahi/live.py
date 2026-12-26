"""Connects the web page with Patram: one picture in, one checked bill and its pictures out."""
from PIL import Image

from .checker import check
from .reader import Reader


class LiveReader:
    def __init__(self, **kw):
        self.reader = Reader(**kw)

    def read_file(self, path, own=None, known=()):
        pictures = {}
        with Image.open(path) as img:
            img.load()
            row = self.reader.read(img, pictures=pictures)
        return check(row, own, known), pictures
