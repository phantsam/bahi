"""Turns Patram 1.5 into two files for the fast reader. Nothing is retrained and nothing is rounded here.

python tools/convert.py MODEL_FOLDER OUT_FOLDER
  patram-bf16.gguf      language part in the OLMo 3 layout of llama.cpp (BF16 as published; norms as F32)
  eyes.safetensors      vision part, adapter and the picture tokens (16 bit)
Then, for example: llama-quantize patram-bf16.gguf patram-Q4_K_M.gguf Q4_K_M
"""
import json,sys,struct,mmap,time
import numpy as np, gguf
from gguf import GGMLQuantizationType as Q
src,folder=sys.argv[1],sys.argv[2]; out=folder+'/patram-bf16.gguf'; only=sys.argv[3] if len(sys.argv)>3 else ''
cfg=json.load(open(src+'/config.json'))['text_config']
idx=json.load(open(src+'/model.safetensors.index.json'))['weight_map']
files={}
def raw(name):
    f=idx[name]
    if f not in files:
        h=open(f'{src}/{f}','rb'); n=struct.unpack('<Q',h.read(8))[0]; files[f]=(json.loads(h.read(n)),8+n,np.memmap(f'{src}/{f}',np.uint8,'r'))
    meta,base,mm=files[f]; m=meta[name]; assert m['dtype']=='BF16'
    a,b=m['data_offsets']; return mm[base+a:base+b].view(np.uint16).reshape(m['shape'])
def eyes():
    from safetensors.numpy import save_file
    d={}
    for k in idx:
        for a,b in (('model.vision_tower.','tower.'),('model.adapter.','adapter.'),('model.language_model.embed_tokens.extra_weight','extra')):
            if k.startswith(a): d[b+k[len(a):] if b!='extra' else b]=(raw(k).astype(np.uint32)<<16).view(np.float32).astype(np.float16)
    big=max(float(np.abs(v).max()) for v in d.values()); assert np.isfinite(big),big
    save_file(d,folder+'/eyes.safetensors'); print('eyes written,',len(d),'tensors, largest value',big)
eyes()
if only=='eyes': sys.exit()
w=gguf.GGUFWriter(out,'olmo2',use_temp_file=False)
w.add_name('Patram 1.5 7B, language part'); w.add_license('apache-2.0'); w.add_file_type(gguf.LlamaFileType.MOSTLY_BF16)
n=cfg['num_hidden_layers']; rs=cfg['rope_scaling']
w.add_context_length(cfg['max_position_embeddings']); w.add_embedding_length(cfg['hidden_size']); w.add_block_count(n)
w.add_feed_forward_length(cfg['intermediate_size']); w.add_head_count(cfg['num_attention_heads']); w.add_head_count_kv(cfg['num_key_value_heads'])
w.add_layer_norm_rms_eps(cfg['rms_norm_eps']); w.add_rope_freq_base(cfg['rope_theta']); w.add_rope_dimension_count(cfg['head_dim'])
w.add_rope_scaling_type(gguf.RopeScalingType.YARN); w.add_rope_scaling_factor(rs['factor']); w.add_rope_scaling_orig_ctx_len(rs['original_max_position_embeddings'])
w.add_rope_scaling_yarn_beta_fast(rs['beta_fast']); w.add_rope_scaling_yarn_beta_slow(rs['beta_slow'])
# llama.cpp gives plain positions to the layers marked here. Patram has them in every fourth layer. The window is as long as the context, so nothing is cut.
w.add_sliding_window(cfg['max_position_embeddings']); w.add_sliding_window_pattern([i not in cfg['rope_scaling_layers'] for i in range(n)])
t=json.load(open(src+'/tokenizer.json',encoding='utf-8')); V=cfg['vocab_size']; toks=[f'[PAD{i}]' for i in range(V)]; typ=[gguf.TokenType.UNUSED]*V
for k,i in t['model']['vocab'].items():
    if i<V: toks[i]=k; typ[i]=gguf.TokenType.NORMAL
for a in t['added_tokens']:
    if a['id']<V: toks[a['id']]=a['content']; typ[a['id']]=gguf.TokenType.CONTROL if a['special'] else gguf.TokenType.USER_DEFINED
w.add_tokenizer_model('gpt2'); w.add_tokenizer_pre('olmo'); w.add_token_list(toks); w.add_token_types(typ)
w.add_token_merges([' '.join(m) if isinstance(m,list) else m for m in t['model']['merges']])
w.add_bos_token_id(100257); w.add_eos_token_id(100265); w.add_pad_token_id(100277); w.add_add_bos_token(False)
def mat(name,a): a=np.ascontiguousarray(a); w.add_tensor(name,a.view(np.uint8).reshape(*a.shape[:-1],a.shape[-1]*2),raw_dtype=Q.BF16)
def vec(name,a): w.add_tensor(name,(a.astype(np.uint32)<<16).view(np.float32))
P='model.language_model.'
mat('token_embd.weight',raw(P+'embed_tokens.weight')); mat('output.weight',raw('lm_head.weight')); vec('output_norm.weight',raw(P+'norm.weight'))
d=cfg['hidden_size']; ff=cfg['intermediate_size']
for i in range(n):
    L=f'{P}layers.{i}.'; B=f'blk.{i}.'
    qkv=raw(L+'self_attn.qkv_proj.weight'); ug=raw(L+'mlp.up_gate_proj.weight')
    for j,x in enumerate('qkv'): mat(f'{B}attn_{x}.weight',qkv[j*d:(j+1)*d])
    mat(B+'attn_output.weight',raw(L+'self_attn.o_proj.weight')); mat(B+'ffn_up.weight',ug[:ff]); mat(B+'ffn_gate.weight',ug[ff:]); mat(B+'ffn_down.weight',raw(L+'mlp.down_proj.weight'))
    vec(B+'attn_q_norm.weight',raw(L+'self_attn.q_norm.weight')); vec(B+'attn_k_norm.weight',raw(L+'self_attn.k_norm.weight'))
    vec(B+'post_attention_norm.weight',raw(L+'post_attn_norm.weight')); vec(B+'post_ffw_norm.weight',raw(L+'post_mlp_norm.weight'))
s=time.time(); w.write_header_to_file(); w.write_kv_data_to_file(); w.write_tensors_to_file(); w.close(); print('written in',round(time.time()-s),'s')
