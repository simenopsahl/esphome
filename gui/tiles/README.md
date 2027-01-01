# GUI Dashboard Tiles (`gui/tiles/`)

Modular grid-cell tiles that inject themselves into `page_dashboard` (or any custom `page_id` built with [`../pages/grid_dashboard/page.yaml`](../pages/grid_dashboard/page.yaml)) using `!extend`.

Each tile is a self-contained package bundling both its LVGL button/card widget and its local (`local.yaml`) or Home Assistant (`remote.yaml`) state/action bindings.

All icon-bearing tiles share the centralized [`tile_style`](../styles/tile_styles.yaml) card layout (`radius: 16`, `bg_color: c_bg_p`, `border_width: 1`, `border_color: c_bg_s`, responsive `tile_pad_x`/`tile_pad_y` from [`chrome/base.yaml`](../common/chrome/base.yaml)):
- **Top-left**: tile icon (`mdi_md`), matching the padding of top-right chips/swatches/badges
- **Top-right** (optional): status chip (`tile_chip_style`, `c_bg_s`), color swatch, `Auto` pill, mic badge, HVAC action label, or unit (`sensor/`)
- **Center**: large value/state (`font_xl` by default, `font_lg` for `text_sensor/` and `button/` titles) with the tile title (`font_sm`) directly below
- **Bottom** (optional): progress bar (`c_black` track) on `light/` (`ui.yaml`, `backlight.yaml`) and `media_player/` tiles
- **Modal pop-ups**: [`popup_backdrop_style` + `popup_card_style`](../styles/popup_styles.yaml) (`c_black` @ `65%` dim, `c_bg_p` card with `c_bg_s` border, `c_bg_s` inner buttons, `c_black` slider tracks)

| `320×240` Dashboard | `800×480` Dashboard |
| :---: | :---: |
| ![320x240 dashboard](../img/screenshots/lcd/320x240_dashboard.png) | ![800x480 dashboard](../img/screenshots/lcd/800x480_dashboard.png) |

---

## Available Tiles

| Tile Folder | Variants | Purpose & Interaction | Required `vars:` (beyond `uid`, `row`, `col`) |
| :--- | :--- | :--- | :--- |
| [`clock/`](clock/) | `flip_clock.yaml`, `time_button.yaml` | 24h split-card flip clock (optional Norwegian date via `show_date: true`) or compact digital clock button; taps to `page_analog_clock` (`click_page`). | — |
| [`climate/`](climate/) | `local.yaml`, `remote.yaml` | Displays live target temperature & HVAC state; tapping opens `page_climate` (`remote.yaml` auto-pulls `gui/pages/climate/sensors.yaml`). | `entity_id` (remote) / `climate_id` (local) |
| [`sensor/`](sensor/) | `local.yaml`, `remote.yaml` | Read-only numeric value tile with top-right `unit` (`unit_font`, `unit_color`), `format`, and optional `click_page`. | `entity_id` (remote) / `sensor_id` (local), `title`, `icon` |
| [`binary_sensor/`](binary_sensor/) | `local.yaml`, `remote.yaml` | Read-only on/off state indicator tile (`state_on`, `state_off`). | `entity_id` / `binary_sensor_id`, `title`, `icon` |
| [`text_sensor/`](text_sensor/) | `local.yaml`, `remote.yaml` | Displays text state or HA `attribute:` string. | `entity_id` / `text_sensor_id`, `title`, `icon` |
| [`switch/`](switch/) | `local.yaml`, `remote.yaml` | Stateful toggle tile (`switch.toggle` / custom `service:` on tap). | `entity_id` / `switch_id`, `title`, `icon` |
| [`light/`](light/) | `local.yaml`, `remote.yaml` (`ui.yaml`, `assets.yaml`), `backlight.yaml` | Live-tinted icon, brightness `%` bar, and color swatch dot; single tap opens a Concept 3 `lvgl.top_layer` modal (dual vertical sliders + Hue/Kelvin ring) that auto-adapts at runtime to binary-only (direct toggle, no popup), brightness-only (slider + `10/25/50/70/100%` presets), RGB, CCT, or RGB+CCT (`color_picker_mode: "rgb" \| "kelvin" \| "both"`). Shared ring PNGs load once via `assets.yaml`. `backlight.yaml` opens a brightness slider + `display_auto` toggle modal. | `light_id` (local) / `entity_id` or `light_id` (remote); optional `title`, `icon`, `color_picker_mode` |
| [`media_player/`](media_player/) | `local.yaml` (`ui.yaml`, `local_mic_*.yaml`) | Speaker volume `%` tile with bottom level bar and optional mic badge; opens a `lvgl.top_layer` modal with volume slider, `boot_sound` toggle, conditional `mic_mute_switch` / `sound_level_enabled` toggles (when `common_mic.yaml` is included), and `play_test_sound` button. | Optional (`uid`, `title`, `media_player_id`, `has_mic`) |
| [`button/`](button/) | `local.yaml`, `remote.yaml` | Stateless action tile executing an ESPHome `script_id` or HA `service:`. | `entity_id` / `script_id`, `title`, `icon` |
| [`imu/`](imu/) | `local.yaml` | Live circular bubble-level crosshair tracking `motion_roll` & `motion_pitch` (`max_angle`, `level_threshold`). | Optional (`roll_sensor_id`, `pitch_sensor_id`) |

### Common Optional `vars:`

All tiles support `page_id` (default: `page_dashboard`), `uid` (sensible per-tile default such as `tile_sensor_remote`, `tile_climate_remote`, `tile_backlight`, etc. — only required when adding multiple tiles of the same type on one device), `row_span` (default: `"1"`), `col_span` (default: `"1"`), `icon_font`, `title_font`, `value_font`, `icon_color` (default `c_pink` on `sensor/` & `text_sensor/`, `c_blue` on `button/`), `icon_color_on` (default `c_yellow` on `binary_sensor/` & `switch/`), and `click_page` (on read-only/clock/climate tiles).

---

## Complete Example (`m5s-c3se-4d0a70.yaml` + `m5s-c3lite-74ee0c.yaml` pattern)

1. Include [`../pages/grid_dashboard/page.yaml`](../pages/grid_dashboard/page.yaml) under `lvgl: pages:` with your desired grid `layout` (`<rows>x<cols>`).
2. Add any combination of tiles under `packages:` referencing matching `(row, col)` coordinates:

```yaml
packages:
  colors: !include gui/themes/colors_night_owl.yaml
  lvgl: !include gui/main.yaml

  # Row 0: 2-column Flip Clock with date
  tile_flip_clock: !include
    file: gui/tiles/clock/flip_clock.yaml
    vars:
      uid: flip_clock
      row: 0
      col: 0
      col_span: 2
      show_date: true

  # Row 1, Col 0: Climate tile (auto-pulls gui/pages/climate/sensors.yaml)
  tile_climate: !include
    file: gui/tiles/climate/remote.yaml
    vars:
      uid: heatpump
      row: 1
      col: 0
      entity_id: climate.etg1_stue_panelovn_bt
      title: "Panelovn"
      icon: "\U000F1A43"

  # Row 1, Col 1: Numeric sensor tile opening page_temperature on tap
  tile_room_temp: !include
    file: gui/tiles/sensor/remote.yaml
    vars:
      uid: tile_room_temp
      row: 1
      col: 1
      icon: "\U000F050F"
      title: "Rom"
      entity_id: sensor.etg1_stue_temperature
      unit: "°C"
      format: "%.1f"
      click_page: page_temperature

substitutions:
  display:
    home_page: page_dashboard

lvgl:
  pages:
    - <<: !include
        file: gui/pages/grid_dashboard/page.yaml
        vars:
          page_title: "Kontrollpanel"
          layout: 2x2
    - <<: !include
        file: gui/pages/climate/page.yaml
        vars:
          page_title: "Panelovn"
```
