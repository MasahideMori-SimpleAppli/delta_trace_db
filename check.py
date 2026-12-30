# coding: utf-8
"""
Runs the tests of both packages, and compares their results. It works on Windows, macOS and Linux.

    python check.py [python] [dart] [cross]

Without arguments, it runs everything. The dependencies of the Python package and pytest must be installed,
and the dart command must be on PATH.
"""
import os
import shutil
import subprocess
import sys
import tempfile
import time

ROOT = os.path.dirname(os.path.abspath(__file__))
PYTHON, DART, CROSS = (os.path.join(ROOT, x) for x in ("python", "dart", "cross"))
PY = [sys.executable, "-X", "utf8"]
results = []


def run(name, command, cwd):
    t = time.monotonic()
    p = subprocess.run(command, cwd=cwd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, encoding="utf-8",
                       errors="replace")
    results.append((name, p.returncode, time.monotonic() - t))
    text = p.stdout if p.returncode else "\n".join(p.stdout.strip().splitlines()[-3:])
    print(f"--- {name}: {'OK' if p.returncode == 0 else 'FAILED'}\n{text}\n", flush=True)


def main(parts):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    parts = parts or {"python", "dart", "cross"}
    dart = shutil.which("dart")
    if parts & {"dart", "cross"}:
        if dart is None:
            sys.exit("The dart command was not found.")
        run("dart pub get", [dart, "pub", "get"], DART)
    if "python" in parts:
        run("python tests", [*PY, "-m", "pytest", "-q", "tests"], PYTHON)
    if "dart" in parts:
        run("dart tests", [dart, "test", "-r", "failures-only"], DART)
    if "cross" in parts:
        with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp:
            exe = os.path.join(tmp, "driver.exe")
            packages = "--packages=" + os.path.join(DART, ".dart_tool", "package_config.json")
            run("dart compile", [dart, "compile", "exe", packages, os.path.join(CROSS, "driver.dart"), "-o", exe], ROOT)
            run("compare", [*PY, os.path.join(CROSS, "compare.py"), exe, str(int(time.time())), "20"], ROOT)
    print("\n".join(f"{'OK    ' if code == 0 else 'FAILED'} {name} ({s:.0f} s)" for name, code, s in results))
    return int(any(code for _, code, _ in results))


if __name__ == "__main__":
    sys.exit(main(set(sys.argv[1:])))
