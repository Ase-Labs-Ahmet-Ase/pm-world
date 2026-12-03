"""Run boundary/replay/reach tests from an isolated public fixture copy."""
import hashlib
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import zipfile

DATA = Path(__file__).resolve().parents[1]
ARCHIVE = DATA.parent / "kern/PM_World_1-9-7_reproduzierbar.zip"
EXPECTED = "92c20fd3e69e1718474276ada60eec72eb5f848f6baf92e71acf8f0e69557657"
MEMBER = "PM_World_1-9-7/Rechnung/Kern_1-9-6_2026-11-24/kern/Modell/modell.py"
if hashlib.sha256(ARCHIVE.read_bytes()).hexdigest() != EXPECTED:
    raise ValueError("Kernel archive differs")
with tempfile.TemporaryDirectory(prefix="pm-s08-tests-") as temporary:
    root = Path(temporary).resolve()
    package = root / "PM_World_1-9-7"
    target = root / MEMBER
    if not target.resolve().is_relative_to(root):
        raise ValueError("Unsafe fixture target")
    target.parent.mkdir(parents=True)
    with zipfile.ZipFile(ARCHIVE) as archive:
        target.write_bytes(archive.read(MEMBER))
    scripts = root / "tests"
    shutil.copytree(DATA / "proben/s08", scripts)
    result = subprocess.run([sys.executable, "-B", "-O", str(scripts / "test_variants.py"),
        "--instrument", str(DATA / "instrument"), "--paket", str(package)], check=False)
    raise SystemExit(result.returncode)
