#include "footswitch.h"
#include "uboot.h"

/* TankOS-lite — inicio do firmware.
 *
 * Mecanismo de escape (item 1): segurar qualquer footswitch durante
 * a inicializacao entra no UBOOT1.00 instantaneamente. Por isso a
 * checagem e a PRIMEIRA coisa do boot, antes de display, audio, USB
 * ou qualquer periferico: se o firmware travar depois, o escape tem
 * que continuar alcancavel. Quando o startup (crt0) existir, esta
 * checagem deve continuar sendo a primeira acao apos a pilha estar
 * pronta — ler registrador nao depende de .data/.bss.
 *
 * Ambiente atual: build gera apenas objetos (.o), ainda sem
 * startup/linker/imagem gravavel. Ver README.md. */

int main(void) {
    tankos_footswitch_early_init();
    if (tankos_any_footswitch_pressed()) {
        tankos_enter_uboot();
    }

    /* Proximos passos (ainda nao implementados): clocks/DMA de audio,
     * display+LEDs, USB/BLE, DSP. Por ora, boot normal nao faz nada:
     * o watchdog deixado ligado pela ROM nao eh alimentado aqui. */
    for (;;) {
    }
}
