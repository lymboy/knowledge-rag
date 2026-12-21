from storage import save, index_file
from queue import Queue

pending = Queue()

def upload_file(folder, name, content):
    """上传文件，保存后放入任务队列，随即返回成功。"""
    save(folder, name, content)
    pending.put((folder, name))
    return '上传成功'

def run_worker():
    """后台任务取出一个待处理文件，更新索引后才能搜到。"""
    folder, name = pending.get_nowait()
    index_file(folder, name)
    pending.task_done()
