# 知识库的理论与实践

**从全文检索到搭建 Code Wiki**。用一个文件服务的同步与异步版本，解释同样的上传回执为什么对应两种不同的检索结果。

## 下载与播放

- [Word 完整讲义](知识库的理论与实践.docx)　打开后点击 Download raw file 下载。
- [下载整个项目 ZIP](https://github.com/lymboy/knowledge-rag/archive/refs/heads/main.zip)　解压后用浏览器打开 `ppt/index.html`，不要只下载 HTML。左右键切换，N 显示讲者备注，空格播放或暂停。课件无需联网。
- [视频、字幕和配套文件](https://github.com/lymboy/knowledge-rag/releases/latest)　在 Release 的 Assets 下载视频和同名 SRT，放在同一目录播放。单独下载 PPT 压缩包也可以离线放映。
- [视频讲稿](视频讲稿.md)　现场可按听众反馈自行调整。整场按 42 分钟讲解、实验和 3 分钟讨论安排，视频按实际旁白时长播放。

## 在本机运行 Folio

需要 Python 3.12、uv、Git、curl 及现代浏览器。以下为 macOS 或 Linux 命令。首次联网准备模型后，可离线浏览、编译源码页、对照检索和运行文件实验。

```sh
uv venv --python 3.12 .agent-work/env
uv pip install --python .agent-work/env/bin/python -r studio/requirements.txt
.agent-work/env/bin/python studio/models.py
.agent-work/env/bin/python -m uvicorn app:api --app-dir studio --host 127.0.0.1 --port 8767
```

打开 [工作台](http://127.0.0.1:8767/) 或 [演示稿](http://127.0.0.1:8767/ppt/)。有实验按钮的页可按 D。首次启动会在本机隐藏工作目录构造两次独立 Git 提交，不向外推送。版本哈希随创建时间变化。

1. 在同一个窗口先选同步版，运行实验，再编译源码页。切换异步版，重复操作，观察初次搜索是否命中，以及哪两页被复用。
2. 在文本切分页比较原 Markdown 与两页 PDF，检查跨页状态表。演示解析器针对给定版式。
3. 选择异步版，保持问句“文件上传后，什么时候才能搜到？”，比较 BM25、向量、RRF 和 BGE 重排。试着关闭和打开关系扩展。
4. 在调用关系和版本差异页查找生产者、消费者、索引写入点。静态关系仅覆盖自带示例的直接调用及指定队列。

## 在线接口和验证边界

本地 BGE 和源码编译无需密钥。可选在线服务通过启动进程的环境变量配置，凭据只留在本机。选择 OpenAI 向量模型会发送演示材料和问题。MiMo 按需发送对应证据包，勿输入真实内部资料。

- `OPENAI_API_KEY` 用于 text-embedding-3-small 和 text-embedding-3-large。两款模型已在示例中实际检索。
- `MIMO_API_KEY` 用于 Token Plan 中国区的文本模型。此次文字模型接口返回 401，未验收在线生成效果。源码编译与模型写作是独立操作。若出现授权错误，先检查账户、端点和对应密钥。视频配音使用独立语音服务。

```sh
.agent-work/env/bin/python studio/example.py search
.agent-work/env/bin/python studio/example.py ask --version async
.agent-work/env/bin/python studio/example.py build --version sync
.agent-work/env/bin/python studio/example.py diff
```

第一条仅检索，其余需要 MiMo 文字模型权限。详细调用见 [模型封装](studio/inference.py)、[索引与切分](studio/engine.py) 和 [服务入口](studio/app.py)。本仓库仅供在受信任的本机环境演示，不对公网开放执行接口。
