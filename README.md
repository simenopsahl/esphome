# ESPHome Modular Configuration

Modular, package-based ESPHome configuration repository for ESP32, ESP32-S3, ESP32-P4, ESP32-C3, and ESP32-C6 devices (primarily M5Stack, Elecrow CrowPanel, Seeed XIAO / reTerminal, Guition/Sunton, Waveshare, GeekMagic, and Everything Presence hardware).

Instead of duplicating Wi-Fi, OTA, GPIO mappings, sensors, and LVGL layouts across 90+ device files, each root `<vendor>-<model>-<id>.yaml` composes shared packages via `!include` and parameterizes hardware differences with `substitutions:` and `!extend`.

---

## Directory Structure

| Directory | Purpose | Docs |
| :--- | :--- | :--- |
| **`common/`** | Universal base packages (Wi-Fi, Home Assistant API, OTA, logger, time, restart, status sensors). Included via `!include_dir_named common`. | [`common/README.md`](common/README.md) |
| **`bluetooth/`** | ESPHome Bluetooth proxy and BLE tracker packages (included on BLE-capable chips). | [`bluetooth/README.md`](bluetooth/README.md) |
| **`board/`** | MCU target, framework, PSRAM/flash setup, onboard display/touch/RTC, and board metadata. | [`board/README.md`](board/README.md) |
| **`board/pins/`** | Semantic `${pin...}` GPIO substitution maps separating physical pins from component configs. | [`board/pins/README.md`](board/pins/README.md) |
| **`board/extension/`** | Pluggable I2C, UART, GPIO, Grove, HAT, M-BUS, Port ABC, and TCA9548A PaHub expansion buses. | [`board/extension/README.md`](board/extension/README.md) |
| **`board/module/`** | Reusable Grove/HAT/M-BUS sensors, cameras, radios, IMU/RTC chips, and displays. | [`board/module/README.md`](board/module/README.md) |
| **`board/module/audio/`** | Conditional I2S codecs, microphones, amplifiers, and Voice Assistant audio bases (`feature_audio_enabled`). | [`board/module/audio/README.md`](board/module/audio/README.md) |
| **`features/`** | Cross-device capabilities: median env aggregation, media player, voice assistant, status LEDs, NordPool alerts, IR codes. | [`features/README.md`](features/README.md) |
| **`gui/`** | Responsive LCD LVGL UI engine (`128×128` to `1280×720`), standard/opt-in pages, dashboard tiles, and themes. | [`gui/README.md`](gui/README.md) · [`gui/ARCHITECTURE.md`](gui/ARCHITECTURE.md) |
| **`gui/epaper/`** | On-demand e-Paper LVGL engine (`200×200` CoreInk/AirQ up to `1872×1404` reTerminal E1003). | [`gui/epaper/README.md`](gui/epaper/README.md) |
| **`pinmap/`** | Hardware pinout references and schematics for connectors and boards. | [`pinmap/`](pinmap/) |
| **`tools/`** | Local `host-sdl` virtual display runner, baseline screenshot tools, and Home Assistant firmware fetcher. | [`tools/host_sdl/README.md`](tools/host_sdl/README.md) |

---

## Composition Rules

1. **Include shared packages, extend with `!extend`**: Shared IDs such as `presence_detected`, `temperature_local`, `humidity_local`, `pressure_local`, or board buttons (`btn_a`, `btn_b`, `btn_c`) are customized in the root device YAML via `- id: !extend <id>`.
2. **Board before audio features**: When using [`features/media_player.yaml`](features/media_player.yaml) or [`features/voice_assistant.yaml`](features/voice_assistant.yaml), declare `board:` *before* the audio feature in `packages:` so ESPHome resolves `feature_audio_enabled: "true"` before evaluating the board's conditional audio include.
3. **Parameterize via `substitutions:`**: Override `${module.*_i2c_bus}`, `${module.pir_in_pin}`, `${display.home_page}`, or `${chrome_footer}` in the root device file rather than duplicating package YAMLs.

---

## Examples (Based on Active Production Nodes)

### 1. Environmental Sensor Node + BLE Proxy + Non-Default Bus (`m5s-atom-s3-lite-b63eb8.yaml`)

Uses Port ABC (`i2c_port_abc` + Port ABC GPIO) and reassigns three Grove modules via substitutions:

```yaml
packages:
  <<: !include_dir_named common
  <<: !include_dir_named bluetooth

  board: !include board/m5stack_atom_s3_lite.yaml
  extension: !include board/extension/port_abc_i2c.yaml
  env_iv: !include board/module/unit_env_iv.yaml
  env_iii: !include board/module/unit_env_iii.yaml
  pir: !include board/module/unit_pir.yaml
  tmos: !include board/module/unit_tmos_pir.yaml

  combined_env_sensors: !include features/combined_env_sensors.yaml

substitutions:
  device:
    name: m5s-as3-lite-b63eb8
    location_1: "Ute, Bod"
  module:
    pir_in_pin: ${pin.ext.gpio.port_abc.in}
    env_i2c_bus: i2c_port_abc
    tmos_i2c_bus: i2c_port_abc

sensor:
  - id: !extend temperature_local
    sources:
      - source: temperature_sht30_unit_env
      - source: temperature_bmp280_unit_env
      - source: temperature_sht40_unit_env
```

### 2. LCD Touchscreen Dashboard + Climate Control + Media Player (`m5s-c3se-4d0a70.yaml`)

Combines the unified [`gui/main.yaml`](gui/main.yaml) LCD engine with opt-in `page_dashboard` tiles, `page_climate`, and conditional I2S audio (`media_player.yaml`):

```yaml
packages:
  <<: !include_dir_named common
  <<: !include_dir_named bluetooth

  board: !include board/m5stack_core_s3se.yaml
  grove_i2c: !include board/extension/grove_i2c.yaml
  env_pro: !include board/module/unit_env_pro.yaml

  combined_env_sensors: !include features/combined_env_sensors.yaml
  media_player: !include features/media_player.yaml

  colors: !include gui/themes/colors_night_owl.yaml
  lvgl: !include gui/main.yaml

  tile_flip_clock: !include
    file: gui/tiles/clock/flip_clock.yaml
    vars: { uid: flip_clock, row: 0, col: 0, col_span: 2, show_date: true }
  tile_climate: !include
    file: gui/tiles/climate/remote.yaml
    vars: { uid: heatpump, row: 1, col: 0, entity_id: climate.etg1_stue_panelovn_bt, title: "Panelovn" }

substitutions:
  device:
    name: m5s-c3se-4d0a70
    location: "TV Stue"
  display:
    home_page: page_dashboard

lvgl:
  pages:
    - <<: !include { file: gui/pages/grid_dashboard/page.yaml, vars: { page_title: "Kontrollpanel", layout: 2x2 } }
    - <<: !include { file: gui/pages/climate/page.yaml, vars: { page_title: "Panelovn" } }
```

![320x240 Grid Dashboard](gui/img/screenshots/lcd/320x240_dashboard.png)

### 3. Self-Contained e-Paper Dashboard (`seeed-trmnl-e1003-190420.yaml`)

Each `gui/epaper/pages/<name>/main.yaml` bundles both its HA sensor bindings and LVGL page definition:

```yaml
packages:
  <<: !include_dir_named common
  <<: !include_dir_named bluetooth

  board: !include board/seeed_xiao_esp32s3_plus.yaml
  e1003: !include board/module/display_reterminal_e1003.yaml

  epaper_daily: !include gui/epaper/pages/daily/main.yaml
  epaper_weather: !include gui/epaper/pages/weather_station/main.yaml
  epaper_image: !include gui/epaper/pages/image/main.yaml

substitutions:
  device:
    name: seeed-trmnl-e1003-190420
    location: "Kjøkken"
  display:
    rotation: "0"
    home_page: page_daily
```

![reTerminal E1003 Daily Dashboard](gui/img/screenshots/epaper/e1003_daily.png)

---

## Common CLI & Preview Workflows

```powershell
# Validate configuration and substitutions
esphome config <device>.yaml

# Compile / upload / stream logs
esphome compile <device>.yaml
esphome upload <device>.yaml --device <IP-or-COM>
esphome logs <device>.yaml --device <IP-or-COM>

# Preview LCD or e-Paper LVGL layouts locally in WSL2 SDL2 (no hardware needed)
pwsh tools/host_sdl/host-sdl.ps1 run 240x320 -Modules
pwsh tools/host_sdl/host-sdl.ps1 run -Epaper -Size 800x480
pwsh tools/host_sdl/host-sdl.ps1 screenshot
```

---

## Credits

Inspired by and adapted from:
- [RyanEwen/esphome-lvgl](https://github.com/RyanEwen/esphome-lvgl)
- [agillis/esphome-modular-lvgl-buttons](https://github.com/agillis/esphome-modular-lvgl-buttons)
- [esphome/home-assistant-voice-pe](https://github.com/esphome/home-assistant-voice-pe)
