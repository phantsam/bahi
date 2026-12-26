"""Turns Patram 1.5 into two files for the fast reader. Nothing is retrained and nothing is rounded here.

python tools/convert.py MODEL_FOLDER OUT_FOLDER
  patram-bf16.gguf      language part in the OLMo layout of llama.cpp (16 bits as published; norms with 32 bits)
  eyes.safetensors      vision part, adapter and the picture tokens (16 bits)
Then, for example: llama-quantize patram-bf16.gguf patram-Q4_K_M.gguf Q4_K_M
"""
import json
import pathlib
import struct
import sys

import gguf
import numpy as np

TEXT = "model.language_model."
EYES = {"model.vision_tower.": "tower.", "model.adapter.": "adapter.", TEXT + "embed_tokens.extra_weight": "extra"}


class Published:
    """The published files of the model, read piece by piece without loading them whole."""

    def __init__(self, folder):
        self.folder = pathlib.Path(folder)
        self.config = json.loads((self.folder / "config.json").read_text(encoding="utf-8"))["text_config"]
        self.where = json.loads((self.folder / "model.safetensors.index.json").read_text(encoding="utf-8"))["weight_map"]
        self.open = {}

    def __call__(self, name):
        """One tensor as raw 16-bit words (bfloat16)."""
        path = self.folder / self.where[name]
        if path not in self.open:
            with open(path, "rb") as f:
                size = struct.unpack("<Q", f.read(8))[0]
                self.open[path] = json.loads(f.read(size)), 8 + size, np.memmap(path, np.uint8, "r")
        about, start, data = self.open[path]
        about = about[name]
        assert about["dtype"] == "BF16", name
        a, b = about["data_offsets"]
        return data[start + a:start + b].view(np.uint16).reshape(about["shape"])


def full(x):
    """bfloat16 is the upper half of a 32-bit number."""
    return (x.astype(np.uint32) << 16).view(np.float32)


def write_eyes(model, path):
    from safetensors.numpy import save_file
    out = {}
    for name in model.where:
        for begin, new in EYES.items():
            if name.startswith(begin):
                out[new + name[len(begin):]] = full(model(name)).astype(np.float16)
    assert all(np.isfinite(x).all() for x in out.values()), "a number does not fit into 16 bits"
    save_file(out, str(path))
    print(path.name, len(out), "tensors", flush=True)


def describe(w, c, tokenizer):
    """Everything that llama.cpp must know about the model besides its numbers."""
    layers, scaling, size = c["num_hidden_layers"], c["rope_scaling"], c["vocab_size"]
    w.add_name("Patram 1.5 7B, language part")
    w.add_license("apache-2.0")
    w.add_file_type(gguf.LlamaFileType.MOSTLY_BF16)
    w.add_context_length(c["max_position_embeddings"])
    w.add_embedding_length(c["hidden_size"])
    w.add_block_count(layers)
    w.add_feed_forward_length(c["intermediate_size"])
    w.add_head_count(c["num_attention_heads"])
    w.add_head_count_kv(c["num_key_value_heads"])
    w.add_layer_norm_rms_eps(c["rms_norm_eps"])
    w.add_rope_freq_base(c["rope_theta"])
    w.add_rope_dimension_count(c["head_dim"])
    w.add_rope_scaling_type(gguf.RopeScalingType.YARN)
    w.add_rope_scaling_factor(scaling["factor"])
    w.add_rope_scaling_orig_ctx_len(scaling["original_max_position_embeddings"])
    w.add_rope_scaling_yarn_beta_fast(scaling["beta_fast"])
    w.add_rope_scaling_yarn_beta_slow(scaling["beta_slow"])
    # llama.cpp gives plain positions to the layers marked here. Patram has them in every fourth layer. The window is as long as the context, so nothing is cut.
    w.add_sliding_window(c["max_position_embeddings"])
    w.add_sliding_window_pattern([i not in c["rope_scaling_layers"] for i in range(layers)])
    words, kinds = [f"[PAD{i}]" for i in range(size)], [gguf.TokenType.UNUSED] * size
    for word, i in tokenizer["model"]["vocab"].items():
        if i < size:
            words[i], kinds[i] = word, gguf.TokenType.NORMAL
    for a in tokenizer["added_tokens"]:
        if a["id"] < size:
            words[a["id"]], kinds[a["id"]] = a["content"], gguf.TokenType.CONTROL if a["special"] else gguf.TokenType.USER_DEFINED
    w.add_tokenizer_model("gpt2")
    w.add_tokenizer_pre("olmo")
    w.add_token_list(words)
    w.add_token_types(kinds)
    w.add_token_merges([" ".join(m) if isinstance(m, list) else m for m in tokenizer["model"]["merges"]])
    w.add_bos_token_id(100257)
    w.add_eos_token_id(100265)
    w.add_pad_token_id(100277)
    w.add_add_bos_token(False)


def write_language(model, path):
    c = model.config
    w = gguf.GGUFWriter(str(path), "olmo2", use_temp_file=False)
    describe(w, c, json.loads((model.folder / "tokenizer.json").read_text(encoding="utf-8")))

    def matrix(name, x):
        x = np.ascontiguousarray(x)
        w.add_tensor(name, x.view(np.uint8).reshape(*x.shape[:-1], x.shape[-1] * 2), raw_dtype=gguf.GGMLQuantizationType.BF16)

    def norm(name, x):
        w.add_tensor(name, full(x))

    matrix("token_embd.weight", model(TEXT + "embed_tokens.weight"))
    matrix("output.weight", model("lm_head.weight"))
    norm("output_norm.weight", model(TEXT + "norm.weight"))
    wide, inner = c["hidden_size"], c["intermediate_size"]
    for i in range(c["num_hidden_layers"]):
        old, new = f"{TEXT}layers.{i}.", f"blk.{i}."
        qkv, up_gate = model(old + "self_attn.qkv_proj.weight"), model(old + "mlp.up_gate_proj.weight")  # Patram keeps these glued together
        for k, x in enumerate("qkv"):
            matrix(f"{new}attn_{x}.weight", qkv[k * wide:(k + 1) * wide])
        matrix(new + "attn_output.weight", model(old + "self_attn.o_proj.weight"))
        matrix(new + "ffn_up.weight", up_gate[:inner])
        matrix(new + "ffn_gate.weight", up_gate[inner:])
        matrix(new + "ffn_down.weight", model(old + "mlp.down_proj.weight"))
        norm(new + "attn_q_norm.weight", model(old + "self_attn.q_norm.weight"))
        norm(new + "attn_k_norm.weight", model(old + "self_attn.k_norm.weight"))
        norm(new + "post_attention_norm.weight", model(old + "post_attn_norm.weight"))
        norm(new + "post_ffw_norm.weight", model(old + "post_mlp_norm.weight"))
    w.write_header_to_file()
    w.write_kv_data_to_file()
    w.write_tensors_to_file()
    w.close()
    print(path.name, "written", flush=True)


if __name__ == "__main__":
    source, target = Published(sys.argv[1]), pathlib.Path(sys.argv[2])
    write_eyes(source, target / "eyes.safetensors")
    write_language(source, target / "patram-bf16.gguf")
