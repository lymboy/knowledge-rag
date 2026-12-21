from prepare import S,DATA,git,prepare
from inference import embed
import sys,ast,hashlib,time,re,pymupdf,functools
from collections import defaultdict
from markdown_it import MarkdownIt
sys.path.insert(0,str(S.parents[1]/'demo'))
from lab import Model,terms,np,BM25Okapi

def chunks(md):
    tokens=MarkdownIt('commonmark').enable('table').parse(md)
    lines=md.splitlines()
    path=[]
    for i,t in enumerate(tokens):
        if t.type=='heading_open':
            path=path[:int(t.tag[1])-1]+[tokens[i+1].content]
        elif t.type in ('paragraph_open','table_open','fence'):
            a,b=t.map
            yield {'name':' / '.join(path),'start':a+1,'end':b,'body':'\n'.join(lines[a:b])}

def pdf_chunks():
    rows=[]; seen=set(); out=[]; raw=[]
    with pymupdf.open(S/'guide.pdf') as doc:
        for page in doc:
            raw.append(page.get_text())
            by_y=defaultdict(list)
            for b in page.get_text('dict')['blocks']:
                for line in b.get('lines',[]):
                    for span in line['spans']:
                        x,y=span['origin']
                        if y>48:by_y[round(y)].append((x,span['size'],span['text']))
            for y,cells in sorted(by_y.items()):
                text=' | '.join(c[2] for c in sorted(cells))
                if cells[0][1]>16:
                    out.append(dict(name=text,start=page.number+1,end=page.number+1,body=''))
                else:
                    if len(cells)>1 and text in seen:continue
                    if len(cells)>1:seen.add(text)
                    out[-1]['body']+=text+'\n'
                    out[-1]['end']=page.number+1
    return dict(raw=raw,blocks=[x for x in out if x['body']])

def snapshot(version):
    src={name:git('show',version+':'+name) for name in ['upload.py','storage.py','guide.md']}
    docs=[]; funcs={}; edges=[]
    for file,body in src.items():
        if file.endswith('.md'):
            docs.extend(dict(x,file=file) for x in chunks(body))
        else:
            for n in ast.parse(body).body:
                if isinstance(n,ast.FunctionDef):
                    funcs[n.name]=n
                    docs.append(dict(file=file,name=n.name,start=n.lineno,end=n.end_lineno,body=ast.get_source_segment(body,n)))
    for name,n in funcs.items():
        for call in ast.walk(n):
            if not isinstance(call,ast.Call):continue
            fn=ast.unparse(call.func)
            if fn in funcs:edges.append([name,'调用',fn,call.lineno])
            if fn=='pending.put':edges.append([name,'写入','pending',call.lineno])
            if fn=='pending.get_nowait':edges.append(['pending','被读取',name,call.lineno])
    for i,d in enumerate(docs):d['id']=i+1
    return dict(rev=git('rev-parse','--short',version),src=src,docs=docs,edges=edges)

prepare()
snaps={v:snapshot(v) for v in ['sync','async']}
def content(d):return d['name']+'\n'+d['body']
@functools.lru_cache(2)
def model(name):return Model(name)
def encode(name,texts,query=False):
    if name=='BGE':
        if query:texts=['为这个句子生成表示以用于检索相关文章：'+x for x in texts]
        return model('embed')(texts)
    return np.asarray(embed(name,texts))
@functools.lru_cache(8)
def indexed(v,m):
    texts=list(map(content,snaps[v]['docs']))
    return encode(m,texts),BM25Okapi(list(map(terms,texts)))
def retrieve(v,m,q,expand):
    start=time.monotonic()
    snap=snaps[v]; docs=snap['docs']
    vectors,bm=indexed(v,m)
    scores=vectors@encode(m,[q],True)[0]
    words=bm.get_scores(terms(q))
    def top(values,nonzero=False):
        return [int(i) for i in np.argsort(-values)[:5] if not nonzero or values[i]>0]
    dense,lex=top(scores),top(words,True)
    rrf=defaultdict(float)
    for group in (dense,lex):
        for pos,i in enumerate(group,1):rrf[i]+=1/(60+pos)
    fused=sorted(rrf,key=rrf.get,reverse=True)[:5]
    logits=model('rank')([(q,content(docs[i])) for i in fused])
    rank={i:float(x) for i,x in zip(fused,logits)}
    final=sorted(rank,key=rank.get,reverse=True)[:3]
    def report(ids,values):return [[i+1,round(float(values[i]),5)] for i in ids]
    used=list(final)
    if expand:
        names={docs[i]['name'] for i in used}
        for _ in range(3):
            names.update({n for a,r,b,l in snap['edges'] if a in names or b in names for n in (a,b)})
        used.extend(i for i,d in enumerate(docs) if d['name'] in names and i not in used)
    return dict(ranks=[report(lex,words),report(dense,scores),report(fused,rrf),report(final,rank)],ids=[i+1 for i in used],dims=vectors.shape[1],ms=round((time.monotonic()-start)*1000))

def key(v,file):
    s=snaps[v]
    deps=[file]+(['storage.py'] if file=='upload.py' else [])
    return hashlib.sha256(('folio3'+''.join(s['src'][f] for f in deps)).encode()).hexdigest()[:20]
def pagepath(v,file):return DATA/('wiki-'+key(v,file)+'.json')
