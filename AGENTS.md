# ESPHome Modular Architecture — Agent Guidelines

Split-configuration ESPHome repo for ESP32/ESP8266/S3/P4/C3/C6 devices (M5Stack, Waveshare, Seeed, GeekMagic), composed via `packages` and `substitutions`.

## 1. Architecture & Directory Map

**Composition Rules**:
1. **Extend, never redefine**: Extend shared components (`temperature_local`, `btn_a`, `presence_detected`, etc.) in root device YAMLs via `- id: !extend <id>`.
2. **Keep shared packages generic**: Never hardcode device-specific IDs, entity names, or static IPs in `common/`, `board/`, or `gui/`; put node-specific config in the root device YAML.
3. **Substitution hierarchy**: Define physical GPIOs only in `board/pins/<board>.yaml` (`${pin...}`); parameterize buses/options via `${module...}` and `${device...}`.

| Directory | Purpose & Key Conventions |
| :--- | :--- |
| **Root (`/`)** | Deployed nodes (`<prefix>-<model>-<mac_suffix>.yaml`, matching `device.name`). Static IP, room logic, package includes. |
| [`board/`](file:///x:/esphome/board) | Platform (`esp32:`), clock, flash, onboard displays/peripherals; pulls `board/pins/<board>.yaml`. |
| [`board/pins/`](file:///x:/esphome/board/pins) | Pure `substitutions: pin:` GPIO mappings. |
| [`board/extension/`](file:///x:/esphome/board/extension) | Expansion buses & HATs (`mbus_i2c.yaml`, `grove_i2c.yaml`, `atom_mate_hat.yaml`). |
| [`board/module/`](file:///x:/esphome/board/module) | Reusable sensors, audio, bases, e-Paper/DSI modules (`unit_env_iv.yaml`, `module_cc1101_async.yaml`, etc.). |
| [`bluetooth/`](file:///x:/esphome/bluetooth) | BLE tracker & HA Bluetooth Proxy (`bluetooth_proxy.yaml`, `esp32_ble_tracker.yaml`). |
| [`common/`](file:///x:/esphome/common) | Base packages (Wi-Fi, OTA, API, time, logger, status); included via `<<: !include_dir_named common`. |
| [`features/`](file:///x:/esphome/features) | Cross-device bundles (`combined_env_sensors.yaml`, NordPool, IR, voice/media). |
| [`gui/`](file:///x:/esphome/gui) | Responsive LVGL engine: `main.yaml` + `<W>x<H>.yaml` stubs, `common/` (chrome/boot/OTA), `fonts/` (5-tier + `glyphs.yaml`), `functions/`, `pages/`, `styles/`, `themes/` (`colors_*.yaml`), `tiles/`. See [`gui/ARCHITECTURE.md`](file:///x:/esphome/gui/ARCHITECTURE.md) & [`gui/LVGL_REFERENCE.md`](file:///x:/esphome/gui/LVGL_REFERENCE.md). |
| [`pinmap/`](file:///x:/esphome/pinmap) | Hardware connector pinout docs & schematics. |

## 2. Build, Flash & Verification Workflows

- **Remote Build Server (Preferred, ~15–30 s)**: Use `homeassistant` MCP `esphome-device-builder__compile` / `install` (`configuration: "<device>.yaml"`) on `pve-esphome` (`192.168.68.110`), then poll `esphome-device-builder__get_job(job_id=...)`.
- **Fetch Remote Artifacts**: Run [`tools/fetch_firmware.py`](file:///x:/esphome/tools/fetch_firmware.py) as a single plain command (no vars/pipes/chains, for auto-approval):
  ```powershell
  python tools/fetch_firmware.py <device-name>   # optional: [remote-short-name] [build-id]
  ```
  Auto-resolves `device.name` from `<device-name>.yaml` and downloads `firmware.factory.bin` + `firmware.elf` from `http://192.168.68.110:8080/api/login` into `C:\Users\simen\.esphome_build\<device-name>\`.
- **USB Flashing (`esptool`)**:
  ```powershell
  esptool --chip <chip> --port COM<N> --baud <baud> --before default-reset --after hard-reset write-flash -z 0x0 "C:\Users\simen\.esphome_build\<device>\firmware.factory.bin"
  ```
  Baud: `115200` for USB-UART bridges (CP2104/CH9102/CH340, e.g. Atom Matrix/Lite); `460800` or `921600` for native USB CDC/JTAG (ESP32-S3/C3/C6/P4).
- **Local Windows Compilation (Fallback)**: `X:\esphome` is SMB (`\\192.168.68.100\config\esphome`), which breaks CMake/cmd. Temporarily add `esphome: { build_path: C:/Users/simen/.esphome_build/<device-name> }` and run with `BypassSandbox: true`. **Always remove `build_path` afterwards** — Windows paths break the Linux HA ESPHome Dashboard.
- **Validation**: Always run `esphome config <target>.yaml` after edits (use `BypassSandbox: true` for external components/remote assets; default test node: `m5s-c3se-e93464.yaml`; batch at most 8 devices per command).
- **Common CLI**:
  ```powershell
  esphome config|compile|clean <device.yaml>
  esphome upload|logs <device.yaml> --device <IP-or-COM>   # always pass --device for logs
  pwsh tools/host_sdl/host-sdl.ps1 config|run|screenshot [240x320]   # WSL virtual LVGL display
  ```
- **Non-interactive Log Sampling**: Run `python -u` with `subprocess.Popen(['esphome', 'logs', '<device.yaml>', '--device', '<IP|COM>'], stdout=PIPE, stderr=STDOUT, text=True, bufsize=1, encoding='utf-8')`, read in a time-bounded loop, then `proc.kill()`.
- **Crash Backtrace Decoding**:
  ```powershell
  xtensa-esp32s3-elf-addr2line -pfiaC -e C:\Users\simen\.esphome_build\<device>\build\firmware.elf <addrs...>  # Xtensa
  riscv32-esp-elf-addr2line    -pfiaC -e C:\Users\simen\.esphome_build\<device>\build\firmware.elf <addrs...>  # RISC-V (P4/C3/C6)
  ```

## 3. Coding Conventions & Safety

1. **Secrets**: Always use `!secret <key>`; never hardcode credentials or commit `secrets.yaml`.
2. **LVGL IDs**: `lbl_<purpose>`, `btn_<purpose>`, `page_<name>`.
3. **Sensor Aggregation**: In device YAMLs, `!extend` `temperature_local` / `humidity_local` / `pressure_local` and add `sources: - source: <sensor_id>`.
4. **ESP-IDF `flash_chip`**: On ESP32 boards without `esp32 > framework > advanced > flash_chip` (`generic`, `gd`, `issi`, `mxic`, `winbond`, `boya`, `th`, `mxic_opi`), leave unset first, check boot/OTA `dump_config` logs for `[W][app:...]: Set flash_chip: <vendor> under esp32 > framework > advanced to save IRAM`, then add it to `board/<board>.yaml` (saves 1–3 KB IRAM + ~124 B DRAM/driver). Never guess before checking logs, especially on `qio`/`qout` flash modes.
5. **Update Directory READMEs**: When finalizing a new package (board/device, module/sensor, extension, feature, or LVGL page/tile), add it to the corresponding directory's `README.md` (e.g. `board/README.md`, `board/module/README.md`, `board/extension/README.md`, `features/README.md`, `gui/pages/README.md`, `gui/tiles/README.md`).

## 4. MCP Servers & Version Control

- **Home Assistant (`ha-mcp` vs `homeassistant`)**: Most ESPHome diagnostic/internal/new entities are not exposed to Assist (`homeassistant__GetLiveContext` only sees Assist-exposed entities). Prefer **`ha-mcp`** for all inspection/registry/service tasks; use **`homeassistant`** for ESPHome Device Builder and Spook.

| Task | Server | Key Tools |
| :--- | :--- | :--- |
| Search/inspect **any** entity (incl. non-exposed/diagnostic) | `ha-mcp` | `ha_search`, `ha_get_state`, `ha_get_entity` |
| Enable/update entities, devices, areas/floors | `ha-mcp` | `ha_set_entity`, `ha_get_device`, `ha_set_device`, `ha_list_floors_areas` |
| Call services, eval templates, check history/HA logs | `ha-mcp` | `ha_call_service`, `ha_eval_template`, `ha_get_history`, `ha_get_logs` |
| Remote compile/install/validate on `pve-esphome` | `homeassistant` | `esphome-device-builder__compile`, `install`, `get_job`, `validate_config`, `list_devices` |
| Check HA references/ghosts before rename/removal | `homeassistant` | `spook__find_usages`, `spook__list_ghosts` |

- **Git / GitHub**: Repo `simenopsahl/esphome` (`main`). Commit verified changes via `github-mcp-server` or local `git` (`BypassSandbox: true` on SMB). Never stage `secrets.yaml`, `.host-sdl*`, or local `build_path` overrides.
- **Proxmox (`proxmox`)**: `thinkstation` (`192.168.68.101`); inspect `pve-esphome` LXC (`vmid: 110` @ `192.168.68.110`) if remote builds stall.
- **Skills (`.agents/skills/`)**: `esphome-validate`, `esphome-new-device`, `esphome-add-board`, `esphome-update`, `esphome-labels`.
