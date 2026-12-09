#ifndef USBPROTO_H
#define USBPROTO_H

#include <stdint.h>
#include <stddef.h>
#include <stdbool.h>

/* Protocolo TankOS-lite v1 sobre USB CDC-ACM (serial virtual).
 *
 * Formato: linhas de texto ASCII terminadas em '\n' (aceita '\r\n'),
 * 1 pedido -> 1 linha de resposta, sem '\n' no buffer de resposta.
 * Linha vazia eh ignorada (sem resposta). Comando eh case-insensitive.
 *
 *   PING              -> PONG
 *   VER               -> VER TankOS-lite fw=0.1.0 proto=1
 *   MODEL             -> MODEL Tank Mini (AC791N/WL82)
 *   HELP              -> HELP PING VER MODEL HELP STATUS ECHO BOOT
 *   STATUS            -> STATUS rx=<n> ok=<n> err=<n> uptime_ms=<n>
 *   ECHO <texto>      -> ECHO <texto>
 *   BOOT              -> BOOT ok   (e pede entrada no uboot, ver abaixo)
 *   desconhecido      -> ERR unknown_command
 *   argumento indevido-> ERR bad_args
 *   linha longa demais-> ERR line_too_long
 *
 * O nucleo eh independente do transporte: quem alimenta os bytes eh o
 * driver CDC (ainda inexistente). BOOT nao chama o uboot direto: marca
 * o pedido, e o chamador deve ENVIAR a resposta "BOOT ok" primeiro e
 * so entao entrar no uboot (tankos_proto_boot_requested()). */

#define TANKOS_PROTO_VERSION 1
#define TANKOS_FW_VERSION "0.1.0"

/* Maximo de bytes por linha (sem terminador) e por resposta (sem '\n'). */
#define TANKOS_PROTO_MAX_LINE 96u
#define TANKOS_PROTO_MAX_RESP 128u

void tankos_proto_init(void);

/* Alimenta 1 byte recebido. Quando uma linha completa chega, processa
 * e escreve a resposta (sem '\n', com NUL) em resp[0..cap) e retorna o
 * tamanho da resposta; retorna 0 se ainda nao ha linha completa ou se
 * a linha era vazia. */
size_t tankos_proto_feed(uint8_t byte, char *resp, size_t resp_cap);

/* 1 depois que um BOOT valido foi processado. O chamador deve enviar a
 * resposta antes de agir; limpar com tankos_proto_clear_boot_request(). */
bool tankos_proto_boot_requested(void);
void tankos_proto_clear_boot_request(void);

/* Gancho de tempo: o modulo de timer do firmware pode sobrescrever
 * (fraco por padrao, retorna 0). Usado pelo STATUS. */
uint32_t tankos_proto_uptime_ms(void);

#endif /* USBPROTO_H */
