import os,re,json,httpx
from pathlib import Path
def credential():
    k=os.getenv('MIMO_API_KEY')
    if k:return k
    raise RuntimeError('未配置 MIMO_API_KEY')
def embed(model,items):
    r=httpx.post('https://api.openai.com/v1/embeddings',headers={'Authorization':'Bearer '+os.environ['OPENAI_API_KEY']},json={'model':model,'input':items},timeout=45)
    r.raise_for_status()
    return [x['embedding'] for x in sorted(r.json()['data'],key=lambda x:x['index'])]
def payload(prompt):
    return dict(model='mimo-v2.5-pro',messages=[{'role':'user','content':prompt}],stream=True,thinking={'type':'disabled'},max_completion_tokens=850,stream_options={'include_usage':True})
def stream(body):
    with httpx.stream('POST','https://token-plan-cn.xiaomimimo.com/v1/chat/completions',json=body,headers={'Authorization':'Bearer '+credential()},timeout=75) as r:
        r.raise_for_status()
        for line in r.iter_lines():
            if not line.startswith('data:'):continue
            data=line[5:].strip()
            if data=='[DONE]':return
            obj=json.loads(data)
            if obj.get('usage'):yield {'usage':obj['usage']}
            for choice in obj.get('choices',[]):
                if choice.get('finish_reason')=='length':raise RuntimeError('输出超长')
                if t:=choice.get('delta',{}).get('content'):yield {'text':t}
    raise RuntimeError('流式连接提前结束')
