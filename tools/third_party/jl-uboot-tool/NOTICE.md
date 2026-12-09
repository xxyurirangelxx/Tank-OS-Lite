# jl-uboot-tool (copia local)

Codigo vendido de `kagaimiq/jl-uboot-tool` (commit `adb3f18`), licenca MIT em
`LICENSE` e README original em `README.md`.

Foram copiados apenas os modulos usados por `tools/backup.py` e `tools/flash.py`
(`jltech/`, `scsiio/`) e o loader USB da WL82. O loader
`data/loaderblobs/usb/wl82loader.bin` tem SHA-256 fixo nas ferramentas:

```
d41da6126760c9d66660bcc0cac8d27d221806c5e369a8036921efe68dca5376
```

Unica alteracao: `jltech/crc.py` usa apenas a biblioteca padrao do Python
(`binascii.crc_hqx`), equivalente ao CRC-16 do original, para nao exigir `crcmod`.

Nada aqui e gravado na pedaleira por iniciativa propria; veja o README raiz.
