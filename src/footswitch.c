#include "footswitch.h"
#include "ac791n.h"

/* Mascara dos 3 footswitches na porta A: PA0 | PA3 | PA10. */
#define FOOTSWITCH_MASK_A ((1u << 0) | (1u << 3) | (1u << 10))

void tankos_footswitch_early_init(void) {
    /* Direcao 1 = entrada no AC791N (ver ac791n.h), pull-up ligado,
     * pull-down desligado, entrada digital habilitada. */
    REG32(JL_GPIO_DIR(0)) |= FOOTSWITCH_MASK_A;
    REG32(JL_GPIO_PU(0))  |= FOOTSWITCH_MASK_A;
    REG32(JL_GPIO_PD(0))  &= ~FOOTSWITCH_MASK_A;
    REG32(JL_GPIO_IE(0))  |= FOOTSWITCH_MASK_A;
}

bool tankos_any_footswitch_pressed(void) {
    /* Ativo baixo: pressionado quando o bit nao esta em 1.
     * Um unico sinal ja basta — quem segura o botao ao ligar mantem
     * o nivel estavel por muito mais que o transitório de mux. */
    uint32_t in = REG32(JL_GPIO_IN(0));
    return (in & FOOTSWITCH_MASK_A) != FOOTSWITCH_MASK_A;
}
