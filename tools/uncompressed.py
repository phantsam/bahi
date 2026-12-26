"""What does uncompressed Patram read on the 40 pages of tools/sizes.py? For computers that cannot hold its 15 GB.

python tools/uncompressed.py        needs runs/sizes/Q4_K_M.jsonl, the published weights (PATRAM_MODEL) and the 4-bit file; writes runs/sizes/bf16.jsonl

In rounds: the 4-bit model proposes texts. Then all texts go through the original 16-bit layers, one layer after the other, which shows at every place
what the uncompressed model would have written there. Where that differs from the proposal, the token is fixed and the 4-bit model proposes the rest again.
A text is finished when the uncompressed model agrees with every token, so it is the text that this model writes itself, always taking its best token.
(Two tokens that are equally likely can go either way, as in every calculation with 16 bits.)
"""
import hashlib
import json
import os
import pathlib
import subprocess
import sys
import time

import numpy as np

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "tools")]
from bahi.reader import HOME  # noqa: E402

WORK, OUT = HOME / "uncompressed", ROOT / "runs/sizes/bf16.jsonl"
BOS, STOP = 100257, {100257, 100265}


def load():
    return json.loads((WORK / "texts.json").read_text(encoding="utf-8")) if (WORK / "texts.json").exists() else {}


def save(texts):
    (WORK / "new.json").write_text(json.dumps(texts), encoding="utf-8")
    (WORK / "new.json").replace(WORK / "texts.json")


class Waiting(Exception):
    """The uncompressed model has not confirmed all texts of this page yet."""


def name_of(img):
    return hashlib.sha256(repr(img.size).encode() + img.tobytes()).hexdigest()[:20]


class Small:
    """The small OCR, but every picture only once."""

    def __init__(self, small):
        self.small = small

    def once(self, kind, img, read):
        path = WORK / f"{name_of(img)}.{kind}.json"
        if not path.exists():
            path.write_text(json.dumps(read(img), default=float), encoding="utf-8")
        return json.loads(path.read_text(encoding="utf-8"))

    def __call__(self, img):
        return self.once("text", img, self.small)

    def boxes(self, img):
        return self.once("boxes", img, self.small.boxes)

    def __getattr__(self, name):
        return getattr(self.small, name)


class Eyes:
    """Patram's eyes, but every picture only once."""

    def __init__(self, eyes):
        self.eyes = eyes

    def __getattr__(self, name):
        return getattr(self.eyes, name)

    def __call__(self, img):
        key = name_of(img)
        if not (WORK / f"{key}.npy").exists():
            np.save(WORK / f"{key}.npy", self.eyes(img).astype(np.float32))
        return key


class Proposer:
    """Stands where the reader expects Patram: gives the confirmed texts, and lets the 4-bit model propose the missing ones."""

    def __init__(self, patram, texts):
        self.real, self.texts, self.key, self.inside, self.open = patram, texts, None, None, False

    def look(self, key):
        self.key = key

    def ask(self, question, max_new=1600, pool=(), guesser=None):
        name = f"{self.key} {hashlib.sha256(repr(list(question)).encode()).hexdigest()[:8]} {max_new}"
        x = self.texts.get(name)
        if x is None or x["state"] == "fix":
            if self.inside != self.key:
                self.real.look(np.load(WORK / f"{self.key}.npy"))
                self.inside = self.key
            x = self.texts[name] = self.propose(list(question), max_new, pool, guesser, x)
            save(self.texts)
        self.open |= x["state"] != "ok"
        return x["ids"], x["probs"], 0, x["whole"]

    def propose(self, question, max_new, pool, guesser, old):
        fixed, known, now, m = (old or {}).get("fixed", []), (old or {}).get("ids", []), [], self.real.m
        logits = m.logits

        def forced(i):
            n = len(now[0]) if now else 0
            if n < len(fixed):
                z = np.zeros(100278, np.float32)
                z[fixed[n]] = 1000
                return z
            return logits(i)

        def ahead(ids, k):
            now[:] = [ids]
            if len(ids) < len(fixed):
                return fixed[len(ids):len(ids) + 60]
            for n in (6, 4, 3, 2) if known else ():
                spots = [i + n for i in range(len(known) - n) if known[i:i + n] == ids[-n:]]
                if spots:
                    i = min(spots, key=lambda i: abs(i - len(ids)))
                    return known[i:i + 24]
            return guesser(ids, k) if guesser else []
        m.logits = forced
        try:
            ids, probs, _, whole = self.real.ask(question, max_new, pool, ahead)
        finally:
            m.logits = logits
        # a probability of exactly 0 marks a line break that the reader put in to end an endless repetition
        put = sorted({k for k in (old or {}).get("put", []) if k < len(fixed)} | {k for k, p in enumerate(probs) if p == 0.0})
        return {"state": "check", "key": self.key, "question": question, "ids": list(ids), "probs": [float(p) for p in probs], "whole": whole, "put": put, "start": len(fixed),
                "sure": (old or {}).get("sure", [])[:len(fixed)], "rounds": (old or {}).get("rounds", 0) + 1}


def propose():
    """Goes through the pages as tools/sizes.py does. Pages with all texts confirmed are written to OUT."""
    from PIL import Image

    from bahi.checker import check
    from bahi.closer import look
    from bahi.private import blank, clean
    from bahi.reader import Reader
    from sizes import pages
    texts = load()
    have = {json.loads(x)["id"] for x in OUT.open(encoding="utf-8")} if OUT.exists() else set()
    reader = Reader()
    reader.eyes, reader.patram, reader.small = Eyes(reader.eyes), Proposer(reader.patram, texts), Small(reader.small)
    for f in pages():
        if f.stem in have:
            continue
        pictures, reader.patram.open = {}, False
        row = {"id": f.stem, "model": "Patram1.5-7B, published weights", **reader.read(Image.open(f), pictures=pictures)}
        if reader.patram.open:
            continue
        closer = look(reader, pictures, row, check(row))
        if reader.patram.open:
            continue
        row.pop("sec")
        row["closer"] = [{k: blank(v) if k in ("reply", "small") else v for k, v in x.items() if k != "sec"} for x in closer]
        for a in row["asks"].values():
            a.pop("sec"), a.pop("steps")
        with OUT.open("a", encoding="utf-8", newline="\n") as h:
            h.write(json.dumps(clean(row), ensure_ascii=False) + "\n")
        have.add(f.stem)
    print("proposed", sum(x["state"] == "check" for x in texts.values()), "texts to check,", len(have), "pages finished", flush=True)
    return len(have)


def confirm():
    """Sends all open texts through the original layers, one layer after the other."""
    import torch
    from safetensors import safe_open
    from transformers import AutoConfig
    from transformers.dynamic_module_utils import get_class_from_dynamic_module as get
    src = pathlib.Path(os.environ.get("PATRAM_MODEL", HOME / "model"))
    cfg = AutoConfig.from_pretrained(str(src), trust_remote_code=True).text_config
    cfg._attn_implementation = "sdpa"
    where = json.loads((src / "model.safetensors.index.json").read_text(encoding="utf-8"))["weight_map"]

    def weight(name):
        with safe_open(str(src / where[name]), "pt") as f:
            return f.get_tensor(name)
    texts, groups = load(), {}
    for x in texts.values():
        if x["state"] == "check":
            groups.setdefault(x["key"], []).append(x)
    if not groups:
        return
    begin, table, runs = time.time(), weight("model.language_model.embed_tokens.weight"), []
    with torch.inference_mode():
        for key, asks in groups.items():  # one row of tokens: picture, then every question with its answer; the answers do not see each other
            picture = torch.from_numpy(np.load(WORK / f"{key}.npy")).to(torch.bfloat16)
            n = len(picture) + 1
            parts, place, spans = [table[torch.tensor([BOS])], picture], [*range(n)], []
            for x in asks:
                ids = x["question"] + x["ids"]
                parts.append(table[torch.tensor(ids)])
                spans.append((len(place), len(ids)))
                place += range(n, n + len(ids))
            see = torch.zeros(len(place), len(place), dtype=torch.bool)
            see[0, 0] = True
            see[1:n, :n] = True  # the parts of the picture see each other in both directions
            for a, k in spans:
                see[a:a + k, :n] = True
                see[a:a + k, a:a + k] = torch.ones(k, k, dtype=torch.bool).tril()
            runs.append([torch.cat(parts).cuda()[None], torch.tensor(place).cuda()[None], see, spans, asks])
        del table
        rope = {"scaled": get("modeling_patram15.Patram15RotaryEmbedding", str(src))(cfg).cuda(), "default": get("modeling_patram15.Patram15RotaryEmbedding", str(src))(cfg, rope_type="default").cuda()}
        torch.set_default_dtype(torch.bfloat16)
        layer = get("modeling_patram15.Patram15DecoderLayer", str(src))(cfg, 0).cuda().eval()
        norm = get("modeling_patram15.Patram15RMSNorm", str(src))(cfg.hidden_size, cfg.rms_norm_eps).cuda()
        torch.set_default_dtype(torch.float32)
        for i in range(cfg.num_hidden_layers):
            for name, p in layer.named_parameters():
                p.copy_(weight(f"model.language_model.layers.{i}.{name}"))
            turn = rope["scaled" if i in cfg.rope_scaling_layers else "default"]
            for r in runs:
                r[0] = layer(r[0], position_embeddings=turn(r[0], r[1]), attention_mask=r[2].cuda()[None, None])[0]
        del layer
        torch.cuda.empty_cache()
        norm.weight.copy_(weight("model.language_model.norm.weight"))
        head = weight("lm_head.weight").cuda()
        same = seen = 0
        for h, _, _, spans, asks in runs:
            for (a, k), x in zip(spans, asks):
                q, ids = len(x["question"]), x["ids"]
                z = (norm(h[0, a + q - 1:a + k]) @ head.T).float()  # one more place than the text has tokens: there it should stop
                best, p = z.argmax(-1).tolist(), z.softmax(-1)
                top = p.max(-1).values.tolist()
                put, start = set(x["put"]), x["start"]
                wrong = next((j for j in range(start, len(ids)) if j not in put and best[j] != ids[j]), None)
                seen += (wrong if wrong is not None else len(ids)) - start
                same += wrong is None
                sure = x["sure"] + [0.0 if j in put else top[j] for j in range(start, len(ids) if wrong is None else wrong)]
                if wrong is None and x["whole"] and best[len(ids)] not in STOP and start <= len(ids):
                    wrong = len(ids)  # the text goes on
                if wrong is None:
                    x.update(state="ok", probs=sure)
                elif best[wrong] in STOP:  # the text ends earlier
                    x.update(state="ok", ids=ids[:wrong], probs=sure, whole=True)
                else:
                    x.update(state="fix", fixed=ids[:wrong] + [best[wrong]], sure=sure + [top[wrong]])
    save(texts)
    print(f"{sum(map(len, groups.values()))} texts checked in {time.time() - begin:.0f} s, {same} agree in every token, {seen} tokens agree before the first difference; "
          f"{sum(x['state'] == 'fix' for x in texts.values())} texts to propose again", flush=True)


def main():
    WORK.mkdir(exist_ok=True)
    from sizes import pages

    def step(what):
        """In its own process, so that the card is empty for the next one. Everything is saved, so after an error of the card it goes on where it was."""
        for left in (2, 1, 0):
            if subprocess.run([sys.executable, __file__, what], check=not left).returncode == 0:
                return
    for n in range(80):
        step("propose")
        if OUT.exists() and len(OUT.read_text(encoding="utf-8").splitlines()) == len(pages()):
            break
        step("confirm")
    texts = load()
    OUT.with_suffix(".json").write_text(json.dumps({"file_gb": 14.6, "rounds": max(x["rounds"] for x in texts.values()), "texts": len(texts), "changed": sum(x["rounds"] > 1 for x in texts.values())}), encoding="utf-8")


if __name__ == "__main__":
    {"propose": propose, "confirm": confirm}.get(" ".join(sys.argv[1:]), main)()
