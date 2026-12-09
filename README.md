# TankOS-lite

Firmware customizado em C para a pedaleira **M-VAVE Tank Mini**
(JieLi AC791N/WL82, nucleo Pi32v2).

**Status: inicio do firmware.** Ha um `main` inicial com o mecanismo de
escape de boot por footswitch (ver abaixo), mas ainda sem startup/linker e
sem imagem gravavel -- o build so compila `src/*.c` para objetos (`.o`)
para provar que a toolchain funciona.

```text
TankOS-lite/
  README.md          este arquivo
  build.py             unico script de build (check / build / clean)
  src/main.c           ponto de entrada + escape de boot (item 1)
  src/footswitch.{c,h} leitura dos footswitches (PA0/PA3/PA10)
  src/uboot.{c,h}      entrada no UBOOT1.00 da mask ROM
  src/usbproto.{c,h}   protocolo de comando USB CDC-ACM v1 (lado firmware)
  src/ac791n.h         registradores MMIO usados (GPIO A, power)
  tankos_link.py       cliente host do protocolo (lado computador)
  .toolchain/        toolchain Pi32v2 local (gitignored)
  build/             objetos gerados (gitignored)
```

## Uso

```powershell
python build.py check   # versao do clang + compila src/*.c
python build.py         # compila src/*.c -> build/*.o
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
- Sem startup/linker/imagem ainda: nada aqui e gravavel na pedaleira.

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

O lado do firmware (`src/usbproto.{c,h}`) e independente do transporte:
o driver CDC-ACM ainda nao existe, entao o nucleo nao recebe bytes de
lugar nenhum. Quando o driver existir, o pump em `main()` sera:
byte -> `tankos_proto_feed()` -> enviar a resposta -> se
`tankos_proto_boot_requested()`, entrar no uboot. `STATUS.uptime_ms`
vem de um gancho fraco (0 ate o timer existir).

O lado do computador e `tankos_link.py` (raiz, requer pyserial):

```powershell
python tankos_link.py list
python tankos_link.py --port COM5 ping
python tankos_link.py --port COM5 status
python tankos_link.py --port COM5 echo "ola pedaleira"
python tankos_link.py --port COM5 boot --yes   # exige --yes de proposito
python tankos_link.py self-test                # sem hardware
```

O cliente mantem DTR ativo (como o Tank-OS classico exigia). O
`self-test` valida o cliente contra um aparelho simulado que espelha
a especificacao -- valida o host, nao o firmware C; este ultimo foi
conferido compilando limpo e inspecionando simbolos/desmontagem do
objeto (sem referencias a libc), mas so exercitara de verdade com o
driver CDC + hardware.

## Seguranca

Nenhum script grava nada na pedaleira. Quando a gravacao existir, ela sera uma
etapa separada, com backup integral da unidade antes de qualquer escrita.

## Proximo passo

Escrever o startup (crt0 chamando `main()` mantendo o escape de boot como
primeira acao) e o linker script, depois o driver USB CDC-ACM (plugando
o pump no `usbproto`), audio e display. Qualquer gravacao continua sendo
etapa separada, com backup integral antes.
