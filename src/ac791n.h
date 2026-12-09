#ifndef AC791N_H
#define AC791N_H

#include <stdint.h>
#include <stddef.h>

/* Registradores MMIO do AC791N (WL82), CPU pi32v2. So o subconjunto
 * necessario ao escape de boot: GPIO A e o reset por software.
 * Enderecos de CPU (nao offsets de flash). */

#define REG32(addr) (*(volatile uint32_t *)(uintptr_t)(addr))
#define REG8(addr)  (*(volatile uint8_t *)(uintptr_t)(addr))

static inline void pi32_csync(void) {
    __asm__ volatile("csync" ::: "memory");
}

/* GPIO: portas A..H em 0x00050000 + 0x40*porta (A=0).
 * Offsets dentro da porta: +0x00 saida, +0x04 entrada, +0x08 direcao,
 * +0x0C habilita entrada digital, +0x10 pull-up, +0x14 pull-down.
 * ATENCAO (AC791N): direcao = 1 significa ENTRADA, 0 significa saida.
 * Inverter isso poe os footswitches como saida em nivel baixo e le
 * todos como pressionados — bug classico ja medido nesta plataforma. */
#define JL_GPIO_BASE(port) (0x00050000u + 0x40u * (uint32_t)(port))
#define JL_GPIO_OUT(port)  (JL_GPIO_BASE(port) + 0x00u)
#define JL_GPIO_IN(port)   (JL_GPIO_BASE(port) + 0x04u)
#define JL_GPIO_DIR(port)  (JL_GPIO_BASE(port) + 0x08u)
#define JL_GPIO_IE(port)   (JL_GPIO_BASE(port) + 0x0Cu)
#define JL_GPIO_PU(port)   (JL_GPIO_BASE(port) + 0x10u)
#define JL_GPIO_PD(port)   (JL_GPIO_BASE(port) + 0x14u)

#define JL_GPIOA_BASE JL_GPIO_BASE(0)

/* Power control: bit 4 pede reset por software do nucleo.
 * Eh o reset usado pelo caminho "usb_update_mode" do SDK JieLi
 * (go_mask_usb_updata) para cair no UBOOT1.00 da mask ROM. */
#define JL_PWR_CON      0x00010000u
#define JL_PWR_RESET       (1u << 4)

/* Area retida de comunicacao ROM/bootloader/app. A mask ROM reconhece
 * o marcador "usb_update_mode\0" (16 bytes) neste endereco no reset e
 * entra no modo de download USB (WL82 UBOOT1.00, VID 4C4A PID 8057). */
#define JL_UBOOT_MARKER_ADDR 0x01C7FD80u

#endif /* AC791N_H */
