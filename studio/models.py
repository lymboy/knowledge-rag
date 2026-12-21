from pathlib import Path
import subprocess
base=Path(__file__).resolve().parents[1]/'.agent-work'
for name,repo,sha in [('embed','bge-small-zh-v1.5','75c43b069aac4d136ba6bc1122f995fedcfd2781'),('rank','bge-reranker-base','280bcc27a84e0b898c251e06fddb25171bd9b101')]:
    folder=base/name
    folder.mkdir(exist_ok=True,parents=True)
    for relative in ['tokenizer.json','onnx/model_quantized.onnx']:
        path=folder/Path(relative).name
        if path.exists():continue
        with path.open('xb') as out:
            subprocess.run(['curl','-fsSL',f'https://huggingface.co/Xenova/{repo}/resolve/{sha}/{relative}'],stdout=out,check=True)
