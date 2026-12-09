# TankOS-lite

Firmware customizado em C para a pedaleira **M-VAVE Tank Mini**
(JieLi AC791N/WL82, nucleo Pi32v2).

**Status: inicio do firmware.** Ha `main` com escape de boot por
footswitch, protocolo USB CDC-ACM com driver, startup e linker script --
`python build.py` compila, linka (`build/app.elf`) e extrai a imagem
crua (`build/app.bin`). Falta o empacotamento JLFS/ENC para a imagem ser
gravavel; isso continua etapa separada, com backup e aprovacao explicita.

```text
TankOS-lite/
  README.md          este arquivo
  build.py             unico script de build (check / build / clean)
  src/main.c           ponto de entrada + escape de boot (item 1)
  src/footswitch.{c,h} leitura dos footswitches (PA0/PA3/PA10)
  src/uboot.{c,h}      entrada no UBOOT1.00 da mask ROM
  src/usbproto.{c,h}   protocolo de comando USB CDC-ACM v1 (lado firmware)
  src/usb_cdc.{c,h}    driver USB CDC (wrapper sobre o felucca-bsp)
  src/felucca/         driver USB do felucca-bsp vendorizado (MPL-2.0)
  src/startup.S        crt0: entry em 0x02000120, pilhas, .data/.bss, main
  src/app.ld           linker script (mapa XIP/RAM do TankOS-organizado)
  src/ac791n.h         registradores MMIO usados (GPIO A, power)
  tools/tankos_link.py cliente host do protocolo (lado computador)
  .toolchain/        toolchain Pi32v2 local (gitignored)
  build/             objetos gerados (gitignored)
```

## Uso

```powershell
python build.py check   # versao do clang + compila, linka e confere o ELF
python build.py         # compila src/*.c + src/*.S, linka -> build/app.bin
python build.py clean   # apaga build/
```

Requer Python 3 e o clang Pi32v2 (LLVM 23.1.5-5, de
[jvitkauskas/pi32v2-llvm](https://github.com/jvitkauskas/pi32v2-llvm/releases/tag/pi32v2-23.1.5-5)).
O `build.py` procura o clang nesta ordem:

1. variavel de ambiente `PI32V2_CLANG` (caminho do clang.exe);
2. `.toolchain/pi32v2-llvm-23.1.5-5-windows-x64/bin/clang.exe` -- baixe o zip
   do release e extraia aqui;
3. `clang` no PATH.

Compila como freestanding, sem libc:

```text
clang --target=pi32v2 -mcpu=r3 -ffreestanding -nostdlib -std=c11 -Wall -Wextra -Werror -c
```

## Escape de boot (item 1)

Segurar **qualquer footswitch durante a inicializacao** entra no modo de
download USB `WL82 UBOOT1.00` (VID `4C4A` PID `8057`) instantaneamente:
`main()` configura os pinos e le os footswitches como primeira acao,
antes de display, audio, USB ou qualquer outro periferico. Se qualquer
um estiver pressionado, `tankos_enter_uboot()` grava o marcador
`usb_update_mode\0` (16 bytes) na RAM retida em `0x01C7FD80` e pede o
reset por software (`PWR_CON` `0x00010000` bit 4); a mask ROM reconhece
o marcador no reset e expoe o disco UBOOT. Nao ha salto direto para a ROM.

| Footswitch | Pino | Nivel ativo |
|---|---|---|
| esquerdo | PA10 | baixo (0) |
| meio | PA0 | baixo (0) |
| direito | PA3 | baixo (0) |

Detalhes que importam (medidos no hardware): no AC791N, `DIR = 1` e
**entrada** (o inverso do usual) e os pinos usam pull-up interno.
Configurar `DIR &= ~mask` colocaria os footswitches como saida em nivel
baixo e leria todos como pressionados -- loop de UBOOT a cada boot.

Limitacoes honestas desta etapa:

- O escape depende de o firmware conseguir iniciar ate `main()`. E uma
  rede para erro *logico* depois do inicio do programa, nao para um
  binario que nem carrega -- um guarda de boots repetidos (3-boot guard)
  cobrindo esse caso e uma etapa separada e futura.
- Ainda nao ha teste em hardware do escape; pinos, marcador e reset vem
  de medicoes publicadas na propria Tank Mini e do caminho `usb_update_mode`
  do SDK JieLi, conferidos na desmontagem dos objetos gerados.
- Startup/linker ja existem e geram `app.bin` cru; falta o empacotamento
  JLFS/ENC para gravar, entao nada aqui e gravavel ainda.

## Protocolo USB (CDC-ACM)

Protocolo de comando v1, linhas de texto ASCII sobre USB CDC-ACM
(serial virtual, 115200 8N1): cada pedido e uma linha terminada em
`\n` (aceita `\r\n`) e gera exatamente uma linha de resposta, exceto
linha vazia, que e ignorada. Comandos sao case-insensitive; linha
maxima de 96 bytes nao terminada em erro `ERR line_too_long`.

| Pedido | Resposta |
|---|---|
| `PING` | `PONG` |
| `VER` | `VER TankOS-lite fw=0.1.0 proto=1` |
| `MODEL` | `MODEL Tank Mini (AC791N/WL82)` |
| `HELP` | `HELP PING VER MODEL HELP STATUS ECHO BOOT` |
| `STATUS` | `STATUS rx=<n> ok=<n> err=<n> uptime_ms=<n>` |
| `ECHO <texto>` | `ECHO <texto>` |
| `BOOT` | `BOOT ok` (e pede entrada no UBOOT1.00, apos enviar a resposta) |
| desconhecido / argumento indevido | `ERR unknown_command` / `ERR bad_args` |

O lado do firmware tem duas pecas: o nucleo do protocolo
(`src/usbproto.{c,h}`, independente de transporte) e o driver USB
(`src/usb_cdc.{c,h}` + copia vendorizada do driver do **felucca-bsp**,
MPL-2.0, em `src/felucca/` -- o mesmo caminho que o Tank-OS antigo ja
validou enumerando CDC na Mini). O device se apresenta como VID
`0x3654` PID `0x0002` ("TankOS-lite" / "Tank Mini"), expoe tambem a
interface USB-MIDI de fabrica (o SysEx de uboot continua funcionando
como saida extra) e e todo polling: `main()` roda o pump
byte -> `tankos_proto_feed()` -> resposta -> flush -> uboot no `BOOT`,
alimenta o watchdog a cada volta e reinicia o parser quando a sessao
USB muda. `STATUS.uptime_ms` agora vem do TIMER4 (24 MHz) real.

O lado do computador e `tools/tankos_link.py` (requer pyserial):

```powershell
python tools/tankos_link.py list
python tools/tankos_link.py --port COM5 ping
python tools/tankos_link.py --port COM5 status
python tools/tankos_link.py --port COM5 echo "ola pedaleira"
python tools/tankos_link.py --port COM5 boot --yes   # exige --yes de proposito
python tools/tankos_link.py self-test                # sem hardware
```

O cliente mantem DTR ativo (como o Tank-OS classico exigia). O
`self-test` valida o cliente contra um aparelho simulado que espelha
a especificacao -- valida o host, nao o firmware C; este ultimo foi
conferido compilando limpo, sem simbolos indefinidos fora do esperado
e agora linkando num ELF so; so exercitara de verdade depois do
empacotamento JLFS/ENC e da gravacao autorizada, com backup antes.

## Seguranca

Nenhum script grava nada na pedaleira. Quando a gravacao existir, ela sera uma
etapa separada, com backup integral da unidade antes de qualquer escrita.

## Proximo passo

Empacotar o `app.bin` cru em JLFS/ENC (padrao das referencias) e so
entao, com backup integral e aprovacao explicita de gravacao, testar o
firmware na pedaleira. Depois: audio e display.
