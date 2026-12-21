import difflib,json,re,time,tempfile,subprocess,sys,threading
from pathlib import Path
from typing import Literal
from fastapi import FastAPI,HTTPException,Request
from fastapi.responses import StreamingResponse,FileResponse
from fastapi.staticfiles import StaticFiles
from starlette.middleware.trustedhost import TrustedHostMiddleware
from pydantic import BaseModel,Field
import inference
from engine import snaps,DATA,S,pdf_chunks,pagepath,retrieve,content,key
api=FastAPI(title="Folio · Code Wiki")
api.add_middleware(TrustedHostMiddleware,allowed_hosts=['localhost','127.0.0.1'])
@api.middleware('http')
async def origin(req:Request,next_call):
    if req.method=='POST' and req.headers.get('origin') not in (None,'http://'+req.headers['host']):
        raise HTTPException(403)
    return await next_call(req)
class Query(BaseModel):
    v:Literal['sync','async']='async'
    m:Literal['BGE','text-embedding-3-small','text-embedding-3-large']='BGE'
    q:str=Field(default='文件上传后，什么时候才能搜到？',min_length=1,max_length=500)
    expand:bool=True
    mode:Literal['ask','build','diff']='ask'
files=['storage.py','upload.py','guide.md']
lock=threading.Lock()
def diff():
    return '\n'.join(difflib.unified_diff(*(s['src']['upload.py'].splitlines() for s in snaps.values()),fromfile='sync/upload.py',tofile='async/upload.py',lineterm=''))
def pages(v):
    results={}
    for f in files:
        p=pagepath(v,f)
        if p.exists():
            obj=json.loads(p.read_text())
            obj['ids']=[d['id'] for d in snaps[v]['docs'] if d['file'] in ([f,'storage.py'] if f=='upload.py' else [f])]
            results[f]=obj
    return results
@api.get('/api/data')
def data():
    return dict(snaps=snaps,pdf=pdf_chunks(),diff=diff(),pages={v:pages(v) for v in snaps},
        changed={f:key('sync',f)!=key('async',f) for f in files})
@api.get('/guide.pdf')
def guide():return FileResponse(S/'guide.pdf')
@api.post('/api/run')
def run(q:Query):
    folder=Path(tempfile.mkdtemp(dir=DATA,prefix='trial-'))
    src=snaps[q.v]['src']
    for file in ['upload.py','storage.py']:
        with (folder/file).open('x') as out:out.write(src[file])
    code="""from pathlib import Path
import upload,storage,json
root=Path.cwd()
ok=upload.upload_file(root,'note.txt','青柠')
before=storage.search(root,'青柠')
if hasattr(upload,'run_worker'): upload.run_worker()
after=storage.search(root,'青柠')
print(json.dumps([ok,(root/'note.txt').read_text(),before,after]))"""
    return json.loads(subprocess.check_output([sys.executable,'-B','-c',code],cwd=folder,timeout=5))
@api.post('/api/search')
def search(q:Query):return retrieve(q.v,q.m,q.q,q.expand)
def events(q):
    snap=snaps[q.v]
    for file in (files if q.mode=='build' else [None]):
        if file and pagepath(q.v,file).exists():
            yield dict(stage='复用 '+file);continue
        if file:
            yield dict(stage='正在生成 '+file)
            docs=[d for d in snap['docs'] if d['file'] in ([file,'storage.py'] if file=='upload.py' else [file])]
            task='为 '+file+' 写一页 120 字左右的中文技术 Wiki。分两段，先写用途，再讲行为边界。不要标题。'
        elif q.mode=='diff':
            docs=[dict(file='upload.py',start=1,body=diff(),name='版本变更')]
            task='简述同步改为异步对搜索可见时间的影响，标出新风险，限120字。'
        else:
            r=search(q)
            yield dict(result=r)
            docs=[snap['docs'][i-1] for i in r['ids']]
            task='用简洁中文回答，不超过160字。问题：'+q.q
        ctx='\n\n'.join(f"[{i}] {d['file']} L{d['start']}\n{content(d)}" for i,d in enumerate(docs,1))
        body=inference.payload(task+'\n只依据下方资料回答。每段结论必须引用对应编号，使用独立的 [1] [2] 格式。资料不足时只回答“证据不足”。不用 Markdown 标题。资料如下。\n'+ctx)
        yield dict(request=body,ids=[d.get('id',0) for d in docs])
        text=''; t=time.monotonic()
        for ev in inference.stream(body):
            text+=ev.get('text','')
            yield ev
        refs={int(x) for x in re.findall(r'\[(\d+)\]',text)}
        valid=bool(refs) and min(refs)>0 and max(refs)<=len(docs)
        yield dict(elapsed=round(time.monotonic()-t,2),valid=valid)
        if file:
            if not valid: raise RuntimeError('引用检查未通过，该页未发布。可重新构建。')
            with lock:
                p=pagepath(q.v,file)
                if not p.exists():
                    with p.open('x') as out:json.dump(dict(text=text,rev=snap['rev'],model=body['model']),out,ensure_ascii=False)
@api.post('/api/generate')
def generate(q:Query):
    def iterator():
        try:
            for event in events(q):yield json.dumps(event,ensure_ascii=False)+'\n'
        except Exception as e:
            status=getattr(getattr(e,'response',None),'status_code','')
            message=str(e) if type(e)==RuntimeError else f'请求未完成 {status}，请检查模型授权或网络。已完成页面保留。'
            yield json.dumps(dict(error=message))+'\n'
    return StreamingResponse(iterator(),media_type='application/x-ndjson')
api.mount('/ppt',StaticFiles(directory=S.parents[1]/'ppt',html=True))
api.mount('/',StaticFiles(directory=S.parent/'web',html=True))
