#ifndef USB_CDC_H
#define USB_CDC_H

#include <stdbool.h>
#include <stdint.h>
#include <stddef.h>

/* Driver USB do TankOS-lite: dispositivo CDC-ACM (serial virtual) sobre
 * uma copia vendorizada do driver USB do felucca-bsp (MPL-2.0, ver
 * src/felucca/), o mesmo caminho validado na Tank Mini pelo Tank-OS
 * antigo. O driver tambem expoe a interface USB-MIDI de fabrica e
 * reconhece o SysEx de uboot (F0 22 24 35 7D F7).
 *
 * VID 0x3654 PID 0x0002, como no Tank-OS anterior. Interrupts ficam
 * desligados: tudo eh polling a partir do loop principal.
 *
 * Fluxo: init -> service() em loop -> getc() alimenta o protocolo ->
 * write() devolve a resposta -> flush() antes de sair para o uboot. */

void tankos_usb_init(void);

/* Retry de enumeracao + poll do SIE + feed do watchdog. Chamar a cada
 * volta do loop principal; barato quando nada chega. */
void tankos_usb_service(void);

/* Le 1 byte recebido do host (ring CDC IN). 0 se nada chegou. */
bool tankos_usb_getc(uint8_t *byte);

/* Enqueue de saida (ring CDC OUT). 0 enquanto o host nao abriu a porta
 * (sem DTR) ou o ring estiver cheio. */
bool tankos_usb_putc(uint8_t byte);

/* Escreve a resposta inteira (sem terminador) ou nada: nunca deixa um
 * frame truncado no stream. */
bool tankos_usb_write_frame(const uint8_t *data, size_t length);

/* Empurra os bytes enfileirados para o host. Chamar antes do uboot. */
void tankos_usb_flush(void);

/* Desanexa do barramento (antes de entrar no uboot). */
void tankos_usb_detach(void);

/* 1 uma vez depois que o SysEx de uboot de fabrica foi recebido. */
bool tankos_usb_uboot_requested(void);

/* 1 uma vez quando a sessao USB muda (reset, config, suspende ou o
 * host fecha a porta): o chamador deve reiniciar o parser de protocolo. */
bool tankos_usb_session_changed(void);

#endif /* USB_CDC_H */
