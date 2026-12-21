from pathlib import Path
import subprocess as sp
from reportlab.pdfgen.canvas import Canvas
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.cidfonts import UnicodeCIDFont
from io import BytesIO
ROOT=Path(__file__).resolve().parent
S=ROOT/'sample'
DATA=ROOT.parent/'.agent-work'
REPO=DATA/'folio.git'
def git(*args,data=None):
    return sp.check_output(['git','--git-dir',str(REPO),*args],input=data).decode().strip()
def prepare():
    DATA.mkdir(exist_ok=True)
    if not REPO.exists():
        sp.check_call(['git','init','--bare','--quiet',str(REPO)])
    for version,filename in [('sync','sync.py'),('async','async_upload.py')]:
        if (REPO/'refs/heads'/version).exists(): continue
        rows=[]
        for name,path in [('guide.md','guide.md'),('storage.py','storage.py'),('upload.py',filename)]:
            h=git('hash-object','-w','--stdin',data=(S/path).read_bytes())
            rows.append(f'100644 blob {h}\t{name}\n')
        tree=git('mktree',data=''.join(rows).encode())
        parent=[] if version=='sync' else ['-p','sync']
        rev=git('-c','user.name=Folio','-c','user.email=demo@localhost','commit-tree',tree,*parent,'-m',version)
        git('update-ref','refs/heads/'+version,rev,'0'*40)
    pdf=S/'guide.pdf'
    if pdf.exists(): return
    pdfmetrics.registerFont(UnicodeCIDFont('STSong-Light'))
    buf=BytesIO()
    c=Canvas(buf,pagesize=(530,480))
    lines=(S/'guide.md').read_text().splitlines()
    for i,part in enumerate([lines[2:12],['| 状态 | 含义 |']+lines[12:]],1):
        c.setFillColorRGB(.15,.29,.78)
        c.setFont('STSong-Light',14)
        c.drawString(30,450,'文件服务手册')
        c.drawRightString(500,450,str(i))
        y=395
        for line in part:
            if not line or '---' in line: continue
            ishead=line.startswith('#')
            c.setFillColorRGB(*((.12,.24,.67) if ishead else (.09,.1,.16)))
            c.setFont('STSong-Light',19 if ishead else 13)
            if line.startswith('|'):
                for x,t in zip((35,185),line.strip('|').split('|')): c.drawString(x,y,t.strip())
            else:c.drawString(30,y,line.strip('# '))
            y-=42
        c.showPage()
    c.save()
    with pdf.open('xb') as out: out.write(buf.getvalue())
if __name__=='__main__': prepare()
