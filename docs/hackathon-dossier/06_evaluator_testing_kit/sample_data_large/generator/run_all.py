"""Regenerate the complete 7-volume NH-48E synthetic DPR and ground-truth answer key."""
import subprocess
import sys
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent


def run(args):
    print("+", " ".join(args), flush=True)
    subprocess.run([sys.executable] + args, cwd=str(BASE_DIR), check=True)


def main():
    run(["model.py"])
    run(["audit.py"])
    run(["defects.py"])
    for v in ("1", "2"):
        run(["v12.py", v])
    for v in ("3", "4"):
        run(["v34.py", v])
    for v in ("5", "6", "7"):
        run(["v567.py", v])
    run(["merge.py"])
    run(["build_key.py"])


if __name__ == "__main__":
    main()
