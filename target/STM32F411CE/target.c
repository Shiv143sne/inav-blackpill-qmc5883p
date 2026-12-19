/*
 * STM32F411CEU6 BlackPill timer & pin mapping for INAV 6.1.1
 * Matches existing quadcopter wiring:
 *   PA3  = PPM IN (from Arduino Nano)
 *   PB4  = M1 (Rear Right)
 *   PB5  = M2 (Front Right)
 *   PB6  = M3 (Rear Left)
 *   PB7  = M4 (Front Left)
 */

#include <stdbool.h>
#include <stdint.h>

#include "platform.h"

#include "drivers/bus.h"
#include "drivers/io.h"
#include "drivers/pwm_mapping.h"
#include "drivers/timer.h"

timerHardware_t timerHardware[] = {
    DEF_TIM(TIM9, CH2, PA3,  TIM_USE_PPM,                         0, 0), // PPM IN
    DEF_TIM(TIM3, CH1, PB4,  TIM_USE_MC_MOTOR | TIM_USE_FW_MOTOR, 0, 0), // S1 / Motor 1
    DEF_TIM(TIM3, CH2, PB5,  TIM_USE_MC_MOTOR | TIM_USE_FW_MOTOR, 0, 0), // S2 / Motor 2
    DEF_TIM(TIM4, CH1, PB6,  TIM_USE_MC_MOTOR | TIM_USE_FW_SERVO, 0, 0), // S3 / Motor 3
    DEF_TIM(TIM4, CH2, PB7,  TIM_USE_MC_MOTOR | TIM_USE_FW_SERVO, 0, 0), // S4 / Motor 4
    DEF_TIM(TIM2, CH1, PA5,  TIM_USE_MC_MOTOR | TIM_USE_MC_SERVO, 0, 0), // S5
    DEF_TIM(TIM2, CH3, PB10, TIM_USE_MC_MOTOR | TIM_USE_MC_SERVO, 0, 0), // S6
    DEF_TIM(TIM5, CH1, PA0,  TIM_USE_MC_SERVO | TIM_USE_FW_SERVO, 0, 0), // S7
    DEF_TIM(TIM5, CH2, PA1,  TIM_USE_MC_SERVO | TIM_USE_FW_SERVO, 0, 0), // S8
};

const int timerHardwareCount = sizeof(timerHardware) / sizeof(timerHardware[0]);
