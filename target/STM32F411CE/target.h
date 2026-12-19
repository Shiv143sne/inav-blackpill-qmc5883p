/*
 * STM32F411CEU6 BlackPill target for INAV 6.1.1
 * Custom build with QMC5883P (0x2C) support patched into QMC5883 driver
 */

#pragma once

#define TARGET_BOARD_IDENTIFIER "F411CE"
#define USBD_PRODUCT_STRING     "STM32F411CE_QMC5883P"

// *************** LED & Beeper ***************
#define LED0                    PC13
#define BEEPER                  PC14
#define BEEPER_INVERTED

// *************** USB VCP ***************
#define USE_VCP

// *************** UARTs ***************
// Default BlackPill UART1 = PA9/PA10 (agar GPS PA15/PB3 par ho to yahan badlo)
#define USE_UART1
#define UART1_TX_PIN            PA9
#define UART1_RX_PIN            PA10

#define USE_UART2
#define UART2_TX_PIN            PA2
#define UART2_RX_PIN            PA3

#define USE_SOFTSERIAL1
#define SOFTSERIAL_1_TX_PIN     PA8
#define SOFTSERIAL_1_RX_PIN     PA8

#define SERIAL_PORT_COUNT       4   // VCP, UART1, UART2, SOFTSERIAL1

// *************** I2C1 (MPU6050 + BMP280 + QMC5883P) ***************
#define USE_I2C
#define USE_I2C_DEVICE_1
#define I2C1_SCL                PB8
#define I2C1_SDA                PB9
#define DEFAULT_I2C_BUS         BUS_I2C1

// *************** IMU: MPU6050 ***************
#define USE_IMU_MPU6050
#define MPU6050_I2C_BUS         DEFAULT_I2C_BUS
#define IMU_MPU6050_ALIGN       CW0_DEG

// *************** Barometer: BMP280 ***************
#define USE_BARO
#define BARO_I2C_BUS            DEFAULT_I2C_BUS
#define USE_BARO_BMP280

// *************** Magnetometer: QMC5883P (patched on 0x2C) ***************
#define USE_MAG
#define MAG_I2C_BUS             DEFAULT_I2C_BUS
#define USE_MAG_QMC5883
#define USE_MAG_HMC5883
#define USE_MAG_IST8310

// *************** ADC (VBAT) ***************
#define USE_ADC
#define ADC_INSTANCE            ADC1
#define ADC_CHANNEL_1_PIN       PA4
#define VBAT_ADC_CHANNEL        ADC_CHN_1

// *************** RX (Serial iBUS on UART2 RX / PA3) ***************
#define DEFAULT_RX_TYPE         RX_TYPE_SERIAL

// *************** Outputs ***************
#define MAX_PWM_OUTPUT_PORTS    8
#define USE_SERIAL_4WAY_BLHELI_INTERFACE

// *************** Features ***************
#define DEFAULT_FEATURES        (FEATURE_VBAT | FEATURE_GPS)

// *************** IO Port Masks ***************
#define TARGET_IO_PORTA         0xffff
#define TARGET_IO_PORTB         0xffff
#define TARGET_IO_PORTC         (BIT(13)|BIT(14)|BIT(15))
#define TARGET_IO_PORTD         (BIT(2))
