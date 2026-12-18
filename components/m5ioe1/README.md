# Local `m5ioe1` ESPHome Component

Patched version of M5Stack's `m5ioe1` external component with fixes discovered while bringing up the **M5Stack CoreP4X** (firmware rev 87, UID `0x2326` / `8998`).

## Fixes Over Upstream

- **Cold-boot backlight blank (`DRV=0x3FFF` open-drain default)**: On cold power-on, M5IOE1 resets every pin to open-drain (`REG_GPIO_DRV = 0x3FFF`). When `reset: false` is used, `config_pwm_channel_()` now explicitly configures the corresponding PWM pin (`PWM_1..4` -> pins `8, 7, 10, 9`, e.g. `IO9` LCD backlight) as push-pull output (`MODE=1`, `DRV=0`, `PU=0`, `PD=0`) before enabling PWM.
- **Register write order & I2C settle delays**: `write_gpio_modes_()` writes `PU -> PD -> DRV -> MODE` (matching official `m5stack/M5IOE1`) with `500 µs` delays after GPIO register writes so the PY32 MCU latches each register reliably.
- **Full state readback when `reset: false`**: `setup()` reads `PU`, `PD`, and `DRV` in addition to `MODE` and `OUT` so existing pin states are preserved instead of overwritten with zeros.
- **Interrupt polarity register address fix**: Fixed `REG_GPIO_IP_L` / `REG_GPIO_IP_H` from `0x10`/`0x11` to `0x0F`/`0x10`.
- **Pull-bit hygiene**: `pin_mode()` and `boot_high_pins_` clear conflicting `pull_up_mask_` / `pull_down_mask_` bits when switching to output, input, pull-up, or pull-down mode.
- **ADC sampling fix**: `read_adc_()` sets `M5IOE1_ADC_START` (bit 6), polls `BUSY` (bit 7), reads `REG_ADC_D_L`, and clears `REG_ADC_CTRL` to `0x00`.
- **`boot_high_pins` option**: Drives critical power rails and reset releases HIGH in push-pull output mode early during `setup()` (at `BUS - 2.0f`) followed by a `100 ms` settle delay — e.g. `IO5` (`PYB_GROVE_PWR_EN`) so Port.A Grove 5V comes up cleanly on cold boot.

## Usage Note

M5IOE1 boots in **100 kHz** I2C mode (and this driver writes `REG_I2C_CFG = 0x00` to disable I2C auto-sleep and stay at 100 kHz). Keep the parent I2C bus at `100kHz` unless you add the 100 kHz → 400 kHz switch handshake.
