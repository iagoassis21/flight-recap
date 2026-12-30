"""Compila os arquivos em C na primeira execução."""
import ctypes, os, shutil, subprocess
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent


def compilar(nome):
    fonte = RAIZ / "src" / f"{nome}.c"
    lib = RAIZ / "build" / f"{nome}.so"
    if not lib.exists() or lib.stat().st_mtime < fonte.stat().st_mtime:
        cc = shutil.which("cc") or shutil.which("gcc") or shutil.which("clang")
        if not cc:
            raise SystemExit("Instale um compilador C (gcc ou clang).")
        lib.parent.mkdir(exist_ok=True)
        tmp = lib.with_suffix(f".{os.getpid()}.so")
        subprocess.run([cc, "-O3", "-march=native", "-ffast-math", "-shared", "-fPIC", str(fonte), "-o", str(tmp), "-lm"], check=True)
        os.replace(tmp, lib)
    return ctypes.CDLL(str(lib))
