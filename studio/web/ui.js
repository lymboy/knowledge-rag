const $=s=>document.querySelector(s), esc=s=>String(s).replaceAll('&','&amp;').replaceAll('<','&lt;').replaceAll('>','&gt;').replaceAll('"','&quot;')
const tabs=['知识库','文本切分','检索对照','调用关系','版本差异','源文件']
let data,v='async',page=0,file='upload.py',selected=null,result=null,busy=false,format='md',runlog=''
const snap=()=>data.snaps[v], doc=id=>snap().docs[id-1], label=id=>doc(id).name.split(' / ').pop()
const ref=(i,text)=>'<button class="ref" onclick="source('+i+')">'+esc(text)+'</button>'
function source(i){if(!i){go(4);return}selected=i;file=doc(i).file;go(5)}
function cite(text,ids){return esc(text).replace(/\[(\d+)\]/g,(s,i)=>i>0&&i<=ids.length?ref(ids[i-1],s):s).replaceAll('\n','<br>')}
const row=(...items)=>'<tr>'+items.map(x=>'<td>'+x+'</td>').join('')+'</tr>'
const table=(fields,rows)=>'<table><tr>'+fields.map(x=>'<th>'+x+'</th>').join('')+'</tr>'+rows.join('')+'</table>'
const heading=(k,t)=>'<em>'+k+'</em><h1>'+t+'</h1>'
function go(n){page=n;render();window.scrollTo(0,0)}
function render(){
 const s=snap(),docs=s.docs
 $('nav').innerHTML=tabs.map((t,i)=>'<button class="'+(i===page?'active':'')+'" onclick="go('+i+')">'+t+'</button>').join('')
 $('#rev').textContent=s.rev
 let html=''
 const files=Object.keys(s.src).map(f=>'<button data-file="'+f+'" class="tab '+(file===f?'active':'')+'">'+f+'</button>').join('')
 if(page===0){
 const entry=data.pages[v][file]
 html=heading('FILE SERVICE  /  '+s.rev,'上传成功，能搜到了吗？')+'<div class="hero"><b>运行当前版本的文件服务</b><p>保存 note.txt，立刻搜一次“青柠”，再处理待办任务并复查。</p><button class="blue" id="run">▶ 运行实验</button><div id="out">'+runlog+'</div></div><div class="tabs">'+files+'</div>'
 html+=entry?'<em>'+esc(entry.model)+' · 来源 '+entry.rev+'</em><p>'+cite(entry.text,entry.ids)+'</p>':'<em>源码提取 · 尚未生成模型页</em>'
 html+=docs.filter(d=>d.file===file).map(d=>'<div class="block">'+ref(d.id,d.name)+'<p>'+esc(file.endsWith('md')?d.body:d.body.split('\n')[1].replaceAll('"',''))+'</p></div>').join('')
 }else if(page===1){
 html=heading('CHUNKING','同一份手册，怎么切？')+'<button class="choice" onclick="format=\'md\';render()">Markdown</button><button class="choice" onclick="format=\'pdf\';render()">PDF</button><a href="/guide.pdf" target="_blank">查看原 PDF ↗</a>'
 let md=format==='md',blocks=md?docs.filter(d=>d.file==='guide.md'):data.pdf.blocks
 html+='<div class="pair"><div><h2>'+(md?'标题与表格':'逐页抽取')+'</h2><pre>'+esc(md?s.src['guide.md']:data.pdf.raw.join('\n──── 分页 ────\n'))+'</pre></div><div><h2>'+blocks.length+' 个结构块</h2>'+blocks.map(d=>'<div class="block"><b>'+esc(d.name)+'</b><div class="meta">'+(md?'行 ':'页 ')+d.start+' – '+d.end+'</div><pre>'+esc(d.body)+'</pre></div>').join('')+'</div></div>'
 }else if(page===2){
 html=heading('RETRIEVAL','同一个问题，四次排序')+'<p>在右侧选择向量模型。点击分数上方的片段名可核查原文。</p>'
 for(let q of ['upload_file','文件上传后，什么时候才能搜到？','重名文件会被覆盖吗？'])html+='<button class="choice" data-q="'+q+'">'+q+'</button>'
 if(result)html+='<p class="meta">'+esc(result.q)+' · '+esc(result.m)+' · '+result.dims+' 维 · '+result.ms+' ms</p>'+table(['BM25','Embedding','RRF','BGE Rerank'],Array.from({length:5},(_,i)=>row(...result.ranks.map(r=>r[i]?ref(r[i][0],label(r[i][0]))+'<br><small>'+r[i][1]+'</small>':'—'))))+'<p>分数只在各自列内比较。RRF 按名次融合，重排只读融合后的前五条。</p>'
 }else if(page===3){
 html=heading('RELATIONS','一笔上传经过哪些函数？')+table(['主体','关系','客体','调用位置'],s.edges.map(([a,r,b,l])=>row(a,r,b,ref(docs.find(d=>d.file==='upload.py'&&d.start<=l&&l<=d.end).id,'L'+l))))+'<p>按函数名和队列读写提取。打开关系扩展，检索会沿相邻边最多再走三跳。</p>'
 }else if(page===4){
 html=heading('GIT DIFF','这次提交要重建哪些页？')+table(['页面','依赖指纹','处理计划'],Object.entries(data.changed).map(([k,c])=>row(k,c?'变化':'相同',c?'重新生成':'可复用')))+'<pre>'+esc(data.diff)+'</pre><button class="blue" id="diff">MiMo 解读变更</button>'
 }else{
 const d=selected?doc(selected):null
 html=heading('SOURCE  /  '+s.rev,file)+'<div class="tabs">'+files+'</div><pre class="code">'+s.src[file].split('\n').map((l,i)=>'<span class="'+(d&&d.start<=i+1&&d.end>=i+1?'hi':'')+'">'+String(i+1).padStart(2)+'  '+esc(l)+'</span>').join('')+'</pre>'
 }
 $('article').innerHTML=html
 document.querySelectorAll('[data-file]').forEach(b=>b.onclick=()=>{file=b.dataset.file;selected=null;render()})
 document.querySelectorAll('[data-q]').forEach(b=>b.onclick=()=>{$('#query').value=b.dataset.q;action('find')})
 if($('#run'))$('#run').onclick=()=>action('run')
 if($('#diff'))$('#diff').onclick=()=>action('diff')
}
async function load(){data=await (await fetch('/api/data')).json();render()}
function clearPanel(){for(let k of ['answer','metrics','proof','status','trace'])$('#'+k).textContent=''}
function show(r,body){
 result={...r,...body}
 $('#proof').innerHTML='<h2>证据 · '+r.dims+' 维 / '+r.ms+' ms</h2>'+r.ids.map((id,i)=>ref(id,(i<3?'['+(i+1)+'] ':'扩展 · ')+label(id)+'  L'+doc(id).start)).join('')
}
async function action(mode){
 if(busy)return
 const body={v,m:$('#model').value,q:$('#query').value.trim()||'上传',expand:$('#expand').checked}
 if(!['run','find'].includes(mode))body.mode=mode
 busy=true;clearPanel()
 for(let el of document.querySelectorAll('select,#find,#ask,#build,#query,#expand'))el.disabled=true
 $('#status').textContent='正在处理…'
 try{
 const res=await fetch('/api/'+(mode==='find'?'search':mode==='run'?'run':'generate'),{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(body)})
 if(!res.ok)throw Error('请求失败 '+res.status+'，请检查服务和模型配置')
 $('#status').textContent=''
 if(mode==='run'){
 let [msg,word,a,b]=await res.json()
 runlog=table(['回执','落盘原文','立即搜索','处理后'],[row(msg,word,a.join()||'无结果',b.join()||'无结果')]);render();return
 }
 if(mode==='find'){show(await res.json(),body);go(2);return}
 let buf='',txt='',ids=[],trace=[]
 const reader=res.body.pipeThrough(new TextDecoderStream()).getReader()
 while(true){
 const chunk=await reader.read();if(chunk.done)break
 buf+=chunk.value;let lines=buf.split('\n');buf=lines.pop()
 for(let l of lines){
 const ev=JSON.parse(l)
 if(ev.error)throw Error(ev.error)
 if(ev.stage)$('#status').textContent+=ev.stage+'\n'
 if(ev.result)show(ev.result,body)
 if(ev.request){ids=ev.ids;txt='';trace.push(ev.request);$('#trace').textContent=JSON.stringify(trace,null,2)}
 if(ev.text){txt+=ev.text;$('#answer').innerHTML=cite(txt,ids)}
 if(ev.usage)$('#metrics').textContent=(ev.usage.total_tokens||0)+' tokens'
 if(ev.elapsed!=null){trace.push({response:txt});$('#trace').textContent=JSON.stringify(trace,null,2);$('#metrics').textContent+=' · '+ev.elapsed+' s · '+(ev.valid?'引用编号有效':'未验证引用')}
 }}
 if(mode==='build'){$('#status').textContent+='构建完成';page=0}
 }catch(e){$('#status').textContent=e.message}
 finally{busy=false;for(let el of document.querySelectorAll('select,#find,#ask,#build,#query,#expand'))el.disabled=false;if(mode==='build')await load()}
}
$('#version').onchange=e=>{v=e.target.value;result=selected=null;runlog='';clearPanel();render()}
for(let id of ['build','ask','find'])$('#'+id).onclick=()=>action(id)
load()
const wanted=tabs.indexOf(new URLSearchParams(location.search).get('tab'))
if(wanted>=0)page=wanted

// 独立的源码索引页只保存可回查的符号与行号，不生成自然语言。
const localBuild=document.createElement('button')
localBuild.className='choice'
localBuild.textContent='编译源码页'
$('#build').textContent='MiMo 写 Wiki'
$('#build').before(localBuild)
let localLog=''
const renderBase=render
const localKey=(version,f)=>'folio:v1:'+JSON.stringify([data.snaps[version].src[f],f==='upload.py'?data.snaps[version].src['storage.py']:''])
function compileLocal(){
 if(!data||busy)return
 const s=snap()
 const events=[]
 for(const f of ['storage.py','guide.md','upload.py']){
 const k=localKey(v,f)
 if(localStorage.getItem(k)){events.push('复用 '+f);continue}
 const sections=s.docs.filter(d=>d.file===f).map(d=>({
 name:d.name,from:d.start,to:d.end,body:f==='guide.md'?d.body:d.body.split('\n')[1].replaceAll('"','').trim(),
 edges:f==='upload.py'?s.edges.filter(e=>e[3]>=d.start&&e[3]<=d.end):[]
 }))
 localStorage.setItem(k,JSON.stringify({sections,from:s.rev}))
 events.push('新建 '+f)
 }
 localLog=events.join('　·　');go(0)
}
localBuild.onclick=compileLocal
$('#version').addEventListener('change',()=>{localLog='';render()})
render=function(){
 renderBase()
 if(page!==0)return
 const a=$('article'),s=snap()
 if(localLog)$('.tabs').insertAdjacentHTML('beforebegin','<p class="n">'+esc(localLog)+'</p>')
 if(data.pages[v][file])return
 const item=JSON.parse(localStorage.getItem(localKey(v,file))||'null')
 if(!item)return
 while(a.lastElementChild!==$('.tabs'))a.lastElementChild.remove()
 const lookup=n=>s.docs.find(d=>d.name===n)
 const link=n=>lookup(n)?ref(lookup(n).id,n):esc(n)
 a.insertAdjacentHTML('beforeend','<em>源码页 · 编译自 '+esc(item.from)+' · 无模型调用</em>'+item.sections.map(d=>'<div class="block">'+link(d.name)+'　<small>L'+d.from+'–'+d.to+'</small><p>'+esc(d.body)+'</p>'+d.edges.map(([a,r,b,l])=>'<p>'+link(a)+' '+r+' '+link(b)+'　<small>L'+l+'</small></p>').join('')+'</div>').join(''))
 if(file==='storage.py')a.insertAdjacentHTML('beforeend','<h2>引用此模块</h2>'+s.edges.filter(e=>e[1]==='调用'&&lookup(e[2])?.file===file).map(e=>'<p>'+link(e[0])+' 调用 '+link(e[2])+'</p>').join(''))
}
