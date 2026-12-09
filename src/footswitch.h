#ifndef FOOTSWITCH_H
#define FOOTSWITCH_H

#include <stdbool.h>

/* Footswitches da Tank Mini (medidos em hardware, sonda em RAM):
 *   esquerdo  PA10, ativo em nivel baixo (0 = pressionado)
 *   meio      PA0,  ativo em nivel baixo
 *   direito   PA3,  ativo em nivel baixo
 * Repouso: pull-up interno, pino em 1. */

/* Configura PA0/PA3/PA10 como entrada digital com pull-up.
 * Chamado no inicio do boot, antes de qualquer outro periferico;
 * so mexe nestes 3 pinos (PA4..PA9 sao o audio ALNK0, PC10 o WS2812). */
void tankos_footswitch_early_init(void);

/* 1 se qualquer footswitch estiver pressionado. Chamar apos
 * tankos_footswitch_early_init(). */
bool tankos_any_footswitch_pressed(void);

#endif /* FOOTSWITCH_H */
