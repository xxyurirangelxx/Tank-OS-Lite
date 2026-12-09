/* TankOS-lite application image — adaptado do ld/tank-mini-app.ld do
 * TankOS-organizado (mesmas regioes e stack tops do V011).
 *
 * XIP = app.bin offset 0 + 0x02000120 (ponto de entrada do SPL).
 * SCRATCH eh a janela de RAM comprovada na unidade (104 KiB entre a
 * area de dados da aplicacao e o bloco DMA que o firmware original
 * usa). DMA/STATUS/NOINIT ficam reservados para uso futuro. */
ENTRY(_start)

MEMORY
{
    XIP     (rx)  : ORIGIN = 0x02000120, LENGTH = 0x40000
    SCRATCH (rw)  : ORIGIN = 0x01c08000, LENGTH = 0x1a000
    DMA     (rw)  : ORIGIN = 0x01c22000, LENGTH = 0x800
    STATUS  (rw)  : ORIGIN = 0x01c22800, LENGTH = 0x100
    NOINIT  (rw)  : ORIGIN = 0x01c22900, LENGTH = 0x200
}

_ustack_top = 0x01c255c8;
_sstack_top = 0x01c265c8;

SECTIONS
{
    .text : {
        KEEP(*(.text.crt0))
        *(.text .text.*)
        *(.rodata .rodata.*)
        . = ALIGN(4);
    } > XIP

    .data : {
        . = ALIGN(4);
        _data_start = .;
        *(.data .data.*)
        *(.sdata .sdata.*)
        . = ALIGN(4);
        _data_end = .;
    } > SCRATCH AT > XIP
    _data_load = LOADADDR(.data);

    .bss (NOLOAD) : {
        . = ALIGN(4);
        _bss_start = .;
        *(.bss .bss.*)
        *(.sbss .sbss.*)
        *(COMMON)
        . = ALIGN(4);
        _bss_end = .;
    } > SCRATCH

    .dma (NOLOAD) : { KEEP(*(.dma .dma.*)) } > DMA
    .status (NOLOAD) : { KEEP(*(.status .status.*)) } > STATUS
    .noinit (NOLOAD) : { KEEP(*(.noinit .noinit.*)) } > NOINIT

    /DISCARD/ : { *(.comment) *(.note*) }
}

ASSERT(_start == ORIGIN(XIP), "unexpected Tank Mini application entry")
ASSERT(_data_load != _data_start, "application data load address must be in XIP")
