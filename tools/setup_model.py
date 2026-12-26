"""Gets everything that Bahi needs to read bills by itself: Patram 1.5, the official llama.cpp build, and Patram's smaller copy.

python tools/setup_model.py --home models        needs about 40 GB of free disk while it works, 6 GB afterwards with --tidy
Patram 1.5 asks for a Hugging Face sign-in: accept its terms on huggingface.co/bharatgenai/Patram1.5-7B, then run  hf auth login.
Then set BAHI_HOME to that folder. Every step is skipped when its result is there already.
"""
import argparse
import hashlib
import os
import pathlib
import platform
import shutil
import subprocess
import sys
import tarfile
import urllib.request
import zipfile

REPO, REVISION = "bharatgenai/Patram1.5-7B", None  # None: the published version
BUILD = "b13718"
SITE = f"https://github.com/ggml-org/llama.cpp/releases/download/{BUILD}/"
FILES = {  # system: archives with the start of their SHA-256, as GitHub shows them
    "Windows": {f"llama-{BUILD}-bin-win-cuda-12.4-x64.zip": "bef620e2868cc", "cudart-llama-bin-win-cuda-12.4-x64.zip": "8c79a9b226de4"},
    "Linux": {f"llama-{BUILD}-bin-ubuntu-cuda-12.8-x64.tar.gz": "6b957dfd60403", f"cudart-llama-{BUILD}-bin-ubuntu-cuda-12.8-x64.tar.gz": "b6ed884abfb3e"},
}
HERE = pathlib.Path(__file__).parent
QUANTIZE = "llama-quantize.exe" if platform.system() == "Windows" else "llama-quantize"


def fetch_llama(folder):
    if (folder / QUANTIZE).exists():
        return
    folder.mkdir(parents=True, exist_ok=True)
    for name, begin in FILES[platform.system()].items():
        path = folder / name
        print("fetching", name, flush=True)
        urllib.request.urlretrieve(SITE + name, path)
        with open(path, "rb") as f:
            got = hashlib.file_digest(f, "sha256").hexdigest()
        if not got.startswith(begin):
            path.unlink()
            sys.exit(f"{name} is not the file that was expected ({got[:13]})")
        if name.endswith(".zip"):
            zipfile.ZipFile(path).extractall(folder)
        else:
            tarfile.open(path).extractall(folder, filter="data")
        path.unlink()
    for f in [f for f in folder.rglob("*") if f.is_file() and f.parent != folder]:  # all libraries side by side
        shutil.move(str(f), folder / f.name)


def main():
    a = argparse.ArgumentParser()
    a.add_argument("--home", default=os.environ.get("BAHI_HOME", "models"))
    a.add_argument("--size", default="Q4_K_M", help="how much the language part is compressed")
    a.add_argument("--tidy", action="store_true", help="delete the big files that are only needed in between")
    a = a.parse_args()
    home = pathlib.Path(a.home).absolute()
    model, gguf, llama = home / "model", home / "gguf", home / "llama" / "cuda"
    gguf.mkdir(parents=True, exist_ok=True)
    fetch_llama(llama)
    small, big = gguf / f"patram-{a.size}.gguf", gguf / "patram-bf16.gguf"
    if not (model / "config.json").exists():
        from huggingface_hub import snapshot_download
        print("fetching Patram 1.5 (15 GB)", flush=True)
        snapshot_download(REPO, revision=REVISION, local_dir=model)
    if not small.exists():
        if not big.exists():
            subprocess.run([sys.executable, str(HERE / "convert.py"), str(model), str(gguf)], check=True)
        tool = llama / QUANTIZE
        tool.chmod(0o755)
        subprocess.run([str(tool), str(big), str(small), a.size], check=True, env={**os.environ, "LD_LIBRARY_PATH": str(llama)})
    if a.tidy:
        big.unlink(missing_ok=True)
        for f in model.glob("*.safetensors"):
            f.unlink()
    print(f"\nReady. Now:  set BAHI_HOME={home}  (Linux: export BAHI_HOME={home})  and  python -m bahi.server")


if __name__ == "__main__":
    main()
