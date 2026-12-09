# AGENTS.md — instrucoes para agentes neste repositorio

## Projeto

Firmware customizado em **C** para a pedaleira **M-VAVE Tank Mini**
(JieLi AC791N/WL82, nucleo **Pi32v2**).

**Status atual: somente o ambiente de build.** Nao ha firmware ainda
('src/probe.c' e apenas um teste de compilacao) e nada aqui gera uma imagem
gravavel na pedaleira.

- Build simples, um script so: 'python build.py' (compila 'src/*.c' -> 'build/*.o'),
  'python build.py check' (diagnostico + compila), 'python build.py clean' (apaga 'build/').
- Toolchain LLVM Pi32v2 23.1.5-5 fica em '.toolchain/' (local, gitignored):
  'clang --target=pi32v2 -mcpu=r3 -ffreestanding -nostdlib -std=c11 -Wall -Wextra -Werror'.
  O 'build.py' tambem aceita a variavel 'PI32V2_CLANG'.
- Estrutura: 'build.py' e 'src/' na raiz; 'build/' e saida gerada (gitignored);
  '.toolchain/' e local (gitignored). Manter isso simples: sem CMake/Ninja ou
  ferramentas extras salvo necessidade justificada e avisada ao mantenedor.

## Comunicacao durante o trabalho (obrigatorio)

Durante o trabalho, **regularmente** (fora do thinking), envie updates **CURTOS**, com quebra de linhas 
ao mantenedor cobrindo os quatro pontos:

1. **o que foi feito** ate aquele momento;
2. **o motivo** (a decisao / o problema que motivou aquilo);
3. **situacao atual** (o que esta funcionando, o que esta travado/pendente);
4. **proxima etapa** que pretende tomar.

Nao fique longos periodos em silencio em tarefas longas: atualize sempre que concluir cada etapa, caso julgar necessário e importante para o usuário.

## Git e GitHub

- Este repositorio e **publico no GitHub**. Use livremente tudo do git/git
  remoto que achar necessario para a tarefa: 'status', 'log', 'diff', branches,
  'fetch', 'remote -v', consulta ao historico/remoto etc. Nao precisa pedir
  permissao para essas consultas/operacoes locais de leitura.
- **Push: nunca sem perguntar.** Ao concluir cada feature/etapa **COMPLETA**,
  relatorie o resultado e **pergunte explicitamente se o mantenedor quer push**;
  so faca push apos resposta afirmativa. Um push feito nao autoriza o proximo.
- Nunca force-push, reescreva historico publicado nem apague branches remotas
  sem aprovacao explicita para aquela operacao.
- Nunca versione '.toolchain/', 'build/', artefatos ('.o'/'.elf'/'.bin'),
  dumps/backups da unidade ou qualquer dado privado dela.

## Seguranca (hardware)

- Nenhum agente grava nada na pedaleira sem aprovacao explicita do mantenedor
  para aquela operacao especifica.
- Uma futura etapa de gravacao exige backup integral da unidade antes de
  qualquer escrita; escrita restrita a regiao de aplicacao da flash
  ('[0x004000, 0x095000)'), preservando bootloader, VM, BTIF, USR e a area de
  chave/MAC. Se algo divergir do esperado, parar e reportar em vez de insistir.
