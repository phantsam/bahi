"""Runs Patram's language part in llama.cpp (official build b13718, nothing changed) with picture embeddings as input."""
import ctypes as C
import json
import os
import sys
import time

import numpy as np

i32, u32, f32, vp, b8 = C.c_int32, C.c_uint32, C.c_float, C.c_void_p, C.c_bool


class ModelParams(C.Structure):
    _fields_ = [("devices", vp), ("tensor_buft_overrides", vp), ("n_gpu_layers", i32), ("split_mode", C.c_int), ("load_mode", C.c_int), ("lazy_mode", C.c_int),
                ("main_gpu", i32), ("tensor_split", vp), ("progress_callback", vp), ("progress_user", vp), ("kv_overrides", vp)] + \
               [(n, b8) for n in ("vocab_only", "check_tensors", "use_extra_bufts", "no_host", "no_alloc", "load_mtp")]


class CtxParams(C.Structure):
    _fields_ = [(n, u32) for n in ("n_ctx", "n_batch", "n_ubatch", "n_seq_max", "n_rs_seq", "n_outputs_max", "n_outputs_max_per_seq")] + [("n_threads", i32), ("n_threads_batch", i32)] + \
               [(n, C.c_int) for n in ("ctx_type", "rope_scaling_type", "pooling_type", "attention_type", "flash_attn_type")] + \
               [(n, f32) for n in ("rope_freq_base", "rope_freq_scale", "yarn_ext_factor", "yarn_attn_factor", "yarn_beta_fast", "yarn_beta_slow")] + [("yarn_orig_ctx", u32)] + \
               [("cb_eval", vp), ("cb_eval_user", vp), ("type_k", C.c_int), ("type_v", C.c_int), ("moe_cache_size", C.c_size_t), ("moe_cache_cpu_share", f32), ("kv_offload_dir", vp),
                ("abort_callback", vp), ("abort_data", vp)] + \
               [(n, b8) for n in ("embeddings", "offload_kqv", "no_perf", "op_offload", "swa_full", "kv_unified")] + [("samplers", vp), ("n_samplers", C.c_size_t), ("ctx_other", vp)]


class Batch(C.Structure):
    _fields_ = [("n_tokens", i32), ("token", C.POINTER(i32)), ("embd", C.POINTER(f32)), ("pos", C.POINTER(i32)), ("n_seq_id", C.POINTER(i32)),
                ("seq_id", C.POINTER(C.POINTER(i32))), ("logits", C.POINTER(C.c_int8))]


class Llama:
    def __init__(self, folder, model, n_ctx=8192, n_ubatch=3072, n_seq=4, kv="f16", gpu=99, threads=8, quiet=True):
        folder = os.path.abspath(folder)
        if sys.platform == "win32":
            os.add_dll_directory(folder)
            os.environ["PATH"] = folder + os.pathsep + os.environ["PATH"]  # the CUDA part looks for its libraries here
            self.g, self.l = (C.CDLL(os.path.join(folder, n)) for n in ("ggml.dll", "llama.dll"))
        else:  # the libraries find each other when they are loaded in this order
            for n in sorted(f for f in os.listdir(folder) if f.startswith(("libcudart", "libcublasLt", "libcublas", "libggml-base"))):
                try:
                    C.CDLL(os.path.join(folder, n), mode=C.RTLD_GLOBAL)
                except OSError:
                    pass
            self.g, self.l = (C.CDLL(os.path.join(folder, n), mode=C.RTLD_GLOBAL) for n in ("libggml.so", "libllama.so"))
        L = self.l
        self.g.ggml_backend_load_all_from_path.argtypes = [C.c_char_p]
        LOG = C.CFUNCTYPE(None, C.c_int, C.c_char_p, vp)
        self.log = []
        self._cb = LOG(lambda lv, t, u: self.log.append(t.decode("utf-8", "replace")))
        L.llama_log_set.argtypes = [LOG, vp]
        L.llama_log_set(self._cb, None)
        self.g.ggml_backend_load_all_from_path(os.path.abspath(folder).encode())
        L.llama_model_default_params.restype = ModelParams
        L.llama_context_default_params.restype = CtxParams
        L.llama_model_load_from_file.restype = vp
        L.llama_model_load_from_file.argtypes = [C.c_char_p, ModelParams]
        L.llama_init_from_model.restype = vp
        L.llama_init_from_model.argtypes = [vp, CtxParams]
        L.llama_get_memory.restype = vp
        L.llama_get_memory.argtypes = [vp]
        L.llama_memory_clear.argtypes = [vp, b8]
        L.llama_memory_seq_rm.argtypes = [vp, i32, i32, i32]
        L.llama_memory_seq_cp.argtypes = [vp, i32, i32, i32, i32]
        L.llama_decode.argtypes = [vp, Batch]
        L.llama_get_logits_ith.restype = C.POINTER(f32)
        L.llama_get_logits_ith.argtypes = [vp, i32]
        L.llama_set_causal_attn.argtypes = [vp, b8]
        L.llama_synchronize.argtypes = [vp]
        L.llama_backend_init()
        mp = L.llama_model_default_params()
        mp.n_gpu_layers = gpu
        self.model = L.llama_model_load_from_file(model.encode(), mp)
        if not self.model:
            raise RuntimeError("".join(self.log[-20:]))
        cp = L.llama_context_default_params()
        cp.n_ctx, cp.n_batch, cp.n_ubatch, cp.n_seq_max = n_ctx, n_ubatch, n_ubatch, n_seq
        cp.n_threads = cp.n_threads_batch = threads
        cp.n_outputs_max = 64
        cp.flash_attn_type = 1
        cp.type_k = cp.type_v = {"f16": 1, "q8": 8}[kv]
        cp.kv_unified = True
        self.cp = cp
        self.ctx = L.llama_init_from_model(self.model, cp)
        if not self.ctx:
            raise RuntimeError("".join(self.log[-20:]))
        self.mem = L.llama_get_memory(self.ctx)

    def decode(self, x, pos, seq, want=None, causal=True):
        """x: token ids (1-D int) or embeddings (2-D float). pos, seq: one number per row. want: rows whose logits are needed."""
        n = len(x)
        pos, seqs = np.asarray(pos, np.int32), np.asarray(seq, np.int32)
        ids = (C.POINTER(i32) * n)(*[C.cast(seqs.ctypes.data + 4 * k, C.POINTER(i32)) for k in range(n)])
        one, out = np.ones(n, np.int32), np.zeros(n, np.int8)
        if want is not None:
            out[list(want)] = 1
        b = Batch(n_tokens=n, pos=pos.ctypes.data_as(C.POINTER(i32)), n_seq_id=one.ctypes.data_as(C.POINTER(i32)), seq_id=ids, logits=out.ctypes.data_as(C.POINTER(C.c_int8)))
        if np.ndim(x) == 2:
            a = np.ascontiguousarray(x, np.float32)
            b.embd = a.ctypes.data_as(C.POINTER(f32))
        else:
            a = np.asarray(x, np.int32)
            b.token = a.ctypes.data_as(C.POINTER(i32))
        self.l.llama_set_causal_attn(self.ctx, causal)
        r = self.l.llama_decode(self.ctx, b)
        if r:
            raise RuntimeError(f"llama_decode gave {r}: " + "".join(self.log[-8:]))

    def logits(self, i, n_vocab=100278):
        return np.ctypeslib.as_array(self.l.llama_get_logits_ith(self.ctx, i), (n_vocab,))

    def clear(self):
        self.l.llama_memory_clear(self.mem, True)

    def drop(self, seq, start=0, end=-1):
        self.l.llama_memory_seq_rm(self.mem, seq, start, end)

    def copy(self, a, b, start=0, end=-1):
        self.l.llama_memory_seq_cp(self.mem, a, b, start, end)


def top(z):
    """Best token and its probability."""
    k = int(z.argmax())
    return k, float(1 / np.exp(np.minimum(z - z[k], 0)).sum())


class Words:
    """Token numbers to text, without extra packages."""

    def __init__(self, path):
        with open(path, encoding="utf-8") as f:
            t = json.load(f)
        self.v = {i: k for k, i in t["model"]["vocab"].items()}
        self.v.update({a["id"]: a["content"] for a in t["added_tokens"]})
        self.added = {a["id"] for a in t["added_tokens"]}
        self.special = {a["id"] for a in t["added_tokens"] if a["special"]}
        known = [*range(33, 127), *range(161, 173), *range(174, 256)]
        self.byte = {chr(b): b for b in known}
        self.byte.update({chr(256 + n): b for n, b in enumerate(b for b in range(256) if b not in known)})

    def raw(self, i):
        return self.v[i].encode() if i in self.added else bytes(self.byte[c] for c in self.v[i])

    def __call__(self, ids):
        return b"".join(self.raw(i) for i in ids if i not in self.special).decode("utf-8", "replace")


def guess(own, pool, k):
    """The next tokens, if the last three (or two) were written before in this text or in one from the pool."""
    for n in (3, 2):
        if len(own) < n:
            continue
        key = own[-n:]
        for text, last in [(own, len(own) - n - 1)] + [(p, len(p) - n) for p in pool]:
            for j in range(last, -1, -1):
                if text[j:j + n] == key and text[j + n:j + n + k]:
                    return list(text[j + n:j + n + k])
    return []


def looping(ids, span=96, longest=96):
    """Length of the piece that the last tokens only repeat, at least three times over, or 0."""
    for p in range(1, longest + 1):
        tail = ids[-max(span, 3 * p):]
        if len(tail) >= max(span, 3 * p) and tail[p:] == tail[:-p]:
            return p
    return 0


def unstuck(ids):
    """Where an endless repetition starts, so that it can be cut to one piece."""
    p, i = looping(ids), len(ids)
    while i - p > 0 and ids[i - 1] == ids[i - 1 - p]:
        i -= 1
    return i


class Patram:
    """One picture at a time; several questions can share it, because the picture comes before the question."""
    BOS, LINE, STOP = 100257, 198, {100257, 100265}  # LINE: a line break

    def __init__(self, folder, model, n_ctx=4608, kv="q8", gpu=99, threads=8, ahead=8):
        self.m, self.ahead, self.n_ctx, self.end = Llama(folder, model, n_ctx=n_ctx, n_seq=1, kv=kv, gpu=gpu, threads=threads), ahead, n_ctx, 0

    def look(self, picture):
        """Takes in the picture. Its tokens see each other in both directions, as in the original model."""
        n = len(picture)
        self.m.clear()
        self.m.decode([self.BOS], [0], [0])
        self.m.decode(picture, range(1, n + 1), [0] * n, causal=False)
        self.end = n + 1

    def ask(self, question, max_new=1600, pool=(), guesser=None):
        """Greedy answer to one question about the picture. Guessed tokens are checked, so they change the speed and not the text."""
        m, at = self.m, self.end
        m.drop(0, at)
        m.decode(question, range(at, at + len(question)), [0] * len(question), want=[len(question) - 1])
        at += len(question)
        t, p = top(m.logits(len(question) - 1))
        ids, probs, steps = [t], [p], 1
        room = min(max_new, self.n_ctx - at - 20)  # 20: the longest guess and a little more
        begin, stuck, check = at, 0, 96
        while ids[-1] not in self.STOP and len(ids) < room:
            if len(ids) >= check:
                check = len(ids) + 32
                if looping(ids):  # the model repeats itself: keep one piece, start a new line, go on
                    stuck += 1
                    if stuck > 3:
                        break
                    keep = unstuck(ids)
                    ids, probs = ids[:keep] + [self.LINE], probs[:keep] + [0.0]
                    at, check = begin + keep, keep + 96
                    m.drop(0, at)
            g = (guesser(ids, self.ahead) if guesser else None) or (guess(ids, pool, self.ahead) if self.ahead else [])
            m.decode([ids[-1]] + g, range(at, at + 1 + len(g)), [0] * (1 + len(g)), want=range(1 + len(g)))
            steps += 1
            for j in range(len(g) + 1):
                t, p = top(m.logits(j))
                ids.append(t)
                probs.append(p)
                at += 1
                if t in self.STOP or j == len(g) or t != g[j]:
                    break
            if g:
                m.drop(0, at)  # forget guesses that were wrong
        done = ids[-1] in self.STOP
        return (ids[:-1], probs[:-1], steps, True) if done else (ids, probs, steps, False)
