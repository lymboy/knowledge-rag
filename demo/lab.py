from pathlib import Path
import re
import numpy as np
import onnxruntime as ort
from tokenizers import Tokenizer
from rank_bm25 import BM25Okapi
MODELS=Path(__file__).resolve().parents[1]/'.agent-work'
class Model:
    def __init__(self,name):
        folder=MODELS/name
        self.tok=Tokenizer.from_file(str(folder/'tokenizer.json'))
        self.tok.enable_padding(pad_id=self.tok.token_to_id('<pad>') or 0)
        self.tok.enable_truncation(max_length=512)
        self.net=ort.InferenceSession(str(folder/'model_quantized.onnx'),providers=['CPUExecutionProvider'])
    def __call__(self,data):
        batch=self.tok.encode_batch(data)
        fields={'input_ids':'ids','attention_mask':'attention_mask','token_type_ids':'type_ids'}
        inputs={x.name:np.array([getattr(t,fields[x.name]) for t in batch],dtype=np.int64)
                for x in self.net.get_inputs()}
        y=self.net.run(None,inputs)[0]
        if y.ndim==2: return y.ravel()
        v=y[:,0,:]
        return v/np.linalg.norm(v,axis=1,keepdims=True)

def terms(s):
    return re.findall(r'[a-z0-9_]+|[一-鿿]',s.lower())

