#!/usr/bin/env python3
"""Build simples do TankOS-lite (ambiente Pi32v2, sem firmware ainda).

Uso:
    python rebuild/build.py           compila rebuild/src/*.c -> build/*.o
    python rebuild/build.py check     mostra o clang e compila
    python rebuild/build.py clean     apaga build/

So gera objetos (.o): ainda nao ha link, startup ou linker script,
portanto nada aqui e gravavel na pedaleira.
"""
import os
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SRC = ROOT / "rebuild" / "src"
BUILD = ROOT / "build"
TC_DIR = "pi32v2-llvm-23.1.5-5-windows-x64"
CFLAGS = [
    "--target=pi32v2", "-mcpu=r3", "-ffreestanding", "-nostdlib",
    "-std=c11", "-Wall", "-Wextra", "-Werror",
]


def find_clang():
    """Procura o clang Pi32v2: PI32V2_CLANG, .toolchain/, copia local irma, PATH."""
    candidates = []
    if os.environ.get("PI32V2_CLANG"):
        candidates.append(Path(os.environ["PI32V2_CLANG"]))
    candidates.append(ROOT / ".toolchain" / TC_DIR / "bin" / "clang.exe")
    candidates.append(
        ROOT.parent / "TANK-OS ANTIGOS" / "tank-rig" / ".toolchain" / TC_DIR / "bin" / "clang.exe"
    )
    for c in candidates:
        if c.is_file():
            return c
    which = shutil.which("clang")
    return Path(which) if which else None


def run(cmd):
    print("+", " ".join(str(x) for x in cmd))
    return subprocess.run(cmd).returncode


def build():
    clang = find_clang()
    if clang is None:
        print("clang pi32v2 nao encontrado.")
        print("Defina PI32V2_CLANG ou copie a toolchain para .toolchain/" + TC_DIR)
        return 1
    sources = sorted(SRC.glob("*.c"))
    if not sources:
        print("rebuild/src/ esta vazio: nada para compilar.")
        return 1
    BUILD.mkdir(exist_ok=True)
    for src in sources:
        obj = BUILD / (src.stem + ".o")
        rc = run([str(clang)] + CFLAGS + ["-c", str(src), "-o", str(obj)])
        if rc != 0:
            return rc
        print("ok ->", obj)
    print()
    print("Objetos em build/ (sem link; nada gravavel na pedaleira).")
    return 0


def check():
    clang = find_clang()
    if clang is None:
        print("clang pi32v2 nao encontrado.")
        print("Defina PI32V2_CLANG ou copie a toolchain para .toolchain/" + TC_DIR)
        return 1
    out = subprocess.run([str(clang), "--version"], capture_output=True, text=True)
    print("clang:", " ".join(out.stdout.splitlines()[:2]))
    rc = build()
    if rc == 0:
        objdump = clang.parent / "llvm-objdump.exe"
        objs = sorted(BUILD.glob("*.o"))
        if objdump.is_file() and objs:
            print()
            print("llvm-objdump -h (primeiro objeto):")
            out = subprocess.run([str(objdump), "-h", str(objs[0])],
                                 capture_output=True, text=True)
            print("\n".join(out.stdout.splitlines()[:8]))
    return rc


def main():
    cmd = sys.argv[1] if len(sys.argv) > 1 else "build"
    if cmd == "build":
        return build()
    if cmd == "check":
        return check()
    if cmd == "clean":
        shutil.rmtree(BUILD, ignore_errors=True)
        print("build/ apagado")
        return 0
    print(__doc__)
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
