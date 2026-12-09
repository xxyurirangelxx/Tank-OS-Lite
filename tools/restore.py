"""Restaura o backup mestre da unidade — somente a area de aplicacao.

Valida o backup (tamanho, sidecar .sha256 do tools/backup.py quando
presente, CRCs JLFS da area de app) e delega para tools/flash.py, que
escreve apenas [0x4000, 0x95000) e verifica as regioes protegidas
(bootloader, VM/BTIF, key/MAC) contra o proprio backup antes de apagar
qualquer setor. Bootloader, VM, BTIF, USR e chave/MAC nunca sao
escritos por esta cadeia — aqui nem pelo flash.py.

    python tools/restore.py backups/master.bin --yes
    python tools/restore.py backups/master.bin --dry-run
"""

import argparse
import hashlib
import importlib.util
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
FLASH_SIZE = 1 << 20
APP_START = 0x4000
APP_END = 0x95000
CHIP_KEY = 0x980F


def load_jlfs_repack():
    path = ROOT / "tools" / "jlfs" / "repack_app.py"
    spec = importlib.util.spec_from_file_location("repack_app", path)
    module = importlib.util.module_from_spec(spec)
    sys.modules["repack_app"] = module
    spec.loader.exec_module(module)
    return module


def validate_backup(backup, require_sidecar):
    data = backup.read_bytes()
    if len(data) != FLASH_SIZE:
        raise SystemExit(f"{backup} nao tem exatamente 1 MiB")
    digest = hashlib.sha256(data).hexdigest()

    sidecar = backup.with_suffix(".sha256")
    if sidecar.is_file():
        want = sidecar.read_text(encoding="ascii").split()[0]
        if want != digest:
            raise SystemExit("sidecar .sha256 nao bate com o backup; recusando restaurar")
        print(f"sidecar ok: sha256 {digest}")
    elif require_sidecar:
        raise SystemExit(f"sidecar {sidecar} ausente e --require-sidecar foi pedido")
    else:
        print(f"aviso: sem sidecar .sha256 conferido (sha256 {digest})")

    repack = load_jlfs_repack()
    area = data[APP_START:APP_END]
    _entries, problems = repack.check_dir(repack.decrypt(area, CHIP_KEY, 0))
    if problems:
        raise SystemExit("area de app do backup tem CRCs invalidos: " + ", ".join(problems))
    print("JLFS da area de app: CRCs ok")
    return digest


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("backup", type=Path, help="backup mestre (1 MiB) de tools/backup.py")
    parser.add_argument("--yes", action="store_true",
                        help="confirma restaurar a area de aplicacao a partir do backup")
    parser.add_argument("--require-sidecar", action="store_true",
                        help="recusa restaurar se nao houver .sha256 conferivel")
    parser.add_argument("--dry-run", action="store_true",
                        help="le e verifica o chip, nao escreve nada")
    parser.add_argument("--disk")
    parser.add_argument("--jl-tool", type=Path)
    parser.add_argument("--no-restart", action="store_true")
    args = parser.parse_args()

    if not args.yes and not args.dry_run:
        print("restauracao recusada: use --yes para confirmar (ou --dry-run)")
        return 2

    digest = validate_backup(args.backup, args.require_sidecar)

    cmd = [sys.executable, str(ROOT / "tools" / "flash.py"), str(args.backup),
           "--backup", str(args.backup), "--backup-sha256", digest]
    if args.disk:
        cmd += ["--disk", args.disk]
    if args.jl_tool:
        cmd += ["--jl-tool", str(args.jl_tool)]
    if args.no_restart:
        cmd += ["--no-restart"]
    if args.dry_run:
        cmd += ["--dry-run"]
    print("+", " ".join(cmd))
    return subprocess.run(cmd).returncode


if __name__ == "__main__":
    raise SystemExit(main())
