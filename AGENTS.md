# AGENTS.md — instruções para agentes neste repositório

## Projeto

Firmware customizado em C para a pedaleira **M-VAVE Tank Mini** (JieLi
AC791N/WL82, núcleo Pi32v2). Estado atual: firmware inicial, build e imagem
prontos. Nada aqui grava na pedaleira por iniciativa própria; nada foi testado
no hardware ainda.

- `python build.py` compila e gera `build/app.bin`.
- `python build.py check` mostra o compilador e confere o ELF.
- `python build.py clean` apaga `build/`.
- `src/` contém o firmware; `tools/` contém backup, empacotamento da imagem,
  gravação, restauração e cliente USB.
- Dependências de terceiros ficam dentro do projeto: `tools/third_party/` e
  `tools/jlfs/`. O compilador fica em `.toolchain/` (local).
- `build/`, `.toolchain/`, `backups/` e artefatos são locais e não versionados.

## Comunicação durante o trabalho (obrigatório)

Durante o trabalho, envie atualizações **curtas** ao mantenedor cobrindo:

1. o que foi feito até aquele momento;
2. o motivo da decisão ou do problema encontrado;
3. situação atual (o que funciona, o que está pendente);
4. próxima etapa pretendida.

Não fique longos períodos em silêncio em tarefas longas.

## Git e GitHub

- Este repositório é público no GitHub. Consultas locais ao git/remoto são
  livres (`status`, `log`, `diff`, `fetch`, `remote -v`, histórico etc.).
- **Push: nunca sem perguntar.** Ao concluir cada etapa completa, relate o
  resultado e pergunte explicitamente se o mantenedor quer push. Um push
  autorizado não autoriza o próximo.
- Nunca force-push, reescreva histórico publicado nem apague branches remotas
  sem aprovação explícita para aquela operação.

## Segurança (hardware)

- Nenhum agente grava nada na pedaleira sem aprovação explícita do mantenedor
  para aquela operação específica.
- Toda gravação exige backup integral da unidade antes de qualquer escrita.
- A escrita fica restrita à área de aplicação da flash; bootloader, VM, BTIF,
  USR e área de chave/MAC são preservados.
- Se algo divergir do esperado, parar e reportar em vez de insistir.
- Backups contêm dados privados da unidade e nunca são versionados.
