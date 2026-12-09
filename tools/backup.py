"""Back up the Tank Mini flash. Read-only: this tool never erases or writes.

Copiado de TankOS-organizado/firmware-tank-mini/tools/backup.py (caminho
validado nesta unidade). Ajustes locais: caminho do jl-uboot-tool vendido,
estabilizacao/retry do USB apos carregar o loader na RAM.

O pedal deve estar no ROM bootloader ("WL82 UBOOT1.00"); use
tools/enter_uboot.py primeiro. Duas leituras completas sao comparadas antes
de salvar.
"""

import argparse
import hashlib
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
JL_TOOL = ROOT / "tools" / "third_party" / "jl-uboot-tool"
LOADER = JL_TOOL / "data" / "loaderblobs" / "usb" / "wl82loader.bin"
LOADER_SHA256 = "d41da6126760c9d66660bcc0cac8d27d221806c5e369a8036921efe68dca5376"
FLASH_SIZE = 1 << 20
BLOCK = 512
CHIP_KEY = 0x980F
JEDEC = 0xEB6014


def install_modules():
    if not LOADER.exists():
        raise SystemExit(f"loader local ausente: {LOADER}")
    import binascii
    from types import ModuleType

    crc = ModuleType("jltech.crc")
    crc.jl_crc16 = lambda data, seed=0: binascii.crc_hqx(data, seed)
    sys.modules[crc.__name__] = crc
    sys.path.insert(0, str(JL_TOOL))
    from jltech.uboot import JL_LoaderV2, JL_MSCDevice, JL_UBOOT
    from scsiio import SCSIDev
    return JL_LoaderV2, JL_MSCDevice, JL_UBOOT, SCSIDev


def find_disk():
    import re
    import subprocess

    pattern = re.compile(
        r"\\\\\?\\USBSTOR#Disk&Ven_WL82&Prod_UBOOT1\.00&Rev_1\.00#[^#]+"
        + re.escape(r"#{53f56307-b6bf-11d0-94f2-00a0c91efb8b}"), re.IGNORECASE)
    result = subprocess.run(
        ["pnputil.exe", "/enum-interfaces", "/enabled",
         "/class", "{53f56307-b6bf-11d0-94f2-00a0c91efb8b}"],
        capture_output=True, timeout=10, check=False)
    text = result.stdout.decode("utf-8", "ignore") + result.stderr.decode("utf-8", "ignore")
    found = pattern.findall(text)
    if len(found) != 1:
        raise SystemExit(f"expected one WL82 UBOOT disk, found {len(found)}; "
                         "is the pedal in UBOOT? (tools/enter_uboot.py)")
    return found[0]


def read_block(loader, address, count, reopen, retries=8):
    for attempt in range(retries):
        try:
            data = loader.flash_read(address, count)
            if len(data) != count:
                raise IOError(f"short read at {address:#08x}")
            return data, loader
        except Exception as exc:
            if attempt + 1 == retries:
                raise
            print(f"  retry {attempt + 1} at {address:#08x}: {exc}", flush=True)
            time.sleep(0.5)
            loader = reopen()
    raise AssertionError("unreachable")


def read_flash(loader, block, reopen, progress=True):
    image = bytearray()
    for address in range(0, FLASH_SIZE, block):
        count = min(block, FLASH_SIZE - address)
        data, loader = read_block(loader, address, count, reopen)
        image.extend(data)
        if progress and (address // block) % 256 == 0:
            print(f"  read {address:#07x}/{FLASH_SIZE:#07x}", flush=True)
    return bytes(image), loader


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--disk")
    parser.add_argument("--single-read", action="store_true",
                        help="skip the second read and its comparison (not recommended)")
    args = parser.parse_args()
    if args.out.exists():
        raise SystemExit(f"{args.out} already exists; pick another name")

    JL_LoaderV2, JL_MSCDevice, JL_UBOOT, SCSIDev = install_modules()
    binary = LOADER.read_bytes()
    if hashlib.sha256(binary).hexdigest() != LOADER_SHA256:
        raise SystemExit("WL82 loader hash mismatch")

    disk = args.disk or find_disk()
    scsi = SCSIDev(disk)
    try:
        device = object.__new__(JL_MSCDevice)
        device.dev = scsi
        vendor, product, _ = device.inquiry()
        if (vendor, product) != ("WL82", "UBOOT1.00"):
            raise SystemExit(f"unexpected device: {vendor} {product}")
        rom = JL_UBOOT(scsi)
        for offset in range(0, len(binary), BLOCK):
            rom.mem_write(0x01C02000 + offset, binary[offset:offset + BLOCK])
        rom.mem_jump(0x01C02000, 1)
        time.sleep(0.5)  # estabilizacao do loader apos o jump
        loader = JL_LoaderV2(scsi)
        key = loader.chip_key()
        jedec = loader.online_device()["id"]
        if key != CHIP_KEY or jedec != JEDEC:
            raise SystemExit(f"hardware identity differs from the verified unit "
                             f"(key={key:#06x} jedec={jedec:#08x})")
        block = min(loader.usb_buffer_size(), 32768)
        if block <= 0:
            raise SystemExit("loader reported an empty USB buffer")

        def reopen():
            nonlocal scsi
            try:
                scsi.close()
            except Exception:
                pass
            scsi = SCSIDev(disk)
            return JL_LoaderV2(scsi)

        print(f"disk {disk}", flush=True)
        print(f"chip key {key:#06x}, JEDEC {jedec:#08x}, {FLASH_SIZE // 1024} KiB", flush=True)
        print("read 1", flush=True)
        first, loader = read_flash(loader, block, reopen)
        if args.single_read:
            image = first
        else:
            print("read 2", flush=True)
            second, loader = read_flash(loader, block, reopen)
            if first != second:
                offset = next(i for i, (a, b) in enumerate(zip(first, second)) if a != b)
                raise SystemExit(f"the two reads differ at {offset:#08x}; nothing was saved. "
                                 "Re-seat the cable and try again.")
            image = first
    finally:
        scsi.close()

    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_bytes(image)
    if args.out.read_bytes() != image:
        raise SystemExit("the saved file differs from the data read")

    digest = hashlib.sha256(image).hexdigest()
    args.out.with_suffix(".sha256").write_text(f"{digest}  {args.out.name}\n", encoding="ascii")
    print(f"saved {args.out} ({len(image)} bytes)")
    print(f"sha256 {digest}")
    if image[:0x4000] == bytes(0x4000):
        print("warning: the bootloader region is all zeros", flush=True)


if __name__ == "__main__":
    main()
