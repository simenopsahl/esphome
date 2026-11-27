# E-Paper LVGL GUI (`gui/epaper/`)

Power-aware, on-demand LVGL display engine designed for bistable e-Paper panels (`200×200` CoreInk & Air Quality, `300×400` / `400×300` CrowPanel & Note4C, `792×272` CrowPanel 5.79", `800×480` reTerminal E1001/E1002 Spectra 6, and `1872×1404` reTerminal E1003 Gray16).

Unlike LCD panels (`gui/main.yaml`), `gui/epaper/base.yaml` keeps LVGL paused (`lvgl_comp`) and triggers a single render frame + e-Paper waveform flush (`update_screen`) on `/5 min` schedules (when occupied), button presses, or Home Assistant navigation events. For deep architectural details, see [`../ARCHITECTURE.md`](../ARCHITECTURE.md#5-e-paper-lvgl-architecture-guiepaper).

---

## Previews (`host-sdl`)

| CoreInk `200×200` Room | CoreInk `200×200` Info | CrowPanel `300×400` Weather |
| :---: | :---: | :---: |
| ![CoreInk 200x200 room](../img/screenshots/epaper/coreink_200x200_room.png) | ![CoreInk 200x200 info](../img/screenshots/epaper/coreink_200x200_info.png) | ![CrowPanel 300x400 weather](../img/screenshots/epaper/crowpanel_300x400_weather.png) |

| reTerminal E1002 `800×480` Spectra 6 Daily | reTerminal E1003 `1872×1404` Gray16 Daily | reTerminal E1003 `1872×1404` Weather Station |
| :---: | :---: | :---: |
| ![E1002 Spectra 6 daily](../img/screenshots/epaper/e1002_800x480_daily.png) | ![E1003 Gray16 daily](../img/screenshots/epaper/e1003_daily.png) | ![E1003 Gray16 weather](../img/screenshots/epaper/e1003_weather.png) |

---

## Directory Structure

| Folder / File | Purpose |
| :--- | :--- |
| [`base.yaml`](base.yaml) | Core `lvgl_comp` engine, `/5 min` refresh scheduler, `update_screen` & `repair_script` anti-ghosting scrubber, HA navigation bridge. |
| [`_defaults.yaml`](_defaults.yaml) | Lowest-priority fallback substitutions (`display.*`, `epaper_nav_pad_*`, HA data entity names). |
| [`themes/`](themes/) | Color & polarity packs: `bw.yaml` (1-bit + 5th-refresh inversion), `bwry4.yaml` (4-color BWRY), `spectra6.yaml` (6-color), `gray16.yaml` (16-level grayscale). |
| [`fonts/`](fonts/) | Responsive font sizing (`_fonts.yaml`), 1-bit `bw.yaml`, and 4-bit anti-aliased `color_gray.yaml`. |
| [`chrome/`](chrome/) | Top/bottom status bar (`status_bar.yaml`) and rotation-aware bezel hint overlays (`nav_coreink`, `nav_crowpanel`, `nav_reterminal`, `nav_zectrix`, `nav_none`). |
| [`pages/`](pages/) | Self-contained page packages (`main.yaml` / `local.yaml` / `remote.yaml`): `info/`, `temperature/`, `air_quality/`, `weather_station/`, `daily/`, `image/`. |
| [`sections/`](sections/) | Reusable dashboard modules (`weather_header`, `weather_forecast`, `nordpool_graph`, `folloren`, `bus_departures`, `car_status`, `picture`, `rolling_graph`). |

---

## Self-Contained Page Packages (`gui/epaper/pages/`)

All e-Paper page packages bundle their own sensors, scripts, and `lvgl: pages:` definitions — include them once under `packages:` in display order:

| Package | Page ID(s) | Notes |
| :--- | :--- | :--- |
| `pages/info/main.yaml` | `page_info` | Automatically included by `base.yaml`; set `display.page.info.skip: "true"` to omit. |
| `pages/temperature/local.yaml` | `page_room` (custom `page_id`) | Local ESPHome sensor hero display (`uid`, `sensor_id`, `area_label`, `invert_colors`). |
| `pages/temperature/remote.yaml` | `page_room` / `page_out` (custom `page_id`) | Remote HA sensor hero display + 12h rolling 36-point polyline graph via `script.esphome_get_rolling_graph_data`. |
| `pages/air_quality/main.yaml` | `page_air_quality` | `SEN55` + `SCD40` 7-row air quality metrics page (`m5stack_air_quality.yaml`). |
| `pages/weather_station/main.yaml` | `page_weather_station` | Weather icon header + 3 rolling 12h temperature graphs (`Ute`, `Foran`, `Bak`); adapts to portrait, landscape, and wide ribbon (`792×272`). |
| `pages/daily/main.yaml` | `page_daily` | Multi-column Bento dashboard (Weather, FolloRen, Car, NordPool, Bus); panels `> 960px` automatically select `page_large.yaml` with the rotating `picture/` bento. |
| `pages/image/main.yaml` | `page_image` | Edge-to-edge photo/poster viewer with chrome auto-hide. |

---

## Real Device Examples

### 1. reTerminal E1003 — Multi-Page Gray16 Dashboard (`seeed-trmnl-e1003-190420.yaml`)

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

### 2. M5Stack CoreInk — Multi-Room 200×200 Temperature Monitor (`m5s-coreink-9fc390.yaml`)

```yaml
packages:
  <<: !include_dir_named common
  board: !include board/m5stack_coreink.yaml

  epaper_out: !include
    file: gui/epaper/pages/temperature/remote.yaml
    vars: { uid: inngang_out, page_id: page_out, area_label: "Ute", icon: "\U000F0F9B", entity_id: sensor.ute_foran_temperature }
  epaper_room: !include
    file: gui/epaper/pages/temperature/remote.yaml
    vars: { uid: inngang_room, page_id: page_room, area_label: "Rom", entity_id: sensor.etg1_gang_temperature }
  epaper_local: !include
    file: gui/epaper/pages/temperature/local.yaml
    vars: { uid: inngang_local, page_id: page_local, area_label: "Enhet", icon: "\U000F0510", sensor_id: temperature_local }

substitutions:
  display:
    rotation: "90"
    home_page: "page_out"
```

### 3. M5Stack Air Quality — CO₂/PM + Inverted Local Page (`m5s-air-quality-b62db0.yaml`)

```yaml
packages:
  <<: !include_dir_named common
  board: !include board/m5stack_air_quality.yaml
  epaper_local: !include
    file: gui/epaper/pages/temperature/local.yaml
    vars: { uid: aq_local, page_id: page_local, area_label: "Enhet", icon: "\U000F0510", invert_colors: "true", sensor_id: temperature_local }
  epaper_air_quality: !include gui/epaper/pages/air_quality/main.yaml
```

### 4. Elecrow CrowPanel 4.2" Portrait Weather Station (`elecrow-crowpanel-42-4dbf00.yaml`)

```yaml
packages:
  <<: !include_dir_named common
  board: !include board/elecrow_crowpanel_epaper.yaml
  epaper_weather: !include gui/epaper/pages/weather_station/main.yaml

substitutions:
  display:
    home_page: page_weather_station
    rotation: "90"         # 300x400 portrait; top edge aligns with 5-key bezel nav hints
    chrome:
      header: "false"
```

---

## Previewing e-Paper Locally (`host-sdl`)

```powershell
# Preview in WSL2 SDL2 (see .host-sdl-epaper.yaml for all -s overrides)
pwsh tools/host_sdl/host-sdl.ps1 run -Epaper -Size 400x300
pwsh tools/host_sdl/host-sdl.ps1 run -Epaper -Size 800x480
pwsh tools/host_sdl/host-sdl.ps1 screenshot
```
