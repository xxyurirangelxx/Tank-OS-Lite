"""Build a full 1 MiB Tank Mini image around build/app.bin (nosso binario linkado cru).

Read-only on every input; writes only --out. The application area is repacked
with the JLFS tool (same container, CRC16/XMODEM), everything outside
[0x4000, 0x95000) is copied verbatim from the verified backup (o backup
mestre da unidade, feito por tools/backup.py -- arquivo privado, nunca
versionado). Nada fora da area de aplicacao eh alterado.
"""

import argparse
import hashlib
import importlib.util
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
JLFS = ROOT / "tools" / "jlfs"
APP = ROOT / "build" / "app.bin"
OUT = ROOT / "build" / "flash.bin"
APP_START = 0x4000
APP_END = 0x95000
FLASH_SIZE = 1 << 20
CHIP_KEY = 0x980F


def load(name):
    spec = importlib.util.spec_from_file_location(name, JLFS / f"{name}.py")
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--backup", type=Path, required=True,
                        help="backup mestre verificado da unidade (1 MiB, privado)")
    parser.add_argument("--app", type=Path, default=APP)
    parser.add_argument("--out", type=Path, default=OUT)
    parser.add_argument("--force", action="store_true", help="overwrite --out")
    args = parser.parse_args()

    backup = args.backup.read_bytes()
    app = args.app.read_bytes()
    if len(backup) != FLASH_SIZE:
        raise SystemExit(f"{args.backup} is not a 1 MiB Tank Mini image")
    if not app:
        raise SystemExit("the application image is empty")
    if args.out.exists() and not args.force:
        raise SystemExit(f"{args.out} exists (use --force)")
    if args.out.resolve() == args.backup.resolve():
        raise SystemExit("refusing to overwrite the master backup")

    repack = load("repack_app")
    template = backup[APP_START:APP_END]
    decrypted = repack.decrypt(template, CHIP_KEY, 0)
    entries, problems = repack.check_dir(decrypted)
    if problems:
        raise SystemExit("the backup app area has CRC problems: " + ", ".join(problems))
    # The real limit is the app.bin slot inside the JLFS container, which is
    # smaller than the app area. Check it here so the failure names the limit
    # instead of surfacing inside the repacker.
    size = entries["app.bin"]["size"]
    if len(app) > size:
        raise SystemExit(f"the firmware is {len(app)} bytes; the JLFS app.bin slot "
                         f"holds {size} ({(APP_END - APP_START) // 1024} KiB app area)")

    area = repack.repack(template, app.ljust(size, b"\xff"))
    image = backup[:APP_START] + area + backup[APP_END:]
    # Not assert: these must hold even under python -O.
    if image[:APP_START] != backup[:APP_START]:
        raise SystemExit("internal error: bytes below the app area changed")
    if image[APP_END:] != backup[APP_END:]:
        raise SystemExit("internal error: bytes above the app area changed")

    _entries, problems = repack.check_dir(repack.decrypt(area, CHIP_KEY, 0))
    if problems:
        raise SystemExit("generated JLFS CRCs are invalid: " + ", ".join(problems))
    if image == backup:
        raise SystemExit("the generated image is identical to the backup")

    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_bytes(image)
    print(f"app       {len(app):8d} bytes sha256 {hashlib.sha256(app).hexdigest()}")
    print(f"image     {len(image):8d} bytes sha256 {hashlib.sha256(image).hexdigest()}")
    print(f"wrote {args.out}")


if __name__ == "__main__":
    main()
