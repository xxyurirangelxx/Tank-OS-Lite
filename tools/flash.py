"""Write a full Tank Mini image to the application area only.

Copiado de TankOS-organizado/firmware-tank-mini/tools/flash.py (caminho validado
nesta unidade). Ajustes locais: caminho do jl-uboot-tool vendido, backup por
argumento e estabilizacao/retry do USB apos carregar o loader na RAM.

O pedal deve estar no ROM bootloader ("WL82 UBOOT1.00"). So [0x4000, 0x95000)
eh apagado; cada setor gravado tem readback e o 1 MiB inteiro eh comparado no fim.
"""

import argparse
import binascii
import hashlib
import re
import sys
import time
from pathlib import Path
from types import ModuleType

ROOT = Path(__file__).resolve().parents[1]
JL_TOOL = ROOT / "tools" / "third_party" / "jl-uboot-tool"
LOADER = JL_TOOL / "data" / "loaderblobs" / "usb" / "wl82loader.bin"
LOADER_SHA256 = "d41da6126760c9d66660bcc0cac8d27d221806c5e369a8036921efe68dca5376"
DISK_RE = re.compile(
    r"\\\\\?\\USBSTOR#Disk&Ven_WL82&Prod_UBOOT1\.00&Rev_1\.00#[^#]+"
    + re.escape(r"#{53f56307-b6bf-11d0-94f2-00a0c91efb8b}"), re.IGNORECASE)
FLASH_SIZE = 1 << 20
SECTOR = 0x1000
BLOCK = 512
APP_START = 0x4000
APP_END = 0x95000
CHIP_KEY = 0x980F
JEDEC = 0xEB6014


def install_modules():
    if not LOADER.exists():
        raise SystemExit(f"loader local ausente: {LOADER}")
    crc = ModuleType("jltech.crc")
    crc.jl_crc16 = lambda data, seed=0: binascii.crc_hqx(data, seed)
    sys.modules[crc.__name__] = crc
    sys.path.insert(0, str(JL_TOOL))
    from jltech.uboot import JL_LoaderV2, JL_MSCDevice, JL_UBOOT
    from scsiio import SCSIDev
    from scsiio.common import SCSIException
    return JL_LoaderV2, JL_MSCDevice, JL_UBOOT, SCSIDev, SCSIException


def find_disk():
    import subprocess
    result = subprocess.run(
        ["pnputil.exe", "/enum-interfaces", "/enabled",
         "/class", "{53f56307-b6bf-11d0-94f2-00a0c91efb8b}"],
        capture_output=True, timeout=10, check=False)
    text = result.stdout.decode("utf-8", "ignore") + result.stderr.decode("utf-8", "ignore")
    found = DISK_RE.findall(text)
    if len(found) != 1:
        raise SystemExit(f"expected one WL82 UBOOT disk, found {len(found)}")
    return found[0]


def read_block(loader, address, count, reopen, retries=8):
    """Uma leitura; se o USB falhar, reabre e repete antes de desistir."""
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


def read_flash(loader, block, reopen):
    image = bytearray()
    for address in range(0, FLASH_SIZE, block):
        count = min(block, FLASH_SIZE - address)
        data, loader = read_block(loader, address, count, reopen)
        image.extend(data)
    return bytes(image), loader


def read_range(loader, start, end, block, reopen):
    data = bytearray()
    for address in range(start, end, block):
        count = min(block, end - address)
        chunk, loader = read_block(loader, address, count, reopen)
        data.extend(chunk)
    return bytes(data), loader


def write_block(loader, address, data, reopen, retries=8):
    """Mesma escrita, repetida se o USB falhar; o setor ja foi apagado."""
    for attempt in range(retries):
        try:
            loader.flash_write(address, data)
            return loader
        except Exception as exc:
            if attempt + 1 == retries:
                raise
            print(f"  write retry {attempt + 1} at {address:#08x}: {exc}", flush=True)
            time.sleep(0.5)
            loader = reopen()
    raise AssertionError("unreachable")


def compare(left, right, label):
    if left == right:
        return
    offset = next(i for i, (a, b) in enumerate(zip(left, right)) if a != b)
    raise SystemExit(f"{label}: first difference at {offset:#08x}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("image", type=Path, help="full 1 MiB image from make_image.py")
    parser.add_argument("--backup", type=Path, required=True,
                        help="backup mestre verificado da unidade")
    parser.add_argument("--backup-sha256",
                        help="opcional: exige este SHA-256 para o arquivo de backup")
    parser.add_argument("--disk")
    parser.add_argument("--save-backup", type=Path)
    parser.add_argument("--no-restart", action="store_true")
    parser.add_argument("--dry-run", action="store_true", help="read and verify only, never write")
    args = parser.parse_args()

    image = args.image.read_bytes()
    backup = args.backup.read_bytes()
    if len(image) != FLASH_SIZE or len(backup) != FLASH_SIZE:
        raise SystemExit("both images must be exactly 1 MiB")
    if args.backup_sha256 and hashlib.sha256(backup).hexdigest() != args.backup_sha256:
        raise SystemExit("reference backup hash mismatch")
    # Only the app area is ever written, so the image's own content outside it
    # is just carried along. What matters is that the regions that must never
    # change are the verified ones. USR [0xBF000,0xFF000) is dynamic state and
    # is neither written nor required to match.
    for start, end, label in ((0x0000, APP_START, "bootloader"),
                              (APP_END, 0x0BE000, "VM"),
                              (0x0BE000, 0x0BF000, "BTIF"),
                              (0x0FF000, FLASH_SIZE, "key/MAC")):
        if image[start:end] != backup[start:end]:
            raise SystemExit(f"the image changes the protected {label} region")

    JL_LoaderV2, JL_MSCDevice, JL_UBOOT, SCSIDev, SCSIException = install_modules()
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
        if loader.chip_key() != CHIP_KEY or loader.online_device()["id"] != JEDEC:
            raise SystemExit("hardware identity differs from the verified Tank Mini")
        usb_block = loader.usb_buffer_size()
        if usb_block <= 0:
            raise SystemExit("loader reported an empty USB buffer")
        # Menos transferencias USB: leitura no buffer nativo do loader,
        # escrita limitada ao tamanho do setor que foi apagado.
        read_bs = min(usb_block, 32768)
        write_bs = min(usb_block, SECTOR)

        def reopen():
            nonlocal scsi
            try:
                scsi.close()
            except Exception:
                pass
            scsi = SCSIDev(disk)
            return JL_LoaderV2(scsi)

        current, loader = read_flash(loader, read_bs, reopen)
        again, loader = read_flash(loader, read_bs, reopen)
        compare(again, current, "two live flash reads differed")
        for start, end, label in ((0x0000, APP_START, "bootloader"),
                                  (APP_END, 0x0BE000, "VM"),
                                  (0x0BE000, 0x0BF000, "BTIF"),
                                  (0x0FF000, FLASH_SIZE, "key/MAC")):
            compare(current[start:end], backup[start:end], f"live {label} differs from the backup")
        print(f"pre-write flash verified: sha256 {hashlib.sha256(current).hexdigest()}", flush=True)
        if args.save_backup:
            args.save_backup.write_bytes(current)
            print(f"backup saved to {args.save_backup}", flush=True)

        expected = current[:APP_START] + image[APP_START:APP_END] + current[APP_END:]
        plan = [address for address in range(APP_START, APP_END, SECTOR)
                if current[address:address + SECTOR] != expected[address:address + SECTOR]]
        for address in plan:
            if address < APP_START or address + SECTOR > APP_END:
                raise SystemExit(f"refusing erase outside the app area: {address:#x}")
        if not plan:
            print("flash already matches the image; nothing to write", flush=True)

        written = 0
        for address in plan:
            end = address + SECTOR
            if args.dry_run:
                written += 1
                continue
            loader.flash_erase_sector(address)
            for offset in range(0, SECTOR, write_bs):
                loader = write_block(loader, address + offset,
                                     expected[address + offset:address + offset + write_bs], reopen)
            sector, loader = read_range(loader, address, end, read_bs, reopen)
            compare(sector, expected[address:end], f"sector readback failed at {address:#x}")
            written += 1
            print(f"sector {address:#08x} written and verified", flush=True)

        if args.dry_run:
            print(f"dry run: {written} sectors would be written; flash untouched")
            return
        final, loader = read_flash(loader, read_bs, reopen)
        compare(final, expected, "final flash comparison failed")
        print(f"write verified: {written} sectors, full 1 MiB matches", flush=True)
        if not args.no_restart:
            try:
                loader.run_app(1)
            except SCSIException:
                print("restart transport closed, as expected")
    finally:
        scsi.close()


if __name__ == "__main__":
    main()
