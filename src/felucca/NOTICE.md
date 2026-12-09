# Código vendorizado — felucca-bsp (MPL-2.0)

Os arquivos `.c`/`.h` desta pasta são cópias **sem alterações** do
driver USB do [felucca-bsp](https://github.com/hugelton/felucca-bsp)
(`chip/usb.c`, `chip/libc.c`, `chip/usb_host.c`, `chip/usb_host_desc.h`
e headers `fm1_cc.h`, `fm1_cpu1_stop.h`, `fm1_flash_access.h`,
`fm1_sys.h`, `fm1_time.h`, `fm1_usb.h`), distribuído sob a Mozilla
Public License 2.0 — texto completo em `LICENSE` nesta pasta.

São incluídos como unity-build por `src/usb_cdc.c`, que expõe uma
interface estreita (`tankos_usb_*`) sobre eles. Não editar estes
arquivos: atualizações devem vir de nova cópia do upstream.
