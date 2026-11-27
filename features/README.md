# Features

Cross-device reusable capability bundles. Each file adds a self-contained feature (sensor aggregation, audio/media playback, voice assistant, status LEDs, power-price alerts, or IR commands) that composes cleanly with any board in [`../board/`](../board/).

## Package Index

| File | Purpose | Key IDs / Hooks |
| :--- | :--- | :--- |
| [`combined_env_sensors.yaml`](combined_env_sensors.yaml) | Median aggregation templates for temperature, humidity, and pressure with delta/heartbeat filters. | `temperature_local`, `humidity_local`, `pressure_local` (`!extend` `sources:`) |
| [`media_player.yaml`](media_player.yaml) | Speaker media player, chime sounds, and volume controls. Sets `feature_audio_enabled: "true"`. | `media_player_speaker`, `play_sound`, `on_voice_assistant_phase_change` |
| [`voice_assistant.yaml`](voice_assistant.yaml) | Wake-word Voice Assistant pipeline (`micro_wake_word` + `voice_assistant`). Automatically pulls in `media_player.yaml`. | `va`, `va_mww`, `timer_ringing`, `on_voice_assistant_phase_change` |
| [`nordpool_light_alert.yaml`](nordpool_light_alert.yaml) | Pulses an RGB light (`${light_id}`) green when NordPool price drops below 35% of daily average. | `nordpool_price_percent`, vars `light_id`, `light_brightness`, `light_flash_brightness` |
| [`system_status_led.yaml`](system_status_led.yaml) | Drives `rgb_led` by boot/Wi-Fi/API state (yellow pulse → white → steady green). | `led_system_status` (requires `light: id: rgb_led`) |
| [`ir_codes.yaml`](ir_codes.yaml) | Template IR buttons (`remote_transmitter.transmit_raw`) for Blu-ray / AV devices. | `btn_ir_lg_blu_ray_*` |
| [`epaper.yaml`](epaper.yaml) | Legacy Display-Component e-Paper boot helper (`page_content`). | Superseded by [`../gui/epaper/README.md`](../gui/epaper/README.md) |

---

## Examples

### 1. Aggregating Local Environmental Sensors (`combined_env_sensors.yaml`)

Include `combined_env_sensors.yaml` and list the active sensor IDs from your modules under `!extend`:

```yaml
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
  - id: !extend humidity_local
    sources:
      - source: humidity_sht40_unit_env
  - id: !extend pressure_local
    sources:
      - source: pressure_bmp280_unit_env
```

### 2. Media Player & Voice Assistant (`media_player.yaml` / `voice_assistant.yaml`)

- Declare `board:` **before** `media_player:` or `voice_assist:` in `packages:` so ESPHome evaluates `feature_audio_enabled: "true"` before resolving the board's conditional [`../board/module/audio/`](../board/module/audio/README.md) include.
- `voice_assistant.yaml` includes `media_player.yaml` automatically — do not include both.

```yaml
# Media playback + chimes (from m5s-atom-s3r-voice-0f4dfc.yaml)
packages:
  board: !include board/m5stack_atom_s3r_voice.yaml
  media_player: !include features/media_player.yaml

# Full Voice Assistant wake-word satellite (from waveshare-audio-board-b2b9d0.yaml)
packages:
  board: !include board/waveshare_s3_audio_board.yaml
  voice_assist: !include features/voice_assistant.yaml
```

Boards with addressable RGB LEDs or screens can react to voice states by extending `on_voice_assistant_phase_change` (defined in `media_player.yaml`):

```yaml
script:
  - id: !extend on_voice_assistant_phase_change
    then:
      - logger.log:
          format: "VA phase=%d timer=%d"
          args: ['voice_assistant_phase', 'is_timer_active']
```

### 3. NordPool Price Light Alert (`nordpool_light_alert.yaml`)

Pass the target light entity ID (`rgb_led` on Atom S3 Lite / Atom Lite) and brightness levels via `vars:` (from `m5s-atom-s3-lite-953844.yaml`):

```yaml
packages:
  board: !include board/m5stack_atom_s3_lite.yaml
  nordpool_light_alert: !include
    file: features/nordpool_light_alert.yaml
    vars:
      light_id: rgb_led
      light_brightness: 80%
      light_flash_brightness: 90%
```

### 4. RGB System Status Indicator (`system_status_led.yaml`)

For boards that define `light: id: rgb_led`, include `system_status_led.yaml` to automatically show boot/Wi-Fi/HA API status on the onboard RGB LED:

```yaml
packages:
  board: !include board/m5stack_nano_c6.yaml
  status_led: !include features/system_status_led.yaml
```

### 5. Legacy e-Paper Boot Package (`epaper.yaml`)

`epaper.yaml` was used by legacy C++ `display:` lambda e-Paper configurations. Modern devices use the LVGL e-Paper subsystem documented in [`../gui/epaper/README.md`](../gui/epaper/README.md), where [`../gui/epaper/base.yaml`](../gui/epaper/base.yaml) manages boot overlays and scheduled updates automatically.
