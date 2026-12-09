#ifndef UBOOT_H
#define UBOOT_H

/* Entra no modo de download USB da mask ROM (WL82 UBOOT1.00):
 * grava o marcador "usb_update_mode\0" na RAM retida e pede reset
 * por software. Nao retorna. */
_Noreturn void tankos_enter_uboot(void);

#endif /* UBOOT_H */
