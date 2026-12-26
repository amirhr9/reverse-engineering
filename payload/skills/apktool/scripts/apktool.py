#!/usr/bin/env python3
"""Run the official pinned Apktool release, downloading a verified copy if needed."""
import hashlib
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import urllib.request
import zipfile

VERSION = "3.0.3"
SHA256 = "dbf930b076c6b9be08d57c449cacefc3bdd6b71ebd59b3066fc0e1f5b14f9423"
URL = f"https://github.com/iBotPeaches/Apktool/releases/download/v{VERSION}/apktool_{VERSION}.jar"


def verified(path):
    if not path.is_file():
        return False
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest() == SHA256


def main():
    java = shutil.which("java")
    if not java:
        print("Java is required; install Java before running Apktool.", file=sys.stderr)
        return 1
    base = Path(os.environ.get("XDG_DATA_HOME") or Path.home() / ".local/share")
    jar = base / "apktool" / f"apktool_{VERSION}.jar"
    if jar.exists() and not verified(jar):
        print(f"Apktool checksum mismatch: {jar}; refusing execution.", file=sys.stderr)
        return 1
    if not jar.exists():
        jar.parent.mkdir(parents=True, exist_ok=True)
        staged = None
        try:
            request = urllib.request.Request(URL, headers={"User-Agent": "Apktool-Work-Skill"})
            with tempfile.NamedTemporaryFile(dir=jar.parent, suffix=".part", delete=False) as output:
                staged = Path(output.name)
                with urllib.request.urlopen(request, timeout=60) as response:
                    shutil.copyfileobj(response, output)
            if not verified(staged) or not zipfile.is_zipfile(staged):
                raise ValueError("Downloaded Apktool failed release checksum/archive verification")
            staged.replace(jar)
        except Exception as error:
            print(f"Could not install Apktool: {error}", file=sys.stderr)
            return 1
        finally:
            if staged is not None:
                staged.unlink(missing_ok=True)
    return subprocess.call([java, "-jar", str(jar), *(sys.argv[1:] or ["--help"])])


if __name__ == "__main__":
    raise SystemExit(main())
