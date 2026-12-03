"""预下载 embedding / rerank 模型到本地 models/ 目录（跳过 .DS_Store 等垃圾文件）。

用法：HF_ENDPOINT=https://hf-mirror.com python download_models.py
"""
from __future__ import annotations

import os
from pathlib import Path

os.environ.setdefault("HF_ENDPOINT", "https://hf-mirror.com")

from huggingface_hub import snapshot_download  # noqa: E402

BASE = Path(__file__).resolve().parent / "models"

IGNORE = ["*.DS_Store", "*.png", "*.jpg", "*.jpeg", "imgs/*", ".git*", "onnx/*"]

MODELS = {
    "bge-m3": ("BAAI/bge-m3", BASE / "bge-m3"),
    "bge-reranker-base": ("BAAI/bge-reranker-base", BASE / "bge-reranker-base"),
}


def main() -> None:
    for name, (repo, local_dir) in MODELS.items():
        print(f"[{name}] 下载 {repo} -> {local_dir} ...", flush=True)
        snapshot_download(repo_id=repo, local_dir=str(local_dir), ignore_patterns=IGNORE)
        print(f"[{name}] 完成", flush=True)


if __name__ == "__main__":
    main()
