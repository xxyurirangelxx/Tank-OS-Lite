#include "footswitch.h"
#include "uboot.h"
#include "usbproto.h"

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

    tankos_proto_init();

    /* Proximos passos (ainda nao implementados): clocks/DMA de audio,
     * display+LEDs, driver USB CDC-ACM, DSP. Por ora, boot normal nao
     * faz nada: o watchdog deixado ligado pela ROM nao eh alimentado
     * aqui. Quando o driver CDC existir, o pump sera: byte recebido ->
     * tankos_proto_feed() -> enviar a resposta -> se
     * tankos_proto_boot_requested(), tankos_enter_uboot(). */
    for (;;) {
    }
}
