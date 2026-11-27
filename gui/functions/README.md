# GUI Functions (`gui/functions/`)

Reusable LVGL behavioral packages and fragments handling display auto-off, Home Assistant page navigation, touch swipe gestures, OLED/LCD burn-in prevention, and binding arbitrary Home Assistant sensors directly to LVGL labels.

| File | Purpose | How Used |
| :--- | :--- | :--- |
| [`number_sensor.yaml`](number_sensor.yaml) | Binds a Home Assistant numeric `sensor.*` to an LVGL label (`printf` format). | `packages:` `!include` with `vars:` |
| [`text_sensor.yaml`](text_sensor.yaml) | Binds a Home Assistant entity state or `attribute` string to an LVGL label. | `packages:` `!include` with `vars:` |
| [`control_auto_display.yaml`](control_auto_display.yaml) | Creates `switch.display_auto` ("Display auto off") and `binary_sensor.presence_detected`. | Included automatically by [`../main.yaml`](../main.yaml) |
| [`control_navigation.yaml`](control_navigation.yaml) | Exposes HA page nav buttons (`btn_previous_page`, `btn_home_page`, `btn_next_page`), `sensor_current_page`, and `on_page_navigate` hook. | Included automatically by [`../main.yaml`](../main.yaml) & [`../epaper/base.yaml`](../epaper/base.yaml) |
| [`swipe_navigation.yaml`](swipe_navigation.yaml) | Adds `on_swipe_left` / `on_swipe_right` page transitions (`OUT_LEFT` / `OUT_RIGHT`, `100ms`). | Merged onto each LVGL page via `<<: !include` |
| [`anti_burn_in.yaml`](anti_burn_in.yaml) | Extends `time_homeassistant` to run `switch_antiburn` at `03:05` and `05:05` when `display_auto` is ON. | Optional `packages:` `!include` |

---

## `number_sensor.yaml` — Bind Numeric HA Sensor to LVGL Label

### Variables

| Variable | Required | Default | Description |
| :--- | :--- | :--- | :--- |
| `entity_id` | Yes | — | Home Assistant entity ID (e.g. `sensor.t22_temperature`). |
| `uid` | No | `"room_temp_value"` | Unique ID prefix; sensor becomes `${uid}_homeassistant`. |
| `label_id` | No | `"${uid}_widget_text"` | Target LVGL label ID (`page_temperature` uses `room_temp_value_widget_text`). |
| `format` | No | `"%.0f"` | `printf` format string applied to float `x`. |

### Examples

#### 1. Feeding the Built-In `page_temperature` (`m5s-c3se-4d0a70.yaml`)

```yaml
packages:
  colors: !include gui/themes/colors_night_owl.yaml
  lvgl: !include gui/main.yaml

  room_temperature_widget_sensors: !include
    file: gui/functions/number_sensor.yaml
    vars:
      uid: room_temp_value
      entity_id: sensor.etg1_stue_tc_heatindex
```

#### 2. Binding Custom Labels With Decimals & Units (`m5s-atom-s3r-0387f4.yaml`)

```yaml
packages:
  fridge_temp_sensor: !include
    file: gui/functions/number_sensor.yaml
    vars:
      uid: fridge_temp
      entity_id: sensor.etg2_bod_kjoleskap_temp_temperature
      label_id: lbl_fridge_temp
      format: "%.1f°C"
```

```yaml
lvgl:
  pages:
    - id: page_fridge
      widgets:
        - label:
            id: lbl_fridge_temp
            text: "--.-°C"
```

---

## `text_sensor.yaml` — Bind HA State or Attribute to LVGL Label

### Variables

| Variable | Required | Default | Description |
| :--- | :--- | :--- | :--- |
| `uid` | Yes | — | Unique ID prefix (`${uid}_homeassistant`). |
| `entity_id` | Yes | — | Home Assistant entity ID. |
| `label_id` | No | `"${uid}_widget_text"` | Target LVGL label ID to update. |
| `attribute` | No | `""` (entity state) | Optional HA attribute name to subscribe to instead of main state. |
| `format` | No | `"%s"` | `printf` format string applied to `x.c_str()`. |

### Examples

```yaml
packages:
  bus_next_time: !include
    file: gui/functions/text_sensor.yaml
    vars:
      uid: next_bus_time
      entity_id: sensor.epaper_data_general
      attribute: bus_bregnefaret_time_0
      label_id: lbl_next_bus
      format: "Neste buss: %s"
```

```yaml
lvgl:
  pages:
    - id: page_transit
      widgets:
        - label:
            id: lbl_next_bus
            text: "Neste buss: --:--"
```

---

## Other Function Packages

### `control_auto_display.yaml` — Occupancy Backlight Control

Included by [`../main.yaml`](../main.yaml). Extend `presence_detected` in your root device YAML so the screen wakes/stays bright whenever room occupancy sensors are active:

```yaml
binary_sensor:
  - platform: homeassistant
    entity_id: binary_sensor.etg1_stue_occupancy
    id: ha_presence
  - id: !extend presence_detected
    lambda: 'return id(ha_presence).state;'
```

### `control_navigation.yaml` — Remote Navigation & State

Exposes `btn_previous_page`, `btn_home_page`, `btn_next_page`, and `sensor_current_page` to Home Assistant, calls `go_home` after boot (`priority: -500`), and invokes `on_page_navigate` after every HA page command.

### `swipe_navigation.yaml` — Touch Swipe Fragment

Merge inside any custom LVGL page (`gui/pages/*/page.yaml` or root YAML) to enable swipe-left/right page navigation:

```yaml
lvgl:
  pages:
    - id: page_custom
      styles: page_style
      <<: !include gui/functions/swipe_navigation.yaml
```
