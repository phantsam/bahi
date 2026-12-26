"""The online demo is a package of the same program: it must load on its own, without the rest of the repository."""
import pathlib
import subprocess
import sys
import zipfile

ROOT = pathlib.Path(__file__).parents[1]


def test_online_package_loads_alone(tmp_path):
    zipfile.ZipFile(ROOT / "docs/bahi.zip").extractall(tmp_path)
    code = "import bahi.shop, bahi.live, json; s = bahi.shop.Shop('demo/shop', None, True); print(bahi.shop.__file__, len(json.dumps(s.register.bills if hasattr(s.register, 'bills') else 1)))"
    got = subprocess.run([sys.executable, "-c", code], cwd=tmp_path, capture_output=True, text=True, timeout=60)
    assert got.returncode == 0, got.stderr
    assert str(tmp_path).lower() in got.stdout.lower()


def test_online_package_is_the_current_program():
    with zipfile.ZipFile(ROOT / "docs/bahi.zip") as z:
        for name in z.namelist():
            if name.endswith(".py"):
                assert z.read(name) == (ROOT / name).read_bytes(), f"{name} is old: run python tools/make_docs.py"
