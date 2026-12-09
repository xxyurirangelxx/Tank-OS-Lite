#include "uboot.h"
#include "ac791n.h"

_Noreturn void tankos_enter_uboot(void) {
    /* 16 bytes: "usb_update_mode" + NUL, em 0x01C7FD80. A mask ROM
     * reconhece o marcador no reset seguinte e expoe o disco UBOOT;
     * nao saltar direto para endereco de ROM. */
    static const char marker[] = "usb_update_mode";
    volatile uint8_t *dst = (volatile uint8_t *)(uintptr_t)JL_UBOOT_MARKER_ADDR;
    for (uint32_t i = 0; i < sizeof(marker) - 1u; i++) {
        dst[i] = (uint8_t)marker[i];
    }
    dst[sizeof(marker) - 1u] = 0;

    pi32_csync();
    REG32(JL_PWR_CON) |= JL_PWR_RESET;

    /* O reset deve ocorrer; se nao ocorrer, nao seguir o boot. */
    for (;;) {
    }
}
