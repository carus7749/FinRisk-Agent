"""Local quantized retrieval, no Groq calls."""
from functools import lru_cache
from pathlib import Path
from hashlib import sha256
import re
import numpy as np
from sklearn.preprocessing import normalize
from retrieval import TERMS,index,search

ROOT = Path("data/neural")
MODES = ("baseline","bm25","dense","hybrid","rerank")


@lru_cache(None)
def model(name):
    import onnxruntime as ort
    from tokenizers import Tokenizer
    tok = Tokenizer.from_file(str(ROOT/f"{name}-tokenizer.json"))
    tok.enable_padding()
    tok.enable_truncation(max_length=256 if name=="encoder" else 384)
    opt = ort.SessionOptions()
    opt.intra_op_num_threads = 3
    opt.log_severity_level = 3
    return tok,ort.InferenceSession(str(ROOT/f"{name}-model_quantized.onnx"),opt)


def predict(name,items):
    tok,m = model(name)
    enc = tok.encode_batch(items)
    inputs = {k:np.asarray([getattr(e,v) for e in enc],dtype=np.int64)
              for k,v in zip(("input_ids","attention_mask","token_type_ids"),
                             ("ids","attention_mask","type_ids"))}
    out = m.run(None,inputs)[0]
    if name=="rerank":
        return out[:,0]
    mask = inputs["attention_mask"][:,:,None]
    return normalize((out*mask).sum(1)/mask.sum(1))


@lru_cache(None)
def vectors():
    texts = [d["text"] for d in index()[0]]
    sig = sha256("\n".join(texts).encode())
    for f in sorted(ROOT.glob("encoder-*")):
        sig.update(f.read_bytes())
    path = ROOT/(sig.hexdigest()+".npy")
    if path.exists():
        return np.load(path,allow_pickle=False)
    x = np.vstack([predict("encoder",texts[i:i+8]) for i in range(0,len(texts),8)])
    np.save(path,x)
    return x


def retrieve(question,mode):
    if mode=="baseline":
        return search(question)
    if re.search(r"苹果|谷歌|腾讯|英伟达|apple|amazon|google|nvidia|20(?:2[6-9]|[3-9]\d)",question,re.I):
        return []

    q = re.sub(r"microsoft|msft|fy\d+"," ",question,flags=re.I)
    for term,english in TERMS.items():
        q = q.replace(term," "+english+" ")
    q = re.sub(r"[^a-zA-Z0-9 ]"," ",q).strip()
    return rank_docs(q,mode,index(),vectors)


def rank_docs(q,mode,corpus,embed,semantic_floor=None):
    docs,vec,_,_,bm = corpus
    cols = vec.transform([q]).indices
    if not q or (not len(cols) and (mode=="bm25" or semantic_floor is None)):
        return []
    def top(scores):
        return np.argsort(-scores,kind="stable")[:30]
    if mode!="dense":
        lex = bm[:,cols].sum(1)
        ids = top(lex)
        ids = ids[lex[ids]>0]
    if mode!="bm25":
        scores = embed() @ predict("encoder",[q])[0]
        if not len(cols) and scores.max() < semantic_floor:
            return []
        dense = top(scores)
        if mode=="dense":
            ids = dense
        else:
            fused = np.zeros(len(docs))
            for order in (ids,dense):
                fused[order] += 1/(61+np.arange(len(order)))
            ids = top(fused)
            if mode=="rerank":
                pool = ids[:10]
                logits = predict("rerank",[(q,docs[i]["text"]) for i in pool])
                ids = pool[top(logits)]
    return [docs[i] for i in ids[:3]]
