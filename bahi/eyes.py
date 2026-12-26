"""Patram's eyes (vision part and adapter, unchanged, 16 bit) in PyTorch: page picture to embeddings for the language part."""
import json
import sys

import torch


class Eyes:
    def __init__(self, src, weights, device="cuda", at_once=3):
        from transformers import AutoConfig, AutoProcessor
        from transformers.dynamic_module_utils import get_class_from_dynamic_module as get
        cfg = AutoConfig.from_pretrained(src, trust_remote_code=True)
        cfg.vision_config._attn_implementation = cfg.adapter_config._attn_implementation = "sdpa"
        self.proc = AutoProcessor.from_pretrained(src, trust_remote_code=True)
        self.layers = [k % cfg.vision_config.num_hidden_layers for k in cfg.adapter_config.vision_feature_layers]
        self.dev, self.type = device, torch.float16 if device == "cuda" else torch.float32
        torch.set_default_dtype(self.type)  # built at the final size: small computers run out of memory otherwise
        try:
            self.tower = get("modeling_patram15.Patram15VisionTower", src)(cfg.vision_config, num_layers=max(self.layers) + 1).to(device).eval()
            self.adapter = get("modeling_patram15.Patram15Adapter", src)(cfg.vision_config, cfg.adapter_config).to(device).eval()
        finally:
            torch.set_default_dtype(torch.float32)
        self.group = sys.modules[type(self.adapter).__module__].group_visual_inputs
        with open(weights, "rb") as f:  # read piece by piece: mapping big files fails on computers with little memory
            size = int.from_bytes(f.read(8), "little")
            names = json.loads(f.read(size))
            names.pop("__metadata__", None)
            put = {"tower." + k: v for k, v in self.tower.state_dict().items()} | {"adapter." + k: v for k, v in self.adapter.state_dict().items()}
            assert set(put) | {"extra"} == set(names), "this file does not fit the model"
            for name, m in names.items():
                f.seek(8 + size + m["data_offsets"][0])
                x = torch.frombuffer(bytearray(f.read(m["data_offsets"][1] - m["data_offsets"][0])), dtype=torch.float16).view(m["shape"])
                if name == "extra":
                    self.extra = x.float()
                else:
                    put[name].copy_(x)
        self.patch, self.base, self.at_once = cfg.image_patch_token_id, cfg.text_config.vocab_size, at_once

    @torch.inference_mode()
    def __call__(self, img):
        """Embeddings of the whole picture block."""
        x = self.proc(text=["<|image|>"], images=[img], return_tensors="pt")
        ids = x["input_ids"][0]
        ids = ids[ids >= self.base]
        g = x["image_grids"]
        px, pool = self.group(x["pixel_values"], x["image_token_pooling"], torch.tensor([1]), x["image_num_crops"], g[:, :2].prod(1) + g[:, 2:].prod(1))
        b, v, n, _ = px.shape
        seen = []
        for part in px.view(b * v, n, -1).split(self.at_once):  # a few tiles at a time keep the memory small
            h = self.tower(part.to(self.dev, self.type))
            seen.append(torch.cat([h[i] for i in self.layers], -1))
        f = self.adapter(torch.cat(seen).view(b, v * n, -1), pool.to(self.dev)).float().cpu()
        e = self.extra[ids - self.base].clone()
        e[ids == self.patch] += f
        if self.dev == "cuda":
            torch.cuda.empty_cache()
        return e.numpy()

    def question(self, text):
        return self.proc.tokenizer(f"<|im_start|>user\n{text}<|im_end|>\n<|im_start|>assistant\n")["input_ids"]
