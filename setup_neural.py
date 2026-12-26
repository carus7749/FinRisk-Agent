"""Download the benchmark models. Verify bytes before using local inference."""
from hashlib import sha256
from pathlib import Path
import subprocess

for line in Path("neural.sha256").read_text().splitlines():
    expected,filename=line.split()
    path=Path(filename)
    path.parent.mkdir(parents=True,exist_ok=True)
    name="all-MiniLM-L6-v2" if path.name.startswith("encoder") else "ms-marco-MiniLM-L-6-v2"
    suffix="tokenizer.json" if path.suffix==".json" else "onnx/model_quantized.onnx"
    if not path.exists():
        tmp=path.with_suffix(".part")
        subprocess.run(["curl","-fsSL","--max-time","180",f"https://huggingface.co/Xenova/{name}/resolve/main/{suffix}","-o",str(tmp)],check=True)
        if sha256(tmp.read_bytes()).hexdigest()!=expected:
            raise ValueError(filename)
        tmp.replace(path)
    if sha256(path.read_bytes()).hexdigest()!=expected:
        raise ValueError(filename)
