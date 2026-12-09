/* TankOS-lite startup (crt0) — padrao do tk_crt0.S do TankOS-organizado.
 * O SPL espera o prologo goto/rts de 2 bytes em 0x02000120. Interrupts
 * ficam desligados: nosso firmware eh todo polling. Copia .data do XIP
 * para a RAM, zera .bss e chama main(). Nenhum periferico eh tocado
 * aqui: o escape por footswitch continua sendo a primeira acao do
 * main(), antes de timer, watchdog ou USB. */
    .section .text.crt0,"ax",@progbits
    .globl _start
_start:
    goto 1f
    rts
1:  cli
    sp = _ustack_top
    ssp = _sstack_top
    r1 = _data_load
    r2 = _data_start
    r3 = _data_end
2:  if (r2 >= r3) goto 3f
    r0 = [r1+0]
    [r2+0] = r0
    r1 = r1 + 4
    r2 = r2 + 4
    goto 2b
3:  r2 = _bss_start
    r3 = _bss_end
    r0 = 0
4:  if (r2 >= r3) goto 5f
    [r2+0] = r0
    r2 = r2 + 4
    goto 4b
5:  call main
    goto .
