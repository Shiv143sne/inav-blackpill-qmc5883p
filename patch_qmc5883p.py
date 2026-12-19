#!/usr/bin/env python3
"""
Patches INAV 6.1.1's QMC5883L compass driver to support QMC5883P (I2C 0x2C),
and adds 25 MHz HSE (PLL_M = 25) support for STM32F411CE BlackPill.

No INAV Configurator changes required:
  - Select "QMC5883" or "AUTO" in Configurator 6.1.0 (or CLI: set mag_hardware = QMC5883)
  - Detects QMC5883P at 0x2C by reading Chip ID register 0x00 == 0x80
"""

import re
import sys
from pathlib import Path

QMC5883P_DRIVER_C = r'''/*
 * QMC5883P (I2C 0x2C) driver patched into INAV 6.1.1 compass_qmc5883l.c
 *
 * Register Map (QST QMC5883P Datasheet):
 *   0x00      : Chip ID (expected 0x80)
 *   0x01-0x06 : Data Output X_L, X_H, Y_L, Y_H, Z_L, Z_H (signed 16-bit LE)
 *   0x09      : Status (bit 0 = DRDY, bit 1 = OVFL)
 *   0x0A      : Control 1 (Mode, ODR, OSR1, OSR2) -> 0xCF = Continuous, 200Hz, OSR=8
 *   0x0B      : Control 2 (Soft Reset 0x80, Range +-8G + Set/Reset ON = 0x08)
 *   0x29      : Axis Sign / Config -> 0x06
 */

#include <stdbool.h>
#include <stdint.h>

#include "platform.h"

#ifdef USE_MAG_QMC5883

#include "build/debug.h"

#include "common/axis.h"
#include "common/maths.h"
#include "common/utils.h"

#include "drivers/bus.h"
#include "drivers/compass/compass.h"
#include "drivers/compass/compass_qmc5883l.h"
#include "drivers/time.h"

#define QMC5883P_REG_ID             0x00
#define QMC5883P_CHIP_ID            0x80

#define QMC5883P_REG_DATA_OUTPUT_X  0x01
#define QMC5883P_REG_STATUS         0x09
#define QMC5883P_STATUS_DRDY        0x01

#define QMC5883P_REG_CTRL1          0x0A
#define QMC5883P_REG_CTRL2          0x0B
#define QMC5883P_REG_SIGN           0x29

#define QMC5883P_CTRL2_SOFT_RESET   0x80
#define QMC5883P_CTRL2_RNG_8G       0x08  // +-8 Gauss, Set/Reset ON
#define QMC5883P_CTRL1_CONT_200HZ   0xCF  // Continuous, 200Hz ODR, OSR1=8, OSR2=8
#define QMC5883P_SIGN_DEFAULT       0x06

static bool qmc5883Init(magDev_t *mag)
{
    bool ack = true;

    // Soft reset
    busWrite(mag->busDev, QMC5883P_REG_CTRL2, QMC5883P_CTRL2_SOFT_RESET);
    delay(50);

    // Axis sign config
    ack = ack && busWrite(mag->busDev, QMC5883P_REG_SIGN, QMC5883P_SIGN_DEFAULT);
    // Range +-8G, Set/Reset enabled
    ack = ack && busWrite(mag->busDev, QMC5883P_REG_CTRL2, QMC5883P_CTRL2_RNG_8G);
    // Continuous measurement mode at 200Hz
    ack = ack && busWrite(mag->busDev, QMC5883P_REG_CTRL1, QMC5883P_CTRL1_CONT_200HZ);
    delay(10);

    return ack;
}

static bool qmc5883Read(magDev_t *mag)
{
    uint8_t status = 0;
    uint8_t buf[6];

    mag->magADCRaw[X] = 0;
    mag->magADCRaw[Y] = 0;
    mag->magADCRaw[Z] = 0;

    bool ack = busRead(mag->busDev, QMC5883P_REG_STATUS, &status);
    if (!ack || (status & QMC5883P_STATUS_DRDY) == 0) {
        return false;
    }

    ack = busReadBuf(mag->busDev, QMC5883P_REG_DATA_OUTPUT_X, buf, 6);
    if (!ack) {
        return false;
    }

    mag->magADCRaw[X] = (int16_t)((buf[1] << 8) | buf[0]);
    mag->magADCRaw[Y] = (int16_t)((buf[3] << 8) | buf[2]);
    mag->magADCRaw[Z] = (int16_t)((buf[5] << 8) | buf[4]);

    return true;
}

static bool deviceDetect(busDevice_t *busDev)
{
    for (int retryCount = 0; retryCount < 5; retryCount++) {
        delay(10);
        uint8_t sig = 0;
        bool ack = busRead(busDev, QMC5883P_REG_ID, &sig);
        if (ack && sig == QMC5883P_CHIP_ID) {
            return true;
        }
    }
    return false;
}

bool qmc5883Detect(magDev_t *mag)
{
    mag->busDev = busDeviceInit(BUSTYPE_I2C, DEVHW_QMC5883, mag->magSensorToUse, OWNER_COMPASS);
    if (mag->busDev == NULL) {
        return false;
    }

    if (!deviceDetect(mag->busDev)) {
        busDeviceDeInit(mag->busDev);
        return false;
    }

    mag->init = qmc5883Init;
    mag->read = qmc5883Read;

    return true;
}

#endif
'''

def patch_i2c_address(inav_dir: Path) -> int:
    """Change QMC5883 I2C address from 0x0D to 0x2C wherever DEVHW_QMC5883 is registered."""
    changed = 0
    for path in (inav_dir / "src" / "main").rglob("*.[ch]"):
        text = path.read_text(encoding="utf-8", errors="ignore")
        if "QMC5883" not in text:
            continue

        new_text = text
        lines = new_text.splitlines(keepends=True)
        modified_file = False
        for i, line in enumerate(lines):
            if "DEVHW_QMC5883" in line or "QMC5883L_MAG_I2C_ADDRESS" in line or "QMC5883_MAG_I2C_ADDRESS" in line:
                updated = re.sub(r"0x0[dD]\b", "0x2C", line)
                if updated != line:
                    print(f"[PATCH] {path.relative_to(inav_dir)}:{i+1}: {line.strip()} -> {updated.strip()}")
                    lines[i] = updated
                    changed += 1
                    modified_file = True
                else:
                    for j in range(1, 5):
                        if i + j < len(lines) and re.search(r"0x0[dD]\b", lines[i + j]) and "DEVHW_" not in lines[i + j]:
                            old_l = lines[i + j]
                            new_l = re.sub(r"0x0[dD]\b", "0x2C", old_l, count=1)
                            print(f"[PATCH] {path.relative_to(inav_dir)}:{i+j+1}: {old_l.strip()} -> {new_l.strip()}")
                            lines[i + j] = new_l
                            changed += 1
                            modified_file = True
                            break

        if modified_file:
            path.write_text("".join(lines), encoding="utf-8")

    return changed

def patch_hse_25mhz(inav_dir: Path) -> bool:
    """Add HSE_VALUE == 25000000 (PLL_M = 25) support to system_stm32f4xx.c for BlackPill."""
    sys_c = inav_dir / "src" / "main" / "target" / "system_stm32f4xx.c"
    if not sys_c.exists():
        print(f"[WARN] Not found: {sys_c}")
        return False

    text = sys_c.read_text(encoding="utf-8", errors="ignore")
    pattern = re.compile(r"([ \t]*#else[^\n]*\n[ \t]*#error\s+Invalid\s+HSE_VALUE)")
    replacement = (
        "#elif (HSE_VALUE == 25000000)\n"
        "        #define PLL_M 25\n"
        "\\1"
    )
    new_text, count = pattern.subn(replacement, text)
    if count == 0:
        print("[ERROR] Could not find '#error Invalid HSE_VALUE' in system_stm32f4xx.c!")
        return False

    sys_c.write_text(new_text, encoding="utf-8")
    print(f"[PATCH] Added 25 MHz HSE (PLL_M = 25) in {sys_c.relative_to(inav_dir)} ({count} block(s))")
    return True

def main():
    if len(sys.argv) != 2:
        print("Usage: python3 patch_qmc5883p.py <path-to-inav-source>")
        sys.exit(1)

    inav_dir = Path(sys.argv[1]).resolve()
    driver_path = inav_dir / "src" / "main" / "drivers" / "compass" / "compass_qmc5883l.c"
    if not driver_path.exists():
        print(f"[ERROR] Not found: {driver_path}")
        sys.exit(1)

    # 0. Add 25 MHz HSE crystal support for STM32F411 BlackPill
    if not patch_hse_25mhz(inav_dir):
        sys.exit(1)

    # 1. Patch I2C address 0x0D -> 0x2C first
    addr_changes = patch_i2c_address(inav_dir)
    if addr_changes == 0:
        print("[ERROR] Could not locate QMC5883 0x0D address definition to patch to 0x2C!")
        sys.exit(1)

    # 2. Replace compass_qmc5883l.c with QMC5883P driver
    orig = driver_path.read_text(encoding="utf-8")
    driver_code = QMC5883P_DRIVER_C
    if "BUSTYPE_ANY" in orig and "BUSTYPE_I2C" not in orig:
        driver_code = driver_code.replace("BUSTYPE_I2C", "BUSTYPE_ANY")
    m = re.search(r"bool\s+(qmc5883l?Detect)\s*\(", orig)
    if m and m.group(1) != "qmc5883Detect":
        driver_code = driver_code.replace("qmc5883Detect", m.group(1))
        print(f"[PATCH] Matched detect function name: {m.group(1)}")

    if "magSensorToUse" not in orig:
        print("[WARN] 'magSensorToUse' not found in original driver; preserving original busDeviceInit line.")
        orig_init = re.search(r"mag->busDev\s*=\s*busDeviceInit\([^;]+;", orig)
        if orig_init:
            driver_code = re.sub(
                r"mag->busDev\s*=\s*busDeviceInit\([^;]+;",
                orig_init.group(0),
                driver_code,
            )

    driver_path.write_text(driver_code, encoding="utf-8")
    print(f"[PATCH] Wrote QMC5883P driver to {driver_path.relative_to(inav_dir)}")
    print(f"[OK] Done! Total I2C address patches: {addr_changes}")

if __name__ == "__main__":
    main()
