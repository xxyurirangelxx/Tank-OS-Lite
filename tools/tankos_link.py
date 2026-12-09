#!/usr/bin/env python3
"""Cliente host do protocolo TankOS-lite v1 (USB CDC-ACM) para a Tank Mini.

Uso:
    python tools/tankos_link.py list
    python tools/tankos_link.py --port COM5 ping
    python tools/tankos_link.py --port COM5 status
    python tools/tankos_link.py --port COM5 echo "ola pedaleira"
    python tools/tankos_link.py --port COM5 boot --yes     # entra no UBOOT1.00
    python tools/tankos_link.py self-test                  # sem hardware

O protocolo (linhas ASCII, 1 pedido -> 1 resposta) eh o mesmo de
src/usbproto.h. Requer pyserial. Contra o firmware atual o comando so
funciona depois que o driver CDC-ACM existir no firmware; o self-test
valida o cliente contra um aparelho simulado que espelha a especificacao.
"""
import argparse
import sys

PROTO_VERSION = 1
FW_VERSION = "0.1.0"
MAX_LINE = 96
DEFAULT_BAUD = 115200
DEFAULT_TIMEOUT = 2.0


class ProtoError(Exception):
    """Resposta ERR do aparelho ou falha de transporte."""


class TankosLink:
    """Fala o protocolo sobre um objeto com write()/readline() bytes."""

    def __init__(self, ser):
        self.ser = ser

    def command(self, line):
        if "\n" in line or "\r" in line:
            raise ValueError("comando nao pode conter quebra de linha")
        if len(line.encode("ascii", "replace")) > MAX_LINE:
            raise ProtoError("linha longa demais para o protocolo")
        self.ser.write(line.encode("ascii") + b"\n")
        raw = self.ser.readline()
        if not raw:
            raise ProtoError("sem resposta (timeout)")
        resp = raw.decode("ascii", "replace").strip()
        if resp.startswith("ERR"):
            raise ProtoError(resp)
        return resp

    def ping(self):
        return self.command("PING")

    def ver(self):
        return self.command("VER")

    def model(self):
        return self.command("MODEL")

    def help(self):
        return self.command("HELP")

    def status(self):
        return self.command("STATUS")

    def echo(self, text):
        return self.command("ECHO " + text)

    def boot(self):
        return self.command("BOOT")


class FakeDevice:
    """Aparelho simulado: espelha src/usbproto.c para o self-test.

    Nao valida o firmware C (isso exige o driver CDC + hardware);
    valida enquadramento, parsing e fluxo do cliente host.
    """

    def __init__(self):
        self.rx = 0
        self.ok = 0
        self.err = 0
        self.boot_requested = False
        self._pending = b""

    def write(self, data):
        line = data.decode("ascii", "replace").strip()
        if not line:
            return len(data)
        self.rx += 1
        parts = line.split(None, 1)
        cmd = parts[0].upper()
        arg = parts[1].strip() if len(parts) > 1 else ""
        known_noarg = {
            "PING": "PONG",
            "VER": "VER TankOS-lite fw=%s proto=%d" % (FW_VERSION, PROTO_VERSION),
            "MODEL": "MODEL Tank Mini (AC791N/WL82)",
            "HELP": "HELP PING VER MODEL HELP STATUS ECHO BOOT",
        }
        if cmd == "ECHO":
            if not arg:
                self.err += 1
                resp = "ERR bad_args"
            else:
                self.ok += 1
                resp = "ECHO " + arg
        elif cmd in known_noarg:
            if arg:
                self.err += 1
                resp = "ERR bad_args"
            else:
                self.ok += 1
                resp = known_noarg[cmd]
        elif cmd == "STATUS":
            if arg:
                self.err += 1
                resp = "ERR bad_args"
            else:
                self.ok += 1
                resp = "STATUS rx=%d ok=%d err=%d uptime_ms=0" % (
                    self.rx, self.ok, self.err)
        elif cmd == "BOOT":
            if arg:
                self.err += 1
                resp = "ERR bad_args"
            else:
                self.ok += 1
                self.boot_requested = True
                resp = "BOOT ok"
        else:
            self.err += 1
            resp = "ERR unknown_command"
        self._pending = resp.encode("ascii") + b"\n"
        return len(data)

    def readline(self):
        data, self._pending = self._pending, b""
        return data


def self_test():
    failures = []

    def check(name, got, want):
        if got != want:
            failures.append("%s: got %r want %r" % (name, got, want))

    link = TankosLink(FakeDevice())
    check("ping", link.ping(), "PONG")
    check("ver", link.ver(), "VER TankOS-lite fw=0.1.0 proto=1")
    check("model", link.model(), "MODEL Tank Mini (AC791N/WL82)")
    check("echo", link.echo("ola pedaleira"), "ECHO ola pedaleira")
    check("status-prefix", link.status().split()[0], "STATUS")
    try:
        link.command("FOO")
        failures.append("unknown: esperava erro")
    except ProtoError as e:
        check("unknown", str(e), "ERR unknown_command")
    try:
        link.command("PING extra")
        failures.append("bad_args: esperava erro")
    except ProtoError as e:
        check("bad_args", str(e), "ERR bad_args")
    check("boot", link.boot(), "BOOT ok")
    check("boot flag", link.ser.boot_requested, True)

    if failures:
        print("self-test FALHOU:")
        for f in failures:
            print("  -", f)
        return 1
    print("self-test ok (cliente contra aparelho simulado; firmware C nao exercitado)")
    return 0


def open_serial(port, baud, timeout):
    import serial  # pyserial, import tardio para o self-test nao precisar

    ser = serial.Serial(port, baud, timeout=timeout)
    ser.dtr = True  # o firmware Tank-OS-classico exige DTR ativo p/ enumerar comandos
    return ser


def main(argv=None):
    p = argparse.ArgumentParser(description="Cliente TankOS-lite via USB CDC-ACM")
    p.add_argument("--port", help="porta serial (ex.: COM5); omita p/ usar a unica encontrada")
    p.add_argument("--baud", type=int, default=DEFAULT_BAUD)
    p.add_argument("--timeout", type=float, default=DEFAULT_TIMEOUT)
    sub = p.add_subparsers(dest="cmd", required=True)
    sub.add_parser("list", help="lista portas seriais visiveis")
    sub.add_parser("ping")
    sub.add_parser("ver")
    sub.add_parser("model")
    sub.add_parser("help")
    sub.add_parser("status")
    e = sub.add_parser("echo")
    e.add_argument("texto")
    b = sub.add_parser("boot", help="pede entrada no UBOOT1.00 (exige --yes)")
    b.add_argument("--yes", action="store_true", help="confirma o boot no uboot")
    r = sub.add_parser("raw", help="envia uma linha qualquer")
    r.add_argument("linha")
    sub.add_parser("self-test", help="testa o cliente sem hardware")
    args = p.parse_args(argv)

    if args.cmd == "self-test":
        return self_test()
    if args.cmd == "list":
        import serial.tools.list_ports

        ports = list(serial.tools.list_ports.comports())
        if not ports:
            print("nenhuma porta serial encontrada")
            return 1
        for pt in ports:
            print("%s  %s" % (pt.device, pt.description))
        return 0
    if args.cmd == "boot" and not args.yes:
        print("boot recusado: use --yes para confirmar a entrada no UBOOT1.00")
        return 2

    port = args.port
    if not port:
        import serial.tools.list_ports

        ports = list(serial.tools.list_ports.comports())
        if len(ports) != 1:
            print("informe --port (use 'list'); encontradas: %s"
                  % ", ".join(pt.device for pt in ports) or "nenhuma")
            return 2
        port = ports[0].device

    try:
        ser = open_serial(port, args.baud, args.timeout)
    except Exception as ex:
        print("erro ao abrir %s: %s" % (port, ex))
        return 1
    try:
        link = TankosLink(ser)
        if args.cmd == "ping":
            resp = link.ping()
        elif args.cmd == "ver":
            resp = link.ver()
        elif args.cmd == "model":
            resp = link.model()
        elif args.cmd == "help":
            resp = link.help()
        elif args.cmd == "status":
            resp = link.status()
        elif args.cmd == "echo":
            resp = link.echo(args.texto)
        elif args.cmd == "boot":
            resp = link.boot()
        elif args.cmd == "raw":
            resp = link.command(args.linha)
        else:
            resp = ""
        print(resp)
        return 0
    except (ProtoError, ValueError) as ex:
        print("erro: %s" % ex)
        return 1
    finally:
        ser.close()


if __name__ == "__main__":
    raise SystemExit(main())
