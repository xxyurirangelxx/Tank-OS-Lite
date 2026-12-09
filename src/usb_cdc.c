/* Wrapper sobre o driver USB do felucca-bsp (MPL-2.0). Adaptado do
 * padrao tk_usb do TankOS-organizado: o driver mantem endpoints e rings
 * privados na unidade de traducao, por isso eh incluido aqui e exposto
 * por uma interface estreita. Copias vendorizadas em src/felucca/ (nao
 * editar: sao do upstream, com os avisos de copyright originais). */

#include "usb_cdc.h"

#define FELUCCA_CDC 1
#define FELUCCA_UAC 0
#define FELUCCA_OTA 0
#define FELUCCA_USB_VID 0x3654u
#define FELUCCA_USB_PID 0x0002u
#define FELUCCA_USB_MANUFACTURER "TankOS-lite"
#define FELUCCA_USB_PRODUCT "Tank Mini"
#define FELUCCA_USB_CDC_IF_STR 0

#define RING_PUBLISH() __asm__ volatile("" ::: "memory")

#pragma clang diagnostic push
#pragma clang diagnostic ignored "-Wmissing-field-initializers"
#pragma clang diagnostic ignored "-Wunused-function"
#include "felucca/fm1_time.h"
#include "felucca/fm1_sys.h"
#include "felucca/libc.c"
#include "felucca/usb.c"
#pragma clang diagnostic pop

/* Sobrescreve o gancho fraco do usbproto: TIMER4 a 24 MHz. */
uint32_t tankos_proto_uptime_ms(void) {
    return fm1_ticks() / 24000u;
}

static uint32_t s_last_resets;

void tankos_usb_init(void) {
    fm1_time_init();
    fm1_wdt_arm(0x0D);
    usb_start();
    s_last_resets = usb.resets;
}

void tankos_usb_service(void) {
    fm1_wdt_feed();
    usb_retry(fm1_ticks() / 24000u);
    usb_poll();
}

bool tankos_usb_getc(uint8_t *byte) {
    if (ci_r == ci_w) {
        return false;
    }
    *byte = cdc_in[ci_r % CI_N];
    ci_r++;
    return true;
}

bool tankos_usb_putc(uint8_t byte) {
    if (!cdc.dtr || CO_N - (co_w - co_r) == 0) {
        return false;
    }
    cdc_out[co_w % CO_N] = byte;
    RING_PUBLISH();
    co_w++;
    return true;
}

bool tankos_usb_write_frame(const uint8_t *data, size_t length) {
    if (!cdc.dtr || length == 0 || CO_N - (co_w - co_r) < length) {
        return false;
    }
    for (size_t i = 0; i < length; i++) {
        cdc_out[(co_w + i) % CO_N] = data[i];
    }
    RING_PUBLISH();
    co_w += (uint32_t)length;
    return true;
}

void tankos_usb_flush(void) {
    for (uint32_t i = 0; i < 512u && co_r != co_w; i++) {
        usb_poll();
    }
}

void tankos_usb_detach(void) {
    usb_detach();
}

bool tankos_usb_uboot_requested(void) {
    if (!usb.uboot_req) {
        return false;
    }
    usb.uboot_req = 0;
    return true;
}

bool tankos_usb_session_changed(void) {
    if (s_last_resets == usb.resets && usb.config && !usb.suspended && cdc.dtr) {
        return false;
    }
    s_last_resets = usb.resets;
    return true;
}
