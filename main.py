"""Entry point for make.fun news-image-20261205.

Copies the pre-rendered deterministic entry.png to MAKEFUN_OUTPUT_DIR/entry.png
(or /output/entry.png by default) using only the Python standard library.
"""

import os
from pathlib import Path
import shutil


def main() -> None:
    out_dir = Path(os.environ.get("MAKEFUN_OUTPUT_DIR", "/output"))
    out_dir.mkdir(parents=True, exist_ok=True)
    src = Path(__file__).resolve().parent / "entry.png"
    dst = out_dir / "entry.png"
    shutil.copyfile(src, dst)


if __name__ == "__main__":
    main()
