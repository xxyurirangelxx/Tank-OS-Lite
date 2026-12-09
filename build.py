#!/usr/bin/env python3
"""Build simples do TankOS-lite (inicio do firmware Pi32v2).

Uso:
    python build.py           compila src/*.c + src/*.S, linka com
                              src/app.ld -> build/app.elf e extrai
                              build/app.bin (imagem bruta .text+.data)
    python build.py check     mostra o clang e compila+linka
    python build.py clean     apaga build/

O app.bin gerado eh a imagem linkada crua: ainda NAO eh gravavel na
pedaleira (falta o empacotamento JLFS/ENC e a gravacao continua sendo
etapa separada, com backup integral e aprovacao explicita).
"""
import os
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
SRC = ROOT / "src"
BUILD = ROOT / "build"
TC_DIR = "pi32v2-llvm-23.1.5-5-windows-x64"
CFLAGS = [
    "--target=pi32v2", "-mcpu=r3", "-ffreestanding", "-nostdlib",
    "-std=c11", "-Wall", "-Wextra", "-Werror",
]


def find_clang():
    """Procura o clang Pi32v2: PI32V2_CLANG, .toolchain/ (copia local), PATH."""
    candidates = []
    if os.environ.get("PI32V2_CLANG"):
        candidates.append(Path(os.environ["PI32V2_CLANG"]))
    candidates.append(ROOT / ".toolchain" / TC_DIR / "bin" / "clang.exe")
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
    sources = sorted(SRC.glob("*.c")) + sorted(SRC.glob("*.S"))
    if not sources:
        print("src/ esta vazio: nada para compilar.")
        return 1
    BUILD.mkdir(exist_ok=True)
    objs = []
    for src in sources:
        obj = BUILD / (src.stem + ".o")
        rc = run([str(clang)] + CFLAGS + ["-c", str(src), "-o", str(obj)])
        if rc != 0:
            return rc
        print("ok ->", obj)
        objs.append(obj)
    # startup.o primeiro na linha de link (o .ld tambem faz KEEP do crt0).
    objs.sort(key=lambda p: (p.stem != "startup", p.stem))

    ld = clang.parent / "ld.lld.exe"
    objcopy = clang.parent / "llvm-objcopy.exe"
    if not ld.is_file() or not objcopy.is_file():
        print("ld.lld/llvm-objcopy nao encontrados ao lado do clang:", clang.parent)
        return 1
    elf = BUILD / "app.elf"
    rc = run([str(ld), "-e", "_start", "-T", str(SRC / "app.ld"),
              *[str(o) for o in objs], "-o", str(elf)])
    if rc != 0:
        return rc
    print("ok ->", elf)
    appbin = BUILD / "app.bin"
    rc = run([str(objcopy), "-O", "binary", "-j", ".text", "-j", ".data",
              str(elf), str(appbin)])
    if rc != 0:
        return rc
    print("ok ->", appbin, "(%d bytes, imagem crua; NAO gravavel ainda)" % appbin.stat().st_size)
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
        readelf = clang.parent / "llvm-readelf.exe"
        elf = BUILD / "app.elf"
        if readelf.is_file() and elf.is_file():
            print()
            print("llvm-readelf -h/-S (app.elf):")
            out = subprocess.run([str(readelf), "-h", "-S", str(elf)],
                                 capture_output=True, text=True)
            keep = [ln for ln in out.stdout.splitlines()
                    if any(k in ln for k in ("Entry", ".text", ".data", ".bss",
                                             ".dma", ".status", ".noinit"))]
            print("\n".join(keep[:14]))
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
