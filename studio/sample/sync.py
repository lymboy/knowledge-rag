from storage import save, index_file

def upload_file(folder, name, content):
    """上传文件，同步建好索引才返回成功。"""
    save(folder, name, content)
    index_file(folder, name)
    return '上传成功'
