# Sensors & Peripherals (`board/module/`)

Reusable definitions for external Grove/HAT/M-BUS units, stack bases, onboard sensor chips, cameras, e-Paper/DSI display assemblies, and virtual `host-sdl` test feeds.

For I2S codecs, microphones, and Voice Assistant audio bases, see [`audio/README.md`](audio/README.md).

---

## Module Catalog

### M5Stack Grove Units

| File | Hardware / Chip | Interface | Default Bus / Pin Substitution |
| :--- | :--- | :--- | :--- |
| `unit_co2.yaml` | `SCD40` CO₂, Temp, Humidity | I2C (`0x62`) | `module.co2_i2c_bus: i2c_grove` |
| `unit_dlight.yaml` | `BH1750` Ambient Light (lux) | I2C (`0x23`) | `module.dlight_i2c_bus: i2c_grove` |
| `unit_env_iii.yaml` | `SHT30` + `QMP6988` Temp/Hum/Press | I2C | `module.env_i2c_bus: i2c_grove` |
| `unit_env_iv.yaml` | `BMP280` + `SHT40` Temp/Hum/Press | I2C | `module.env_i2c_bus: i2c_grove` |
| `unit_env_pro.yaml` | `BME688` (BSEC2 IAQ/eCO₂/VOC) | I2C (`0x77`) | `module.env_i2c_bus: i2c_grove` |
| `unit_hall.yaml` | `A3144E` Hall-effect sensor | GPIO | `module.hall_in_pin: ${pin.ext.gpio.grove.in}` |
| `unit_ir_remote.yaml` | IR Receiver + Transmitter | RMT GPIO | `ir_in_pin` / `ir_out_pin` (`pin.ext.gpio.grove.*`) |
| `unit_kmeteriso.yaml` | `MAX31855`/KMeterISO thermocouple | I2C (`0x66`) | `module.kmeteriso_i2c_bus: i2c_grove` |
| `unit_limit.yaml` | Mechanical limit switch | GPIO | `module.limit_in_pin: ${pin.ext.gpio.grove.in}` |
| `unit_mq5.yaml` | `MQ5` Combustible gas sensor | I2C | `module.mq5_i2c_bus: i2c_grove` |
| `unit_ncir.yaml` | `MLX90614` IR non-contact temp | I2C | `module.ncir_i2c_bus: i2c_grove` |
| `unit_oled.yaml` | `SH1107` 128×64 OLED display | I2C | `module.oled_i2c_bus: i2c_grove` |
| `unit_pdm.yaml` | PDM Microphone + sound level | I2S PDM | `pin.audio.*` |
| `unit_pir.yaml` | Passive IR motion sensor | GPIO | `module.pir_in_pin: ${pin.ext.gpio.grove.in}` |
| `unit_rf433r.yaml` / `unit_rf433t.yaml` | 433 MHz RF receiver / transmitter | RMT GPIO | `pin.ext.gpio.grove.{in,out}` |
| `unit_rgb3.yaml` / `unit_rgb15.yaml` | `SK6812` RGB LED strips (3 / 15 LEDs) | RMT GPIO | `module.rgb_in_pin: ${pin.ext.gpio.grove.out}` |
| `unit_tmos_pir.yaml` | `STHS34PF80` TMOS presence/motion | I2C (`0x5A`) | `module.tmos_i2c_bus: i2c_grove` |
| `unit_tof.yaml` / `unit_tof4m.yaml` | `VL53L0X` (2m) / `VL53L1X` (4m) ToF | I2C | `module.tof_i2c_bus: i2c_grove` |
| `unit_tvoc.yaml` | `SGP30` eCO₂ / TVOC | I2C (`0x58`) | `module.tvoc_i2c_bus: i2c_grove` |
| `unit_ultrasonic_i2c.yaml` | `RCWL-9620` Ultrasonic distance | I2C | `module.sonic_i2c_bus: i2c_grove` |

### M5Stack HATs, Bases & Stack Modules

| File | Hardware | Interface | Default Bus / Notes |
| :--- | :--- | :--- | :--- |
| `hat_dlight.yaml` | HAT DLight (`BH1750`) | I2C | `i2c_hat` |
| `hat_env_iii.yaml` | HAT ENV III (`SHT30` + `QMP6988`) | I2C | `i2c_hat` |
| `hat_pir.yaml` | HAT PIR motion sensor | GPIO | `module.pir_in_pin: ${pin.ext.gpio.hat.in}` |
| `base_btc.yaml` | M5Stack BTC Base (`SHT30`) | I2C | `module.base_btc_i2c_bus: i2c_mbus` |
| `base_m5go_bottom.yaml` | M5Go RGB LED Base (`SK6812`) | RMT | Bottom RGB bar |
| `module_air_quality.yaml` | `PMSA003` Particulate Matter (`PM1`/`2.5`/`10`) | UART | `module.air_quality_uart_bus: uart_mbus` |
| `module_cc1101_wmbus.yaml` | CC1101 Sub-GHz Water Meter (wM-Bus) | SPI + GDO0 | Uses `pin.ext.mbus.*` + `gui/pages/cc1101/wmbus.yaml` |
| `module_cc1101_packet.yaml` / `_async.yaml` | CC1101 433/868 MHz generic packet TX/RX | SPI + GDO0 | Includes `gui/pages/cc1101/{packet,async}.yaml` |
| `module_dual_kmeter.yaml` | Dual KMeterISO water-tank monitor | I2C | `module.kmeteriso_i2c_bus: i2c_mbus` + `gui/pages/dual_kmeter/page.yaml` |
| `module_faces_bottom3.yaml` | M5Stack Faces Bottom3 (`SK6812` 10-LED RGB + 600 mAh battery + Port.B/C) | RMT + M-BUS | `pin.faces.bottom3.light.rgb` (`mbus.p8` via S1) + `pin.faces.bottom3.int` (`mbus.p2`) |
| `module_faces_calculator3.yaml` | M5Stack Faces Calculator3 (`STM32G031G8U6` 5×4 keypad) | I2C (`0x08`) + IRQ | `module.faces.i2c_bus: ${module.internal.i2c_bus}`; pulls `module_faces_bottom3.yaml` + `gui/pages/${mode \| default("calculator")}/main.yaml` |

### Onboard Chips, Displays & Specialized Modules

| File | Purpose |
| :--- | :--- |
| `chip_imu_bmi270.yaml` / `chip_imu_bmm150.yaml` / `chip_imu_mpu6886.yaml` | IMU orientation, accel, gyro, and optional BMM150 magnetometer |
| `chip_rtc_bm8563.yaml`, `chip_temp_bme280.yaml`, `chip_as3u_mic_pdm.yaml` | Onboard BM8563 RTC, BME280, and AtomS3U PDM mic |
| `esp32_camera.yaml`, `mipi_csi_camera.yaml` (+ `mipi_csi_ov02c10.yaml`), `seeed_xiao_sense.yaml`, `ai_on_the_edge/` | Camera capture components (opt-in `feature_camera_enabled: "true"` for ESP32-P4 MIPI-CSI) and water-meter OCR subsystem |
| `display_dsi_43_800x480.yaml`, `display_dsi_50_800x480.yaml` | 4.3" / 5.0" MIPI DSI display + GT911 touch overlays |
| `display_reterminal_e1001.yaml` / `_e1002.yaml` / `_e1003.yaml`, `display_trmnl_diy.yaml` | Seeed reTerminal E1001 (`7.5"` Mono), E1002 (`7.3"` Spectra 6), E1003 (`10.3"` Gray16 + GT911), and TRMNL DIY kits on XIAO ESP32S3 Plus |
| `fujitsu_ac.yaml` | Fujitsu AC UART controller |
| `host_simulated_env.yaml`, `host_simulated_modules*.yaml` | Simulated sensor/page packages used by `.host-sdl.yaml` |

---

## Usage Examples

### Including Grove / HAT / M-BUS Modules & Combining Sensors

```yaml
# From m5s-air-quality-b62db0.yaml
packages:
  board: !include board/m5stack_air_quality.yaml
  grove_i2c: !include board/extension/grove_i2c.yaml
  env_iv: !include board/module/unit_env_iv.yaml
  combined_env_sensors: !include features/combined_env_sensors.yaml

sensor:
  - id: !extend temperature_local
    sources:
      - source: temperature_bmp280_unit_env
      - source: temperature_sht40_unit_env
```

### Overriding a Module's I2C Bus or GPIO Pin

All module packages bind to `substitutions: module:` so a single device can host multiple buses (for example, `i2c_grove` + `i2c_hat`, or `i2c_port_abc`). See [`../extension/README.md`](../extension/README.md) for bus-override recipes.

```yaml
# From m5s-atom-s3-lite-953844.yaml
packages:
  board: !include board/m5stack_atom_s3_lite.yaml
  hat: !include board/extension/hat_i2c.yaml
  grove: !include board/extension/grove_i2c.yaml
  env_iii: !include board/module/unit_env_iii.yaml
  tvoc: !include board/module/unit_tvoc.yaml

substitutions:
  module:
    tvoc_i2c_bus: i2c_hat   # Move unit_tvoc off i2c_grove onto i2c_hat
```
