from pathlib import Path

def save(folder, name, content):
    """保存文件原文，不负责更新检索索引。"""
    if not name or Path(name).name != name or name in {'.', '..'}:
        raise ValueError("非法文件名")
    with (folder / name).open('x') as stream:
        stream.write(content)

def index_file(folder, name):
    """把原文写入可搜索的索引目录。"""
    index = folder / '.index'
    index.mkdir(exist_ok=True)
    with (index / name).open('x') as stream:
        stream.write((folder / name).read_text())

def search(folder, word):
    """只搜索索引，返回包含该词的文件名。"""
    return [p.name for p in (folder / '.index').glob('*.txt')
            if word in p.read_text()]
