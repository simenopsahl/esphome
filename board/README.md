# Board Variants

Base hardware definitions for every supported ESP32/ESP8266/host target in the repository. A board package pulls in its pin map from [`pins/`](pins/), sets the `esp32:` (or `host:`) platform/framework, configures PSRAM/flash/display/touch/RTC/camera hardware, declares `device.*` and `screen_width`/`screen_height` substitutions, and conditionally includes an I2S audio module from [`module/audio/`](module/audio/) when a media or voice feature is active.

## Supported Boards

### M5Stack

| File | Model | MCU | Key Onboard Hardware |
| :--- | :--- | :--- | :--- |
| `m5stack_air_quality.yaml` | M5Stack Air Quality | ESP32-S3 | `200×200` e-Paper, `SEN55` (PM/VOC/NOx), `SCD40` (CO₂), `BM8563` RTC, buzzer |
| `m5stack_atom_lite.yaml` | M5Stack Atom Lite | ESP32 | `SK6812` RGB LED, button |
| `m5stack_atom_matrix.yaml` | M5Stack Atom Matrix | ESP32 | `5×5` `WS2812` RGB matrix, `MPU6886` IMU, IR |
| `m5stack_atom_s3.yaml` | M5Stack AtomS3 | ESP32-S3 | `128×128` `ST7789V` LCD, `MPU6886` IMU, button, IR |
| `m5stack_atom_s3_lite.yaml` | M5Stack AtomS3 Lite | ESP32-S3 | `WS2812` RGB LED, button, IR |
| `m5stack_atom_s3r.yaml` | M5Stack AtomS3R | ESP32-S3 | `128×128` `ST7789V` LCD, `LP5562` backlight, `BMI270` IMU, IR |
| `m5stack_atom_s3r_m12.yaml` | M5Stack AtomS3R-M12 | ESP32-S3 | `OV3660` camera, `BMI270` IMU, `BMM150`, I2C, IR |
| `m5stack_atom_s3r_voice.yaml` | M5Stack Atom EchoS3R | ESP32-S3 | `ES8311` I2S codec, microphone, speaker, I2C, IR |
| `m5stack_atom_s3u.yaml` | M5Stack AtomS3U | ESP32-S3 | USB-A host form factor, `WS2812` RGB LED, PDM microphone |
| `m5stack_core_p4x.yaml` | M5Stack Core P4X | ESP32-P4 | `480×480` `ST7102` MIPI-DSI LCD, `CST3530` touch, `LSM6DS3TR-C` IMU, `RX8130CE` RTC, `ES8311`/`ES7210` audio, `M5PM1` PMIC, `M5IOE1` I/O expander, IR, `ESP32-C6` hosted Wi-Fi/BLE |
| `m5stack_core_s3lite.yaml` | M5Stack Core S3-Lite | ESP32-S3 | `320×240` `ILI9342`/`M5CORE` LCD, touch, `GC0308` camera, `BMI270`/`BMM150`, `LTR553`, `BM8563` RTC, audio |
| `m5stack_core_s3se.yaml` | M5Stack Core S3 SE | ESP32-S3 | `320×240` `ILI9342`/`M5CORE` LCD, touch, `BM8563` RTC, audio |
| `m5stack_core_tab5.yaml` | M5Stack Core Tab5 | ESP32-S3 | `ILI9342` LCD, `BM8563` RTC, `ES8388` / `ES7210` audio |
| `m5stack_coreink.yaml` | M5Stack CoreInk | ESP32 | `200×200` e-Paper, multi-function dial/button, `BM8563` RTC, buzzer |
| `m5stack_dial.yaml` | M5Stack Dial | ESP32-S3 | `240×240` round LCD, rotary encoder, touch, `BM8563` RTC, buzzer |
| `m5stack_fire.yaml` | M5Stack Fire 2.7 | ESP32 | `320×240` `ILI9342` LCD, `MPU6886` IMU, 3 buttons, speaker, M5Go RGB base |
| `m5stack_nano_c6.yaml` | M5Stack NanoC6 | ESP32-C6 | `WS2812` RGB LED, button, IR |
| `m5stack_stamp_p4.yaml` | M5Stack Stamp-P4 | ESP32-P4 | 16MB PSRAM core stamp module |
| `m5stack_stick_s3.yaml` | M5Stack StickS3 | ESP32-S3 | `ST7789P3` LCD, `ES8311` mic/speaker, IMU, IR |
| `m5stack_stickc_plus2.yaml` | M5Stack StickC Plus2 | ESP32 | `240×135` `ST7789V` LCD, `MPU6886`, RTC, PDM mic, IR |
| `m5stack_unit_cams3.yaml` | M5Stack Unit CamS3 | ESP32-S3 | Camera module (`pins/` + `esp32_camera`) |

### e-Paper, HMI & Smart Displays

| File | Model | MCU | Key Onboard Hardware |
| :--- | :--- | :--- | :--- |
| `elecrow_crowpanel_epaper.yaml` | Elecrow CrowPanel e-Paper | ESP32-S3 | `4.2"` (`400×300`) or `5.79"` (`792×272`) e-Paper, 5 bezel/menu buttons |
| `geekmagic_hellocubic_v2.yaml` | GeekMagic HelloCubic V2 | ESP32 | `240×240` `ST7789V` LCD, `MPU6050` tilt sensor |
| `geekmagic_smalltv_pro.yaml` | GeekMagic SmallTV Pro | ESP32 | `240×240` `ST7789V` LCD, touch button |
| `geekmagic_smalltv_s3.yaml` | GeekMagic SmallTV S3 | ESP32-S3 | `240×240` `ST7789V` LCD |
| `jc3248w535c.yaml` | Sunton / Guition 3.5" | ESP32-S3 | `320×480` `JC4832W535` QSPI LCD + capacitive touch + `MAX98357A` speaker |
| `jc4880p443ciwy.yaml` | Guition 4.3" MIPI DSI | ESP32-P4 | `480×800` `JC4880P443` DSI touch display, `ES8311` audio |
| `jc1060p470ciwy.yaml` | Guition 7.0" MIPI DSI | ESP32-P4 | `1024×600` `JC1060P470` DSI touch display, `ES8311` audio |
| `sunton-8048s043c.yaml` | Sunton 4.3" RGB | ESP32-S3 | `800×480` parallel RGB LCD + touch |
| `ulanzi_tc001.yaml` | Ulanzi TC001 | ESP32 | `32×8` `WS2812` RGB pixel matrix, `SHT30` temp/humidity, light sensor |
| `waveshare_epaper_driver.yaml` | Waveshare e-Paper Driver Board | ESP32 | Universal SPI HAT driver for 4.2" / 7.5" e-Paper panels |
| `waveshare_s3_touch_2in_cam.yaml` | Waveshare 2" Touch + Cam | ESP32-S3 | `ST7789T3` LCD, `CST816D` touch, camera, `QMI8658` IMU |
| `zectrix_note4c.yaml` | Zectrix Note4C | ESP32-S3 | `300×400` 4-color e-Paper (`BWRY`), touch bar, `ES8311` audio |

### Seeed XIAO, Waveshare P4/Audio, Presence & Camera Boards

| File | Model | MCU | Notes |
| :--- | :--- | :--- | :--- |
| `seeed_xiao_esp32s3.yaml` | Seeed XIAO ESP32S3 | ESP32-S3 | Compact USB-C S3 board (Sense camera/mic via [`module/seeed_xiao_sense.yaml`](module/seeed_xiao_sense.yaml)) |
| `seeed_xiao_esp32s3_plus.yaml` | Seeed XIAO ESP32S3 Plus | ESP32-S3 | Used by reTerminal `E1001` / `E1002` / `E1003` and `TRMNL` displays (`module/display_*.yaml`) |
| `waveshare_p4_nano.yaml` | Waveshare ESP32-P4-Nano | ESP32-P4 | Ethernet, MIPI CSI/DSI, `ES8311` audio |
| `waveshare_p4_wifi6.yaml` | Waveshare ESP32-P4-WIFI6 | ESP32-P4 | Wi-Fi 6 companion, MIPI CSI/DSI, `ES8311` audio |
| `waveshare_s3_audio_board.yaml` | Waveshare S3 Audio Board | ESP32-S3 | Dual-mic `ES7210` + `ES8311` Voice Assistant board |
| `everything_presence_lite.yaml` | Everything Presence Lite | ESP32 | LD2450/LD2410 presence radar & ambient light |
| `everything_presence_pro.yaml` | Everything Presence Pro | ESP32 | Dual mmWave + PIR + CO₂/ambient sensors |
| `esp32_cam_ai_thinker.yaml` | AI-Thinker ESP32-CAM | ESP32 | OV2640 camera + flash LED |
| `esp32_cam_ov5640.yaml` | ESP32-CAM OV5640 | ESP32 | OV5640 autofocus camera |
| `esp32s3_cam*.yaml` | ESP32-S3 CAM variants (`freenove`, `mb`, `usbotg`, `waveshare`, `n8r8_eye`) | ESP32-S3 | `N8R8` / `N16R8` PSRAM S3 camera boards |
| `esp32_doit_devkit_v1.yaml`, `ttgo_t_oi_plus.yaml`, `upesy_wroom.yaml`, `universal_airco.yaml` | Generic / Dedicated Controllers | ESP32 / C3 / S3 | DevKit, T-OI Plus, uPesy WROOM, IR AirCo |
| `host_sdl.yaml`, `host_sdl_epaper.yaml` | Host SDL / Host SDL e-Paper | Linux `host` | Virtual SDL2 display + `lvgl_screenshot` boards for [`tools/host_sdl/`](../tools/host_sdl/) |

---

## Anatomy & Usage

Inside a root device YAML, include one board file and override board defaults cleanly via `substitutions:`:

```yaml
packages:
  <<: !include_dir_named common
  <<: !include_dir_named bluetooth
  board: !include board/m5stack_atom_s3r.yaml
  extension: !include board/extension/port_abc_i2c.yaml
  env: !include board/module/unit_env_iv.yaml

substitutions:
  device:
    name: m5s-as3r-0387f4
    location: "Bod"
    framework:
      type: esp-idf
  module:
    env_i2c_bus: i2c_port_abc   # Override unit_env_iv's default i2c_grove bus
```

**Related subdirectories**:
- [`pins/`](pins/README.md) — Semantic GPIO substitutions (`${pin...}`)
- [`extension/`](extension/README.md) — Pluggable I2C, UART, GPIO, and TCA9548A buses
- [`module/`](module/README.md) — External Grove/HAT/M-BUS units and modular displays
- [`module/audio/`](module/audio/README.md) — Conditional I2S audio/codec packages
