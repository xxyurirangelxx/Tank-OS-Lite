"""Put a running Tank Mini back into the ROM bootloader through the stock
USB-MIDI SysEx, using WinMM. The pedal then enumerates as "WL82 UBOOT1.00".

    python tools/enter_uboot.py

Com o TankOS-lite gravado, o caminho equivalente eh segurar qualquer
footswitch ao ligar (escape de boot) ou o comando BOOT do protocolo
CDC (tools/tankos_link.py). Este script eh para o firmware de fabrica.
"""

import ctypes as c
import time
from ctypes import wintypes as w

SYSEX = bytes.fromhex("F02224357DF7")
PORT_NAME = "USB-Midi"


class Caps(c.Structure):
    _fields_ = [("vendor", w.WORD), ("product", w.WORD), ("ver", w.UINT),
                ("name", w.WCHAR * 32), ("details", w.WORD * 4), ("support", w.DWORD)]


class Header(c.Structure):
    _fields_ = [("data", c.c_void_p), ("length", w.DWORD), ("recorded", w.DWORD),
                ("user", c.c_size_t), ("flags", w.DWORD), ("next", c.c_void_p),
                ("reserved", c.c_size_t), ("offset", w.DWORD), ("padding", c.c_size_t * 8)]


def check(result):
    if result:
        raise RuntimeError(f"WinMM status {result}")


def main():
    midi = c.WinDLL("winmm")
    midi.midiOutOpen.argtypes = [c.POINTER(w.HANDLE), w.UINT, c.c_size_t, c.c_size_t, w.DWORD]
    midi.midiOutGetDevCapsW.argtypes = [c.c_size_t, c.POINTER(Caps), w.UINT]
    for name in ("midiOutPrepareHeader", "midiOutLongMsg", "midiOutUnprepareHeader"):
        getattr(midi, name).argtypes = [w.HANDLE, c.POINTER(Header), w.UINT]
    midi.midiOutReset.argtypes = [w.HANDLE]
    midi.midiOutClose.argtypes = [w.HANDLE]

    ports = []
    for index in range(midi.midiOutGetNumDevs()):
        caps = Caps()
        if not midi.midiOutGetDevCapsW(index, c.byref(caps), c.sizeof(caps)) and caps.name == PORT_NAME:
            ports.append(index)
    if len(ports) != 1:
        raise SystemExit(f"expected one {PORT_NAME} port, found {len(ports)}")

    handle = w.HANDLE()
    check(midi.midiOutOpen(c.byref(handle), ports[0], 0, 0, 0))
    data = c.create_string_buffer(SYSEX)
    header = Header(data=c.addressof(data), length=len(SYSEX))
    try:
        check(midi.midiOutPrepareHeader(handle, c.byref(header), c.sizeof(header)))
        try:
            check(midi.midiOutLongMsg(handle, c.byref(header), c.sizeof(header)))
            deadline = time.monotonic() + 2
            while not header.flags & 1 and time.monotonic() < deadline:
                time.sleep(0.01)
            if not header.flags & 1:
                raise RuntimeError("MIDI send timed out")
        finally:
            if not header.flags & 1:
                midi.midiOutReset(handle)
            midi.midiOutUnprepareHeader(handle, c.byref(header), c.sizeof(header))
    finally:
        midi.midiOutClose(handle)
    print("UBOOT SysEx sent")


if __name__ == "__main__":
    main()
