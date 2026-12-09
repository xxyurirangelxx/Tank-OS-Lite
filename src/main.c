#include "footswitch.h"
#include "uboot.h"
#include "usbproto.h"
#include "usb_cdc.h"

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
    tankos_usb_init();

    /* Pump USB CDC <-> protocolo: byte do host -> tankos_proto_feed()
     * -> resposta ao host. BOOT so entra no uboot depois que a
     * resposta "BOOT ok" sai do ring (flush), e o SysEx de uboot de
     * fabrica tambem cai aqui. Nada disso roda se o escape por
     * footswitch disparou acima — ele continua sendo a 1a saida. */
    {
        char resp[TANKOS_PROTO_MAX_RESP + 1u];
        for (;;) {
            uint8_t byte;
            tankos_usb_service();
            if (tankos_usb_uboot_requested()) {
                tankos_usb_detach();
                tankos_enter_uboot();
            }
            if (tankos_usb_session_changed()) {
                tankos_proto_init();
            }
            while (tankos_usb_getc(&byte)) {
                size_t n = tankos_proto_feed(byte, resp, sizeof(resp));
                if (n > 0) {
                    tankos_usb_write_frame((const uint8_t *)resp, n);
                    tankos_usb_putc((uint8_t)'\n');
                }
                if (tankos_proto_boot_requested()) {
                    tankos_usb_flush();
                    tankos_usb_detach();
                    tankos_enter_uboot();
                }
            }
        }
    }
}
