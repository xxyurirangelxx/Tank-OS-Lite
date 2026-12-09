# TankOS-lite

Firmware inicial em C para a pedaleira **M-VAVE Tank Mini** (JieLi
AC791N/WL82, núcleo Pi32v2).

O build gera `build/app.bin`. As ferramentas em `tools/` empacotam essa imagem
junto com o backup da unidade e, somente com sua aprovação, gravam a área de
aplicação da pedaleira. O firmware ainda não foi testado no hardware.

## Estrutura

```text
build.py                 build do firmware
src/                     firmware (entrada, USB, footswitch)
tools/                   backup, imagem, gravação, restauração, cliente USB
tools/third_party/       jl-uboot-tool (cópia local, MIT)
tools/jlfs/              empacotador JLFS (cópia local, MIT)
build/                   saída gerada (ignorada pelo git)
.toolchain/              compilador Pi32v2 local (ignorado pelo git)
backups/                 backup mestre da unidade (privado, ignorado)
```

## Build

```powershell
python build.py check
python build.py
python build.py clean
```

Precisa de Python 3 e do compilador Pi32v2 em `.toolchain/` (ou na variável
`PI32V2_CLANG`). não são necessários pacotes extras para compilar ou gravar.

## Voltar ao modo de gravação

- Segure qualquer footswitch ao ligar a pedaleira: o firmware entra no modo de
  download USB.
- Com o firmware de fábrica: `python tools/enter_uboot.py`.
- Já com o TankOS-lite rodando: `python tools/tankos_link.py --port COM5 boot --yes`.

O footswitch é verificado só na partida; se o firmware travar depois disso,
use um dos outros caminhos. Esse escape ainda não foi validado no hardware.

## Cliente USB (opcional)

O protocolo é simples: comandos em texto por USB serial. O cliente precisa de
`pyserial` apenas para falar com a porta(serial); o `self-test` funciona sem ele.

```powershell
python tools/tankos_link.py list
python tools/tankos_link.py --port COM5 ping
python tools/tankos_link.py --port COM5 status
python tools/tankos_link.py self-test
```

## Backup, imagem e gravação

Com a pedaleira no modo de download:

```powershell
python tools/backup.py --out backups/master.bin
python build.py
python tools/make_image.py --backup backups/master.bin --out build/flash.bin
python tools/flash.py build/flash.bin --backup backups/master.bin --dry-run
python tools/flash.py build/flash.bin --backup backups/master.bin
python tools/restore.py backups/master.bin --yes
```

O `--dry-run` só lê e verifica; a última gravação e a restauração exigem sua
aprovação. Antes de apagar qualquer setor, as ferramentas conferem o chip
contra o backup e, depois de gravar, verificam a leitura. Bootloader, VM,
BTIF, USR e a área de chave/MAC não são alterados.

Todas as dependências estão neste repositório; não é preciso clonar nada de
outras pastas. `references/` é apenas material de consulta local.

## Segurança

Nada é gravado automaticamente. Antes de qualquer escrita é feito backup
integral da unidade. O backup contém dados privados (chave e MAC) e fica em
`backups/`, fora do git. Se alguma verificação falhar, o processo para.
