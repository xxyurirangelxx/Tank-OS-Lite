"""CRC usado pelo jltech.uboot, sem dependencias externas.

Substitui o crc.py original (que exigia o pacote crcmod) pela funcao equivalente
da biblioteca padrao: CRC-16/XMODEM, mesmo polinomio e semente do original.
"""

import binascii


def jl_crc16(data, seed=0):
    return binascii.crc_hqx(data, seed)
