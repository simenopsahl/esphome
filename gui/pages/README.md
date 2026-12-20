# GUI Pages (`gui/pages/`)

Full-screen responsive LVGL page definitions for backlit LCD / MIPI / RGB displays (`gui/main.yaml`).

> Looking to build a tile grid on `page_dashboard`? See **[`../tiles/README.md`](../tiles/README.md)** for all 9 modular tile types and live dashboard examples.

## Page Categories

### 1. Standard Pages (Included Automatically by [`../main.yaml`](../main.yaml))

| Directory | Page ID | Files | Purpose |
| :--- | :--- | :--- | :--- |
| `clock/` | `page_analog_clock` | `page.yaml`, `sensors.yaml` | Analog watch dial + digital date/weekday readout |
| `temperature/` | `page_temperature` | `page.yaml`, `local.yaml`, `remote.yaml` | Combined local sensors (`temperature_local`) + remote room value (`room_temp_value`) |
| `nordpool/` | `page_nordpool` | `page.yaml`, `sensors.yaml` | 9-hour stepped NordPool electricity price chart |
| `weather/` | `page_weather` | `page.yaml`, `sensors.yaml`, `icons.yaml`, `icons_update.yaml` | Current conditions + 4-slot forecast SVG/LVGL icons |
| `status/` | `page_status` | `page.yaml`, `sensors.yaml` | Device Wi-Fi SSID, IP, MAC, RSSI, uptime diagnostics |

You can omit any standard page in a root device YAML with `!remove`:

```yaml
lvgl:
  pages:
    - id: !remove page_nordpool
```

### 2. Opt-In Pages (Added Per Device)

| Directory | Default Page ID | Inclusion Style | Purpose & Vars |
| :--- | :--- | :--- | :--- |
| `grid_dashboard/` | `page_dashboard` | `lvgl: pages:` `- <<: !include` | Configurable `NxM` grid (`layout: 2x2`, `3x2`, `4x2`) populated via [`../tiles/README.md`](../tiles/README.md) (`page_id`, `page_title`, `layout`, `pad_row`, `pad_column`). |
| `climate/` | `page_climate` | `lvgl: pages:` `- <<: !include` | Full-screen interactive thermostat arc + HVAC/fan/swing popups (`page_title`, `entity_id`; `sensors.yaml` is pulled automatically by `gui/tiles/climate/remote.yaml` or manually under `packages:`). |
| `3d_printer/` | `page_3d_printer` | `packages:` `!include gui/pages/3d_printer/main.yaml` | Read-only Moonraker + Spoolman active filament status with cleaned G-code filename, layer bar, ETA/temp pills, and single/multicolor swatch gradients (`spool_grad_style: "smooth" \| "striped"`). |

### 3. Hardware Module Pages (Pulled by `board/module/`)

| Directory | Page ID | Pulled By |
| :--- | :--- | :--- |
| `air_quality/` | `page_airq` | `board/module/module_air_quality.yaml` |
| `dual_kmeter/` | `page_kmeter` | `board/module/module_dual_kmeter.yaml` |
| `cc1101/` | `page_cc1101`, `page_cc1101_wmbus` | `board/module/module_cc1101_{async,packet,wmbus}.yaml` |
| `calculator/` | `page_calculator` | `board/module/module_faces_calculator3.yaml` (default `mode: calculator`) |

---

## Previews (`320×240`)

| Grid Dashboard (`grid_dashboard/`) | Climate (`climate/`) | 3D Printer (`3d_printer/`) |
| :---: | :---: | :---: |
| ![320x240 dashboard](../img/screenshots/lcd/320x240_dashboard.png) | ![320x240 climate](../img/screenshots/lcd/320x240_climate.png) | ![320x240 3d printer](../img/screenshots/lcd/320x240_3d_printer.png) |

---

## Examples

### Adding `grid_dashboard` + `climate` (`m5s-c3se-4d0a70.yaml`)

```yaml
packages:
  colors: !include gui/themes/colors_night_owl.yaml
  lvgl: !include gui/main.yaml
  # Tiles (see gui/tiles/README.md) inject into page_dashboard:
  tile_flip_clock: !include
    file: gui/tiles/clock/flip_clock.yaml
    vars: { uid: flip_clock, row: 0, col: 0, col_span: 2, show_date: true }
  tile_climate: !include
    file: gui/tiles/climate/remote.yaml
    vars: { uid: heatpump, row: 1, col: 0, entity_id: climate.etg1_stue_panelovn_bt, title: "Panelovn" }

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

### Adding the Self-Contained `3d_printer` Status Page

`3d_printer/main.yaml` bundles `sensors.yaml`, `ui_sync.yaml`, and `page.yaml` into a single `packages:` include:

```yaml
packages:
  colors: !include gui/themes/colors_night_owl.yaml
  lvgl: !include gui/main.yaml

  printer_3d_page: !include
    file: gui/pages/3d_printer/main.yaml
    vars:
      page_title: "Kobra S1"
      printer_prefix: "anycubic_kobra_s1"
      spool_entity: "sensor.anycubic_kobra_s1_active_spool"
      spool_grad_style: "smooth"   # or "striped" for discrete color bands
```
