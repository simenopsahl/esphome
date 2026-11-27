# GUI (`gui/`)

Modular, resolution-independent LVGL UI engines for ESPHome:
1. **LCD / Touch Engine ([`main.yaml`](main.yaml))**: Continuous-refresh color UI scaling dynamically across `128×128` through `1280×720` (`screen_width` / `screen_height`).
2. **e-Paper Engine ([`epaper/README.md`](epaper/README.md))**: Power-aware, on-demand LVGL engine for `200×200` through `1872×1404` monochrome, BWRY, Spectra 6, and Gray16 e-Paper panels.

For internal engine architecture, substitution order, and authoring checklists, see **[`ARCHITECTURE.md`](ARCHITECTURE.md)** and **[`LVGL_REFERENCE.md`](LVGL_REFERENCE.md)**.

**Subdirectories**: [`pages/`](pages/README.md) · [`tiles/`](tiles/README.md) · [`functions/`](functions/README.md) · [`epaper/`](epaper/README.md) · [`common/`](common/) · [`themes/`](themes/README.md) · [`styles/`](styles/README.md) · [`fonts/`](fonts/README.md) · [`img/`](img/README.md)

---

## Quick Start (LCD Devices)

Include a color palette (`themes/colors_night_owl.yaml`) and [`main.yaml`](main.yaml) directly — or a thin `<W>x<H>.yaml` stub (`128x128`, `240x135`, `240r`, `240x320`, `320x240`, `480x320`, `480x800`, `800x480`, `720x1280`, `1280x720`):

```yaml
# From m5s-c3se-4d0a70.yaml
packages:
  board: !include board/m5stack_core_s3se.yaml
  colors: !include gui/themes/colors_night_owl.yaml
  lvgl: !include gui/main.yaml

  room_temperature_widget_sensors: !include
    file: gui/functions/number_sensor.yaml
    vars:
      uid: room_temp_value
      entity_id: sensor.etg1_stue_tc_heatindex

substitutions:
  display:
    home_page: page_temperature
```

To preview any resolution locally in WSL2 without hardware:

```powershell
pwsh tools/host_sdl/host-sdl.ps1 run 240x320 -Modules
pwsh tools/host_sdl/host-sdl.ps1 run -Epaper -Size 800x480
```

---

## LCD Screenshots (`host-sdl`)

<details open>
<summary><strong>320×240 (Standard 5 Pages + Opt-In &amp; Module Pages)</strong></summary>

| Clock | Temperature | NordPool | Weather |
| :---: | :---: | :---: | :---: |
| ![320x240 clock](img/screenshots/lcd/320x240_clock.png) | ![320x240 temperature](img/screenshots/lcd/320x240_temperature.png) | ![320x240 nordpool](img/screenshots/lcd/320x240_nordpool.png) | ![320x240 weather](img/screenshots/lcd/320x240_weather.png) |

| Status | Grid Dashboard | Climate | 3D Printer |
| :---: | :---: | :---: | :---: |
| ![320x240 status](img/screenshots/lcd/320x240_status.png) | ![320x240 dashboard](img/screenshots/lcd/320x240_dashboard.png) | ![320x240 climate](img/screenshots/lcd/320x240_climate.png) | ![320x240 3d printer](img/screenshots/lcd/320x240_3d_printer.png) |

| Air Quality (Module) | Dual KMeter (Module) | CC1101 wM-Bus (Module) | |
| :---: | :---: | :---: | :---: |
| ![320x240 air quality](img/screenshots/lcd/320x240_air_quality.png) | ![320x240 dual kmeter](img/screenshots/lcd/320x240_dual_kmeter.png) | ![320x240 cc1101 wmbus](img/screenshots/lcd/320x240_cc1101_wmbus.png) | |

</details>

<details>
<summary><strong>800×480 (Large Touchscreen Landscape)</strong></summary>

| Clock | Temperature | NordPool | Weather |
| :---: | :---: | :---: | :---: |
| ![800x480 clock](img/screenshots/lcd/800x480_clock.png) | ![800x480 temperature](img/screenshots/lcd/800x480_temperature.png) | ![800x480 nordpool](img/screenshots/lcd/800x480_nordpool.png) | ![800x480 weather](img/screenshots/lcd/800x480_weather.png) |

| Status | Grid Dashboard | Climate | 3D Printer |
| :---: | :---: | :---: | :---: |
| ![800x480 status](img/screenshots/lcd/800x480_status.png) | ![800x480 dashboard](img/screenshots/lcd/800x480_dashboard.png) | ![800x480 climate](img/screenshots/lcd/800x480_climate.png) | ![800x480 3d printer](img/screenshots/lcd/800x480_3d_printer.png) |

</details>

<details>
<summary><strong>128×128 (AtomS3 / AtomS3R)</strong></summary>

| Clock | Temperature | NordPool | Weather | Status |
| :---: | :---: | :---: | :---: | :---: |
| ![128x128 clock](img/screenshots/lcd/128x128_clock.png) | ![128x128 temperature](img/screenshots/lcd/128x128_temperature.png) | ![128x128 nordpool](img/screenshots/lcd/128x128_nordpool.png) | ![128x128 weather](img/screenshots/lcd/128x128_weather.png) | ![128x128 status](img/screenshots/lcd/128x128_status.png) |

</details>

<details>
<summary><strong>240×135 (StickC Plus2)</strong></summary>

| Clock | Temperature | NordPool | Weather | Status |
| :---: | :---: | :---: | :---: | :---: |
| ![240x135 clock](img/screenshots/lcd/240x135_clock.png) | ![240x135 temperature](img/screenshots/lcd/240x135_temperature.png) | ![240x135 nordpool](img/screenshots/lcd/240x135_nordpool.png) | ![240x135 weather](img/screenshots/lcd/240x135_weather.png) | ![240x135 status](img/screenshots/lcd/240x135_status.png) |

</details>

<details>
<summary><strong>240×240 Round (M5Stack Dial / 240r)</strong></summary>

| Clock | Temperature | NordPool | Weather | Status |
| :---: | :---: | :---: | :---: | :---: |
| ![240r clock](img/screenshots/lcd/240r_clock.png) | ![240r temperature](img/screenshots/lcd/240r_temperature.png) | ![240r nordpool](img/screenshots/lcd/240r_nordpool.png) | ![240r weather](img/screenshots/lcd/240r_weather.png) | ![240r status](img/screenshots/lcd/240r_status.png) |

</details>

---

## e-Paper Screenshots (`gui/epaper/`)

See **[`epaper/README.md`](epaper/README.md)** for configuration examples, themes (`bw`, `bwry4`, `spectra6`, `gray16`), and self-contained page packages.

<details open>
<summary><strong>e-Paper Showcase (CoreInk 200×200, CrowPanel 300×400, reTerminal E1002 &amp; E1003)</strong></summary>

| CoreInk `200×200` Room | CrowPanel `300×400` Weather | E1002 `800×480` Spectra 6 Daily |
| :---: | :---: | :---: |
| ![CoreInk 200x200 room](img/screenshots/epaper/coreink_200x200_room.png) | ![CrowPanel 300x400 weather](img/screenshots/epaper/crowpanel_300x400_weather.png) | ![E1002 Spectra 6 daily](img/screenshots/epaper/e1002_800x480_daily.png) |

| E1003 `1872×1404` Gray16 Daily (50% scale) | E1003 `1872×1404` Weather Station (50% scale) | CoreInk `200×200` Info |
| :---: | :---: | :---: |
| ![E1003 Gray16 daily](img/screenshots/epaper/e1003_daily.png) | ![E1003 Gray16 weather](img/screenshots/epaper/e1003_weather.png) | ![CoreInk 200x200 info](img/screenshots/epaper/coreink_200x200_info.png) |

</details>
