# TankOS-lite

Firmware customizado em C para a pedaleira **M-VAVE Tank Mini**
(JieLi AC791N/WL82, nucleo Pi32v2).

**Status: so o ambiente.** Nao ha firmware ainda (sem main/startup/linker) e
nada aqui gera imagem gravavel na pedaleira -- o build so compila o arquivo
de probe em `rebuild/src/` para provar que a toolchain funciona.

```text
TankOS-lite/
  README.md          este arquivo
  rebuild/
    build.py         unico script de build (check / build / clean)
    src/probe.c      teste de compilacao (nao e firmware)
  .toolchain/        toolchain Pi32v2 local (gitignored)
  build/             objetos gerados (gitignored)
```

## Uso

```powershell
python rebuild/build.py check   # versao do clang + compila a probe
python rebuild/build.py         # compila rebuild/src/*.c -> build/*.o
python rebuild/build.py clean   # apaga build/
```

Requer Python 3 e o clang Pi32v2 (LLVM 23.1.5-5, de
[jvitkauskas/pi32v2-llvm](https://github.com/jvitkauskas/pi32v2-llvm/releases/tag/pi32v2-23.1.5-5)).
O `build.py` procura o clang nesta ordem:

1. variavel de ambiente `PI32V2_CLANG` (caminho do clang.exe);
2. `.toolchain/pi32v2-llvm-23.1.5-5-windows-x64/bin/clang.exe` -- baixe o zip
   do release e extraia aqui;
3. copia local em `../TANK-OS ANTIGOS/tank-rig/.toolchain/` (se existir);
4. `clang` no PATH.

Compila como freestanding, sem libc:

```text
clang --target=pi32v2 -mcpu=r3 -ffreestanding -nostdlib -std=c11 -Wall -Wextra -Werror -c
```

## Seguranca

Nenhum script grava nada na pedaleira. Quando a gravacao existir, ela sera uma
etapa separada, com backup integral da unidade antes de qualquer escrita.

## Proximo passo

Escrever o firmware de verdade em `rebuild/src/` (main + startup + linker
script), quando for comecar.
