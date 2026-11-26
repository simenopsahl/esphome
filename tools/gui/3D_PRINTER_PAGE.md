# 3D Printer LVGL Status Page (`gui/pages/3d_printer/`)

> **Progress tracker** for adding an optional, read-only LCD LVGL 3D Printer status page to `gui/pages/3d_printer/`.

## Target Hardware & Home Assistant Entities

- **Printer**: Anycubic Kobra S1 Combo running Rinkhals + Mainsail (`192.168.69.186:4409`)
- **Home Assistant Integration**: Moonraker (`device_id: 1037cfa71687bc6daef73b2b2280e572`)
- **Spoolman**: `192.168.68.108:7912` (integrated in Home Assistant as `sensor.spoolman_spool_<ID>` entities)
- **Primary Test Device**: [`m5s-fire-a70780.yaml`](file:///x:/esphome/m5s-fire-a70780.yaml) (`320×240`, `chrome_footer: "false"`, `COM13`)

### Key Entities Mapped

| Purpose | Entity ID | Notes |
| :--- | :--- | :--- |
| Printer state | `sensor.anycubic_kobra_s1_printer_state` | `ready`, `startup`, `shutdown`, `error` |
| Printer message | `sensor.anycubic_kobra_s1_printer_message` | Shown on idle / error view |
| Print job state | `sensor.anycubic_kobra_s1_current_print_state` | `standby`, `printing`, `paused`, `complete`, `cancelled`, `error` |
| Filename | `sensor.anycubic_kobra_s1_filename` | Scrolled in active job view |
| Progress | `sensor.anycubic_kobra_s1_progress` | `0–100%` (bar widget + label) |
| Current / Total Layer | `sensor.anycubic_kobra_s1_current_layer` / `_total_layer` | Rendered as bar start/end hints |
| Time left | `sensor.anycubic_kobra_s1_print_time_left` | Minutes; formatted `Xm` or `Xh Ym` |
| ETA | `sensor.anycubic_kobra_s1_print_eta` | ISO-8601 UTC timestamp converted to local `HH:MM` |
| Nozzle / Bed temp | `sensor.anycubic_kobra_s1_extruder_temperature`, `number.anycubic_kobra_s1_extruder_target`, `sensor.anycubic_kobra_s1_bed_temperature`, `number.anycubic_kobra_s1_bed_target` | Compact `cur/target°` formatting |
| Active spool ID | `sensor.anycubic_kobra_s1_spool_id` | Integer ID resolved against Spoolman |
| Job thumbnail (optional) | `camera.anycubic_kobra_s1_thumbnail` | Moonraker thumbnail preview (deferred for RAM analysis on original ESP32) |

---

## Architectural & Technical Decisions

1. **Directory Naming (`gui/pages/3d_printer/`)**:
   - ESPHome treats `!include gui/pages/3d_printer/...` as a filesystem path, so the leading digit in the directory name works cleanly.
   - All internal ESPHome IDs, globals, scripts, and substitutions avoid leading digits by using `page_3d_printer` and `p3d_*`.
2. **Spoolman Active Spool Binding**:
   - Home Assistant's Spoolman integration creates individual entities (`sensor.spoolman_spool_<ID>`) rather than one dynamic entity, while ESPHome's `homeassistant` platform requires compile-time static `entity_id:` bindings.
   - Recommended approach: a single lightweight Home Assistant Template Sensor (`sensor.anycubic_kobra_s1_active_spool`) combining `sensor.anycubic_kobra_s1_spool_id` with `sensor.spoolman_spool_<id>` attributes (`filament_name`, `filament_material`, `filament_color_hex`, `remaining_weight`) so the ESP32 only subscribes to one entity without adding `http_request` + `json` RAM overhead.
3. **Job Thumbnail (`camera.anycubic_kobra_s1_thumbnail`)**:
   - Direct PNG thumbnails from Moonraker can be fetched on ESP32-S3/P4 via ESPHome's `image: - platform: online_image` + `http_request`, or proxied cleanly, whereas M5Stack Fire (original ESP32 with BLE Proxy + LVGL + CC1101 + BSEC2) has tight internal IRAM/heap headroom. Variant B reserves an `84×84` thumbnail slot to evaluate visual tradeoff.
4. **ETA Formatting**:
   - `print_eta` uses Home Assistant's UTC ISO-8601 timestamp (`+00:00`). Computed cleanly on-device via local clock (`time_homeassistant.now() + time_left_min * 60`) or UTC→local offset parsing.

---

## Incremental Roadmap

### Phase 1: Layout Exploration on `320×240` (`host-sdl`) — Complete
- [x] Update local Windows & WSL ESPHome installations to `2026.11.1`
- [x] Reorganize `tools/gui_migration/` → `tools/gui/` and archive finished migration docs
- [x] Add 3D printer MDI glyphs to [`gui/fonts/glyphs.yaml`](file:///x:/esphome/gui/fonts/glyphs.yaml)
- [x] Implement 3 selectable `320×240` layout variants (`cards`, `split`, `hero`) under [`gui/pages/3d_printer/variants/`](file:///x:/esphome/gui/pages/3d_printer/variants)
- [x] Implement production bindings (`main.yaml` + `sensors.yaml`) and `host-sdl` multi-state simulator (`sim.yaml`)
- [x] Capture `320×240` screenshots (`printing`, `paused`, `ready`, `error` + footer check) and compare in artifact

### Phase 2: Polish, Spoolman Integration & Responsiveness — In Progress
- [x] Add `'_'` to `&norwegian-glyphs` in [`gui/fonts/main.yaml`](file:///x:/esphome/gui/fonts/main.yaml)
- [x] Implement & reload HA Template Sensor `sensor.anycubic_kobra_s1_active_spool` in [`sensor_spoolman_active_spool.yaml`](file:///x:/entities/templates/sensor_spoolman_active_spool.yaml)
- [x] Add lightweight C++ G-code filename cleaner in [`ui_sync.yaml`](file:///x:/esphome/gui/pages/3d_printer/ui_sync.yaml)
- [x] Build & capture hybrid Variant C options (`hero_pills` vs `hero_bar`) in `host-sdl` (`320×240`, with and without footer)
- [x] Pick final bottom style (`hero_pills`) and consolidate responsive rules into [`page.yaml`](file:///x:/esphome/gui/pages/3d_printer/page.yaml) (and remove temporary `variants/`)
- [x] Verify responsive scaling across `240×320` / `320×240`, `320×480` / `480×320`, `480×800` / `800×480`, and `720×1280` / `1280×720` (`128×128` deferred)
- [x] Add multicolor Spoolman gradient support (`filament_multi_color_hexes` fallback in `sensor_spoolman_active_spool.yaml`, `${uid}_spool_swatch` + `${uid}_spool_swatch_grad` swap via `spool_grad_style: "smooth" | "striped"`)
- [x] Update [`gui/ARCHITECTURE.md`](file:///x:/esphome/gui/ARCHITECTURE.md) and commit changes (optional)
- [ ] Hardware test when a device is connected
