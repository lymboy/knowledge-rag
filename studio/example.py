"""在线示例。启动 Folio 后执行 python studio/example.py ask / build / diff。"""
import argparse,json,httpx
p=argparse.ArgumentParser()
p.add_argument('mode',choices=['ask','build','diff','search'])
p.add_argument('--version',choices=['sync','async'],default='async')
p.add_argument('--model',choices=['BGE','text-embedding-3-small','text-embedding-3-large'],default='BGE')
p.add_argument('--question',default='文件上传后，什么时候才能搜到？')
args=p.parse_args()
body=dict(v=args.version,m=args.model,q=args.question,expand=True)
base='http://127.0.0.1:8767/api/'
if args.mode=='search':
    r=httpx.post(base+'search',json=body,timeout=90)
    r.raise_for_status()
    print(json.dumps(r.json(),ensure_ascii=False,indent=2))
else:
    with httpx.stream('POST',base+'generate',json=dict(body,mode=args.mode),timeout=100) as r:
        r.raise_for_status()
        for line in r.iter_lines():
            event=json.loads(line)
            if 'error' in event:raise SystemExit(event['error'])
            if 'text' in event:print(event['text'],end='',flush=True)
            else:print('\n',json.dumps(event,ensure_ascii=False))
