---
name: esphome-labels
description: >-
  Use this skill to sync ESPHome Device Builder dashboard labels in .device-builder.json from YAML frontmatter labels across all devices or specific target device(s).
---

# ESPHome Device Builder Labels

This skill defines the procedure for syncing normalized, category-colored dashboard labels in `.device-builder.json` using `tools/sync_device_labels.py`.

## When to Run

Run this procedure whenever:
- A new root device YAML is added or an existing device's included packages change.
- Frontmatter `labels: [...]` entries are added or edited in `board/`, `board/module/`, `board/extension/`, `features/`, or root YAMLs.
- You want to refresh labels for one or more specific devices without scanning the whole repo.

---

## Step 1: Dry-Run Preview

Always preview changes first (dry-run is the default and does not touch `.device-builder.json`):

```powershell
# Full sync across all root devices (~1 min over SMB)
python tools/sync_device_labels.py --check-unmapped

# Single device (fast; automatically prints per-label provenance)
python tools/sync_device_labels.py <device>

# Multiple devices (space-separated, comma-separated, or repeatable --device)
python tools/sync_device_labels.py <device1> <device2>
python tools/sync_device_labels.py <device1>,<device2> --check-unmapped
python tools/sync_device_labels.py --device <device1> --device <device2>
```

The `.yaml` extension is optional for device arguments (e.g., `m5s-c3se-e93464` or `m5s-c3se-e93464.yaml`). Add `--provenance` anytime to inspect which included files contributed each label.

### What to check:
1. **Unmapped Tags**: Resolve any raw frontmatter tags flagged by `--check-unmapped` by mapping or dropping them in `tools/sync_device_labels.py`.
2. **MCU Check**: Confirm every scanned device resolves an MCU label (`esp32`, `esp32s3`, `esp32p4`, `esp32c6`, `esp32c3`, or `esp8266`).
3. **Label Accuracy**: Review provenance when a label looks unexpected (e.g., disabled optional packages or stale board frontmatter).

---

## Step 2: Apply Updates

Once the dry-run looks right, apply updates to `.device-builder.json` (creates `.device-builder.json.bak` and writes atomically):

```powershell
# Full sync (all root devices)
python tools/sync_device_labels.py --apply

# Full sync + remove unused labels from _labels catalog
python tools/sync_device_labels.py --apply --prune-unused

# Targeted sync (updates only the specified device(s); leaves all others untouched)
python tools/sync_device_labels.py <device1> <device2> --apply
```

> **Note**: `--prune-unused` is only allowed on full syncs (it exits with an error when target devices are specified so labels used by unscanned devices are never dropped).

---

## Step 3: Reload ESPHome Device Builder

ESPHome Device Builder caches `.device-builder.json` in memory. After `--apply`, restart the app when no builds are running so the dashboard picks up the updated labels cleanly and avoids overwriting them:

- Via `ha-mcp`: `ha_manage_app(slug="5c53de3b_esphome", action="restart")`
- Or manually from the Home Assistant **Apps** UI (**ESPHome Device Builder** → **Restart**).

---

## Conventions & Taxonomy Reference

| Category | Color | Canonical Labels |
| :--- | :--- | :--- |
| **Platform / Memory** | `#9333ea` | `esp32`, `esp32s3`, `esp32p4`, `esp32c6`, `esp32c3`, `esp8266`, `psram` |
| **HMI** | `#84cc16` | `display`, `LCD`, `OLED`, `ePaper`, `Touch`, `camera`, `speaker`, `microphone`, `Button`, `RGB` |
| **Sensors** | `#0ea5e9` | `IMU`, `Environment`, `Air Quality`, `Presence`, `Distance`, `Illuminance`, `Hall` |
| **Connectivity** | `#f59e0b` | `Radio`, `IR`, `Ethernet`, `UART`, `BLE Proxy` |
| **System / Features** | `#64748b` | `RTC`, `Battery`, `LVGL`, `Voice`, `tflite` |

- **Frontmatter-first policy**: Put hardware tags (`esp32*`, `psram`, `gpio_input`, `gpio_button`, `battery`, `tflite`, `uart`, etc.) in the YAML frontmatter (`labels: [...]` above `---`) of the owning package rather than body-scraping YAML.
- **Inferred labels** (derived from included package paths):
  - `LVGL` — any included file under `gui/` (including `gui/epaper/`, which runs LVGL).
  - `BLE Proxy` — `bluetooth/bluetooth_proxy.yaml`, unless `device_config.bluetooth_enabled` is explicitly `false`.
- **Git safety**: Never commit `.device-builder.json` or `.device-builder.json.bak`.
