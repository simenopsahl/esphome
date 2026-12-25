#!/usr/bin/env python3
"""Translate a real ESPHome device YAML into a host-sdl virtual configuration.

Extracts the device's GUI packages, LVGL pages/tiles, display substitutions,
and module-owned UI pages while swapping physical hardware drivers (board,
Wi-Fi, Bluetooth, I2C/SPI/UART buses, audio codecs) for host-sdl equivalents
and optional boot-time mock data.
"""

from __future__ import annotations

import argparse
from dataclasses import dataclass, field
from pathlib import Path
import re
import sys
from typing import Any

import yaml

# Custom ESPHome YAML tags that must round-trip cleanly without evaluation.
ESPHOME_TAGS = (
    "!include",
    "!include_dir_named",
    "!extend",
    "!remove",
    "!secret",
    "!lambda",
)

# Packages dropped unconditionally on host (hardware-only or replaced by host-sdl bases).
SKIP_EXACT_PACKAGES = {
    "features/media_player.yaml",
    "features/voice_assistant.yaml",
    "features/system_status_led.yaml",
}
SKIP_PREFIXES = (
    "board/",
    "features/ir_",
)

# Hardware modules that expose standalone LCD gui/pages/ screens in production.
# Maps package file -> (list of (page_file, optional_page_id, vars), sim_flag, extra_subs).
MODULE_LCD_PAGE_MAP: dict[str, tuple[list[tuple[str, str | None, dict[str, Any]]], str, dict[str, Any]]] = {
    "board/module/module_air_quality.yaml": (
        [("gui/pages/air_quality/page.yaml", None, {"page_title": "Luftkvalitet"})],
        "lcd_airq",
        {},
    ),
    "board/module/module_dual_kmeter.yaml": (
        [("gui/pages/dual_kmeter/page.yaml", None, {"page_title": "VVB"})],
        "lcd_kmeter",
        {},
    ),
    "board/module/module_cc1101_async.yaml": (
        [
            ("gui/pages/cc1101/wmbus.yaml", "page_cc1101_wmbus", {"page_title": "Vannmåler"}),
            ("gui/pages/cc1101/async.yaml", None, {"page_title": "Radio"}),
        ],
        "lcd_cc1101_async",
        {"module": {"cc1101": {"water_meter_serial": "12345678"}}},
    ),
    "board/module/module_cc1101_packet.yaml": (
        [
            ("gui/pages/cc1101/wmbus.yaml", "page_cc1101_wmbus", {"page_title": "Vannmåler"}),
            ("gui/pages/cc1101/packet.yaml", None, {"page_title": "Radio"}),
        ],
        "lcd_cc1101_packet",
        {"module": {"cc1101": {"water_meter_serial": "12345678"}}},
    ),
}


@dataclass
class Tagged:
    """Preserves an ESPHome YAML custom tag and its parsed value."""

    tag: str
    value: Any


class EspHomeLoader(yaml.SafeLoader):
    """YAML loader preserving ESPHome tags and merge keys without resolving includes."""

    def flatten_mapping(self, node: yaml.MappingNode) -> None:
        """Keep `<<: !include ...` keys intact so PyYAML does not try to merge Tagged nodes."""
        return


class EspHomeDumper(yaml.SafeDumper):
    """YAML dumper emitting tagged nodes cleanly and multiline lambdas as blocks."""


def _tagged_constructor(loader: yaml.Loader, tag_suffix: str, node: yaml.Node) -> Tagged:
    tag = tag_suffix if tag_suffix.startswith("!") else f"!{tag_suffix}"
    if isinstance(node, yaml.ScalarNode):
        return Tagged(tag, loader.construct_scalar(node))
    if isinstance(node, yaml.SequenceNode):
        return Tagged(tag, loader.construct_sequence(node, deep=True))
    if isinstance(node, yaml.MappingNode):
        return Tagged(tag, loader.construct_mapping(node, deep=True))
    return Tagged(tag, None)


def _tagged_representer(dumper: yaml.Dumper, data: Tagged) -> yaml.Node:
    val = data.value
    if isinstance(val, dict):
        return dumper.represent_mapping(data.tag, val)
    if isinstance(val, list):
        return dumper.represent_sequence(data.tag, val)
    text = "" if val is None else str(val)
    style = "|" if (data.tag == "!lambda" and "\n" in text) else None
    return dumper.represent_scalar(data.tag, text, style=style)


for _tag in ESPHOME_TAGS:
    EspHomeLoader.add_constructor(_tag, lambda loader, node, t=_tag: _tagged_constructor(loader, t, node))
EspHomeLoader.add_constructor("tag:yaml.org,2002:merge", lambda loader, node: "<<")
EspHomeDumper.add_representer(Tagged, _tagged_representer)


def load_yaml_doc(path: Path) -> dict[str, Any]:
    """Load the primary (last) YAML document in a file, skipping front-matter blocks."""
    text = path.read_text(encoding="utf-8")
    docs = [doc for doc in yaml.load_all(text, Loader=EspHomeLoader) if isinstance(doc, dict)]
    return docs[-1] if docs else {}


def deep_merge(base: dict[str, Any], override: dict[str, Any]) -> dict[str, Any]:
    """Recursively merge dictionaries, returning a new dict without mutating inputs."""
    merged = dict(base)
    for key, val in override.items():
        if key in merged and isinstance(merged[key], dict) and isinstance(val, dict):
            merged[key] = deep_merge(merged[key], val)
        else:
            merged[key] = val
    return merged


def include_info(entry: Any) -> tuple[str | None, dict[str, Any]]:
    """Extract (relative_path, vars_dict) from an `!include` entry."""
    if not isinstance(entry, Tagged) or entry.tag != "!include":
        return None, {}
    if isinstance(entry.value, str):
        return entry.value.replace("\\", "/"), {}
    if isinstance(entry.value, dict):
        rel = entry.value.get("file")
        vars_dict = entry.value.get("vars")
        return (
            rel.replace("\\", "/") if isinstance(rel, str) else None,
            vars_dict if isinstance(vars_dict, dict) else {},
        )
    return None, {}


def make_include(file_path: str, vars_dict: dict[str, Any] | None = None) -> Tagged:
    """Create a `!include` YAML node with optional `vars:`."""
    if vars_dict:
        return Tagged("!include", {"file": file_path, "vars": vars_dict})
    return Tagged("!include", file_path)


def normalize_package_path(rel_path: str, base_dir: Path, repo_root: Path) -> str:
    """Resolve a package `!include` path relative to `repo_root` POSIX-style."""
    if "${" in rel_path:
        return rel_path
    resolved = (base_dir / rel_path).resolve()
    try:
        return resolved.relative_to(repo_root.resolve()).as_posix()
    except ValueError:
        return rel_path


def extract_screen_dims_from_layout(layout_file: Path) -> tuple[str, str]:
    """Read `screen_width` and `screen_height` from a `gui/<W>x<H>.yaml` stub."""
    if not layout_file.is_file():
        return "320", "240"
    text = layout_file.read_text(encoding="utf-8")
    w_match = re.search(r"^\s*screen_width:\s*[\"']?(\d+)[\"']?", text, re.M)
    h_match = re.search(r"^\s*screen_height:\s*[\"']?(\d+)[\"']?", text, re.M)
    return (w_match.group(1) if w_match else "320", h_match.group(1) if h_match else "240")


def extract_screen_round_from_layout(layout_file: Path) -> bool:
    """Return True if a `gui/<layout>.yaml` stub declares `screen_round: "true"`."""
    if not layout_file.is_file():
        return False
    text = layout_file.read_text(encoding="utf-8")
    return bool(re.search(r"^\s*screen_round:\s*[\"']?true[\"']?", text, re.M | re.I))


@dataclass
class VirtualContext:
    """Collected metadata and feature flags extracted from a root device YAML."""

    device_name: str
    device_path: Path
    mode: str  # "lcd" or "epaper"
    packages: dict[Any, Any] = field(default_factory=dict)
    substitutions: dict[str, Any] = field(default_factory=dict)
    lvgl_pages: list[Any] = field(default_factory=list)
    sim_flags: set[str] = field(default_factory=set)
    has_combined_env: bool = False
    pressure_removed: bool = False
    imu_tiles: list[dict[str, str]] = field(default_factory=list)
    number_sensor_uids: list[str] = field(default_factory=list)
    remote_sensor_tiles: list[tuple[str, str]] = field(default_factory=list)
    epaper_remote_temps: list[str] = field(default_factory=list)
    has_climate: bool = False
    has_3d_printer: bool = False
    printer_3d_uid: str = "p3d"
    media_player_tiles: list[dict[str, Any]] = field(default_factory=list)
    light_tiles: list[dict[str, Any]] = field(default_factory=list)
    remote_light_tiles: list[str] = field(default_factory=list)
    has_mic: bool = False
    has_epaper_daily: bool = False
    has_epaper_ws: bool = False
    has_epaper_info: bool = False
    orig_model: str = "Virtual Device"
    orig_location: str = "Virtual"


def detect_display_mode(device_pkgs: dict[Any, Any], repo_root: Path) -> tuple[str, list[Path]]:
    """Determine whether the device targets `epaper` or `lcd`, returning board/display files."""
    board_files: list[Path] = []
    has_epaper = False
    has_lcd = False

    for key, val in device_pkgs.items():
        if key == "<<":
            continue
        rel, _ = include_info(val)
        if not rel or "${" in rel:
            continue
        candidate = (repo_root / rel).resolve()
        if rel.startswith("gui/epaper/"):
            has_epaper = True
        elif rel.startswith("gui/") and rel != "gui/5x5.yaml":
            has_lcd = True
        elif rel.startswith("board/") and not rel.startswith("board/extension/"):
            if rel.startswith("board/module/") and not Path(rel).name.startswith("display_"):
                continue
            if candidate.is_file():
                board_files.append(candidate)
                board_doc = load_yaml_doc(candidate)
                board_pkgs = board_doc.get("packages") or {}
                for b_val in board_pkgs.values():
                    b_rel, _ = include_info(b_val)
                    if b_rel and "gui/epaper/" in b_rel:
                        has_epaper = True

    if has_epaper:
        return "epaper", board_files
    if has_lcd:
        return "lcd", board_files
    raise ValueError("Device has no LVGL LCD or e-Paper GUI packages to virtualize.")


def inspect_sensor_removals(device_doc: dict[str, Any]) -> bool:
    """Return True if the device explicitly `!remove`s `pressure_local`."""
    for item in device_doc.get("sensor") or []:
        if isinstance(item, dict):
            id_val = item.get("id")
            if isinstance(id_val, Tagged) and id_val.tag == "!remove" and id_val.value == "pressure_local":
                return True
    return False


def detect_board_has_mic(merged_subs: dict[str, Any], repo_root: Path) -> bool:
    """Return True if the board's audio module includes `common_mic.yaml`."""
    feat_sub = merged_subs.get("feature") if isinstance(merged_subs.get("feature"), dict) else {}
    audio_sub = feat_sub.get("audio") if isinstance(feat_sub.get("audio"), dict) else {}
    mod_name = audio_sub.get("hardware_module") or merged_subs.get("feature_audio_module")
    if not mod_name:
        return False
    mod_path = repo_root / "board" / "module" / "audio" / str(mod_name)
    if not mod_path.is_file():
        return False
    return "common_mic.yaml" in mod_path.read_text(encoding="utf-8")


def build_virtual_context(
    device_path: Path,
    repo_root: Path,
    size_override: str | None,
) -> VirtualContext:
    """Parse a root device YAML + its board files and build the host translation context."""
    raw_doc = load_yaml_doc(device_path)
    raw_pkgs = raw_doc.get("packages") or {}
    mode, board_files = detect_display_mode(raw_pkgs, repo_root)

    # Merge substitutions in ESPHome order: board(s) -> device root.
    merged_subs: dict[str, Any] = {}
    for b_file in board_files:
        b_doc = load_yaml_doc(b_file)
        if isinstance(b_doc.get("substitutions"), dict):
            merged_subs = deep_merge(merged_subs, b_doc["substitutions"])
    if isinstance(raw_doc.get("substitutions"), dict):
        merged_subs = deep_merge(merged_subs, raw_doc["substitutions"])

    dev_subs = merged_subs.get("device") if isinstance(merged_subs.get("device"), dict) else {}
    orig_model = str(dev_subs.get("model") or device_path.stem)
    orig_location = str(dev_subs.get("location") or "Virtual")

    ctx = VirtualContext(
        device_name=device_path.stem,
        device_path=device_path,
        mode=mode,
        substitutions=merged_subs,
        pressure_removed=inspect_sensor_removals(raw_doc),
        has_mic=detect_board_has_mic(merged_subs, repo_root),
        orig_model=orig_model,
        orig_location=orig_location,
    )

    # Base host packages (same foundation as .host-sdl.yaml / .host-sdl-epaper.yaml).
    out_pkgs: dict[Any, Any] = {
        "logger": make_include("common/logger.yaml"),
        "ota": make_include("common/ota.yaml"),
        "restart": make_include("common/restart.yaml"),
        "status": make_include("common/status.yaml"),
        "time": make_include("common/time.yaml"),
        "board": make_include("board/host_sdl_epaper.yaml" if mode == "epaper" else "board/host_sdl.yaml"),
    }

    extra_pages: list[Any] = []
    extra_subs: dict[str, Any] = {}
    lcd_layout_file: Path | None = None

    for key, val in raw_pkgs.items():
        if key == "<<":
            continue
        rel, vars_dict = include_info(val)
        if not rel:
            continue
        norm = normalize_package_path(rel, repo_root, repo_root)

        if norm in SKIP_EXACT_PACKAGES:
            continue
        if norm in MODULE_LCD_PAGE_MAP:
            pages_spec, sim_flag, mod_subs = MODULE_LCD_PAGE_MAP[norm]
            ctx.sim_flags.add(sim_flag)
            extra_subs = deep_merge(extra_subs, mod_subs)
            if sim_flag == "lcd_kmeter":
                out_pkgs["dual_kmeter_ui"] = make_include("gui/pages/dual_kmeter/ui_sync.yaml")
            for pg_file, pg_id, pg_vars in pages_spec:
                pg_entry: dict[str, Any] = {"<<": make_include(pg_file, pg_vars)}
                if pg_id:
                    pg_entry["id"] = pg_id
                extra_pages.append(pg_entry)
            continue
        if any(norm.startswith(prefix) for prefix in SKIP_PREFIXES):
            continue

        # Hardware sensor-bound e-Paper Air Quality package -> swap to view-only page + mock values.
        if norm == "gui/epaper/pages/air_quality/main.yaml":
            ctx.sim_flags.add("epaper_airq")
            extra_pages.append(make_include("gui/epaper/pages/air_quality/page.yaml"))
            continue

        # Local speaker media_player tile -> swap to pure UI + host-sdl mock hooks.
        if norm == "gui/tiles/media_player/local.yaml":
            ui_vars = dict(vars_dict)
            has_mic_val = str(ui_vars.get("has_mic", "true" if ctx.has_mic else "false")).lower() == "true"
            ui_vars["has_mic"] = "true" if has_mic_val else "false"
            uid_val = str(ui_vars.get("uid", "tile_audio"))
            ui_vars["uid"] = uid_val
            ctx.media_player_tiles.append({"uid": uid_val, "has_mic": has_mic_val})
            out_pkgs[key] = make_include("gui/tiles/media_player/ui.yaml", ui_vars)
            continue

        # Local ESPHome light tile -> swap to pure UI + interactive host-sdl mock hooks.
        if norm == "gui/tiles/light/local.yaml":
            ui_vars = dict(vars_dict)
            uid_val = str(ui_vars.get("uid", "tile_light"))
            ui_vars["uid"] = uid_val
            ui_vars.setdefault("title", "LED Lys")
            ui_vars.setdefault("icon", "\U000F0335")
            ui_vars.setdefault("color_picker_mode", "both")
            ui_vars.pop("light_id", None)
            ctx.light_tiles.append({"uid": uid_val})
            out_pkgs[key] = make_include("gui/tiles/light/ui.yaml", ui_vars)
            continue

        out_pkgs[key] = val

        # Track GUI / sensor capabilities so host mock data satisfies every ID cleanly.
        if norm == "features/combined_env_sensors.yaml":
            ctx.has_combined_env = True
        elif norm.startswith("gui/") and norm.count("/") == 1 and norm != "gui/main.yaml":
            lcd_layout_file = repo_root / norm
        elif norm == "gui/functions/number_sensor.yaml" and vars_dict.get("uid"):
            ctx.number_sensor_uids.append(str(vars_dict["uid"]))
        elif norm == "gui/tiles/imu/local.yaml":
            ctx.imu_tiles.append(
                {
                    "uid": str(vars_dict.get("uid", "tile_imu")),
                    "roll": str(vars_dict.get("roll_sensor_id", "motion_roll")),
                    "pitch": str(vars_dict.get("pitch_sensor_id", "motion_pitch")),
                }
            )
        elif norm == "gui/tiles/climate/remote.yaml":
            ctx.has_climate = True
        elif norm == "gui/tiles/light/remote.yaml":
            ctx.remote_light_tiles.append(str(vars_dict.get("uid", "tile_light")))
        elif norm == "gui/tiles/sensor/remote.yaml" and vars_dict.get("uid"):
            ctx.remote_sensor_tiles.append((str(vars_dict["uid"]), str(vars_dict.get("entity_id", ""))))
        elif norm == "gui/pages/3d_printer/main.yaml":
            ctx.has_3d_printer = True
            if vars_dict.get("uid"):
                ctx.printer_3d_uid = str(vars_dict["uid"])
        elif norm == "gui/epaper/pages/temperature/remote.yaml" and vars_dict.get("uid"):
            ctx.epaper_remote_temps.append(str(vars_dict["uid"]))
        elif norm == "gui/epaper/pages/daily/main.yaml":
            ctx.has_epaper_daily = True
        elif norm == "gui/epaper/pages/weather_station/main.yaml":
            ctx.has_epaper_ws = True

    ctx.packages = out_pkgs
    if extra_subs:
        ctx.substitutions = deep_merge(extra_subs, ctx.substitutions)

    # Preserve root `lvgl: pages:` verbatim and detect inline page dependencies.
    raw_lvgl = raw_doc.get("lvgl") or {}
    root_pages = list(raw_lvgl.get("pages") or [])
    for pg in root_pages:
        if isinstance(pg, dict) and "<<" in pg:
            pg_rel, _ = include_info(pg["<<"])
            if pg_rel and "pages/climate/page.yaml" in pg_rel:
                ctx.has_climate = True
    ctx.lvgl_pages = root_pages + extra_pages

    # Apply display dimensions and host-safe substitution overrides.
    apply_host_substitutions(ctx, lcd_layout_file, size_override)

    if mode == "epaper":
        disp_page_info = (ctx.substitutions.get("display") or {}).get("page", {}).get("info", {})
        ctx.has_epaper_info = str(disp_page_info.get("skip", "false")).lower() != "true"

    return ctx


def apply_host_substitutions(
    ctx: VirtualContext,
    lcd_layout_file: Path | None,
    size_override: str | None,
) -> None:
    """Normalize substitutions for ESPHome `host` platform execution."""
    subs = ctx.substitutions
    common_sub = subs.get("common") if isinstance(subs.get("common"), dict) else {}
    common_sub["log_level"] = common_sub.get("log_level") or "DEBUG"
    subs["common"] = common_sub

    if ctx.mode == "lcd":
        if lcd_layout_file is not None:
            if "screen_width" not in subs or "screen_height" not in subs:
                w, h = extract_screen_dims_from_layout(lcd_layout_file)
                subs.setdefault("screen_width", w)
                subs.setdefault("screen_height", h)
            if "screen_round" not in subs and extract_screen_round_from_layout(lcd_layout_file):
                subs["screen_round"] = "true"
        subs.setdefault("screen_width", "320")
        subs.setdefault("screen_height", "240")
        if size_override:
            w, h = size_override.split("x", 1)
            subs["screen_width"] = w
            subs["screen_height"] = h
    else:
        subs.setdefault("panel_width", "200")
        subs.setdefault("panel_height", "200")
        if size_override:
            w, h = size_override.split("x", 1)
            subs["panel_width"] = w
            subs["panel_height"] = h
        disp_sub = subs.get("display") if isinstance(subs.get("display"), dict) else {}
        disp_sub["buffer_size"] = "50%"
        disp_sub["invert_every_5th"] = "false"
        subs["display"] = disp_sub

    dev_sub = subs.get("device") if isinstance(subs.get("device"), dict) else {}
    dev_sub["name"] = "host-sdl"
    dev_sub["location"] = ctx.orig_location
    dev_sub["ip_address"] = "192.168.68.61"
    dev_sub["rtc"] = "false"
    dev_sub["framework"] = {"type": "host"}
    dev_sub["screen"] = {"width": "${screen_width}", "height": "${screen_height}"}
    subs["device"] = dev_sub
    subs.setdefault("time_timezone", "Europe/Oslo")


def build_lcd_on_boot(ctx: VirtualContext, live: bool) -> list[dict[str, Any]]:
    """Build `esphome.on_boot` actions for LCD devices."""
    actions: list[dict[str, Any]] = [
        {
            "priority": -100,
            "then": [
                {"lvgl.widget.show": "lbl_wifi_status"},
                {"lvgl.widget.hide": "boot_screen"},
                {"script.execute": "lvgl_time_update"},
            ],
        }
    ]
    if live:
        return actions

    mock_then: list[dict[str, Any]] = []
    seed_lines: list[str] = [
        'if (!id(nordpool_prices_text).has_state() || id(nordpool_prices_text).state.empty()) {',
        '  id(nordpool_prices_text).publish_state("[82, 75, 68, 94, 135, 162, 140, 110, 88]");',
        '  id(nordpool_times_text).publish_state("[\'12\', \'13\', \'14\', \'15\', \'16\', \'17\', \'18\', \'19\', \'20\']");',
        '}',
        'if (!id(ha_weather_condition).has_state() || id(ha_weather_condition).state.empty()) {',
        '  id(ha_weather_condition).publish_state("partlycloudy");',
        '  id(ha_weather_temperature).publish_state("14.2");',
        '  id(ha_condition_today).publish_state("Delvis skyet");',
        '  id(ha_condition_0).publish_state("partlycloudy");',
        '  id(ha_weather_timestamp_0).publish_state("14:00");',
        '  id(ha_weather_temperature_0).publish_state(15.0f);',
        '  id(ha_condition_1).publish_state("sunny");',
        '  id(ha_weather_timestamp_1).publish_state("15:00");',
        '  id(ha_weather_temperature_1).publish_state(16.0f);',
        '  id(ha_condition_2).publish_state("cloudy");',
        '  id(ha_weather_timestamp_2).publish_state("16:00");',
        '  id(ha_weather_temperature_2).publish_state(14.0f);',
        '  id(ha_condition_3).publish_state("rainy");',
        '  id(ha_weather_timestamp_3).publish_state("17:00");',
        '  id(ha_weather_temperature_3).publish_state(12.0f);',
        '}',
    ]

    for uid in ctx.number_sensor_uids:
        lower = uid.lower()
        val = "4.2f" if "fridge" in lower else ("-18.5f" if "freezer" in lower else "21.8f")
        seed_lines.append(
            f'if (std::isnan(id({uid}_homeassistant).state)) id({uid}_homeassistant).publish_state({val});'
        )
    for uid, entity_id in ctx.remote_sensor_tiles:
        lower = f"{uid} {entity_id}".lower()
        val = "6.2f" if ("ute" in lower or "out" in lower) else "21.4f"
        seed_lines.append(
            f'if (std::isnan(id({uid}_ha_sensor).state)) id({uid}_ha_sensor).publish_state({val});'
        )
    if ctx.has_combined_env:
        seed_lines.append("id(temperature_simulated).publish_state(21.6f);")
        seed_lines.append("id(humidity_simulated).publish_state(44.0f);")
        if not ctx.pressure_removed:
            seed_lines.append("id(pressure_simulated).publish_state(1013.0f);")
    for imu in ctx.imu_tiles:
        seed_lines.append(f"id({imu['roll']}).publish_state(5.0f);")
        seed_lines.append(f"id({imu['pitch']}).publish_state(-3.0f);")

    mock_then.append({"lambda": Tagged("!lambda", "\n".join(seed_lines))})
    for imu in ctx.imu_tiles:
        mock_then.append({"script.execute": f"{imu['uid']}_update"})

    if ctx.has_climate:
        climate_lambda = "\n".join(
            [
                "id(climate_programmatic_update) = true;",
                "id(climate_mode) = 1;",
                "id(climate_action) = 1;",
                "id(climate_target_temp) = 22.5f;",
                "id(climate_current_temp) = 23.1f;",
                "id(climate_fan_mode) = 0;",
                "id(climate_swing_mode) = 4;",
                "lv_arc_set_range(id(climate_arc), 180, 300);",
                "id(climate_programmatic_update) = false;",
                "lv_obj_clear_flag(id(climate_btn_mode_heat), LV_OBJ_FLAG_HIDDEN);",
                "lv_obj_clear_flag(id(climate_btn_mode_cool), LV_OBJ_FLAG_HIDDEN);",
                "lv_obj_clear_flag(id(climate_btn_mode_auto), LV_OBJ_FLAG_HIDDEN);",
                "lv_obj_clear_flag(id(climate_btn_mode_fan_only), LV_OBJ_FLAG_HIDDEN);",
                "lv_obj_clear_flag(id(climate_btn_mode_dry), LV_OBJ_FLAG_HIDDEN);",
                "lv_obj_clear_flag(id(climate_fan_corner_btn), LV_OBJ_FLAG_HIDDEN);",
                "lv_obj_clear_flag(id(climate_btn_fan_auto), LV_OBJ_FLAG_HIDDEN);",
                "lv_obj_clear_flag(id(climate_btn_fan_quiet), LV_OBJ_FLAG_HIDDEN);",
                "lv_obj_clear_flag(id(climate_btn_fan_low), LV_OBJ_FLAG_HIDDEN);",
                "lv_obj_clear_flag(id(climate_btn_fan_medium), LV_OBJ_FLAG_HIDDEN);",
                "lv_obj_clear_flag(id(climate_btn_fan_high), LV_OBJ_FLAG_HIDDEN);",
                "lv_obj_clear_flag(id(climate_swing_corner_btn), LV_OBJ_FLAG_HIDDEN);",
                "lv_obj_clear_flag(id(climate_btn_swing_off), LV_OBJ_FLAG_HIDDEN);",
                "lv_obj_clear_flag(id(climate_btn_swing_on), LV_OBJ_FLAG_HIDDEN);",
            ]
        )
        mock_then.append({"lambda": Tagged("!lambda", climate_lambda)})
        mock_then.append({"script.execute": "climate_sync_state"})

    if "lcd_airq" in ctx.sim_flags:
        mock_then.extend(
            [
                {"lvgl.label.update": {"id": "lbl_temp_local_value", "text": "21.6"}},
                {"lvgl.label.update": {"id": "lbl_co2_value", "text": "542"}},
                {"lvgl.label.update": {"id": "lbl_pm1_value", "text": "2"}},
                {"lvgl.label.update": {"id": "lbl_pm25_value", "text": "4"}},
                {"lvgl.label.update": {"id": "lbl_pm10_value", "text": "7"}},
            ]
        )
    if "lcd_kmeter" in ctx.sim_flags:
        mock_then.extend(
            [
                {"script.execute": {"id": "update_tank_top", "current_temp": 75.6}},
                {"script.execute": {"id": "update_tank_bottom", "current_temp": 44.2}},
                {"script.execute": {"id": "update_tank_mix", "current_temp": 59.9}},
                {"script.execute": {"id": "set_tank_heating", "state": True}},
            ]
        )
    if "lcd_cc1101_async" in ctx.sim_flags or "lcd_cc1101_packet" in ctx.sim_flags:
        mock_then.extend(
            [
                {"lvgl.label.update": {"id": "lbl_water_consumption_value", "text": "248.63"}},
                {"lvgl.label.update": {"id": "lbl_water_meter_alarms_value", "text": "Ingen"}},
                {"lvgl.label.update": {"id": "lbl_water_meter_status_value", "text": "OK"}},
                {"lvgl.label.update": {"id": "lbl_water_meter_rssi_value", "text": "-67"}},
                {"lvgl.label.update": {"id": "lbl_frequency_value", "text": "868.95"}},
                {"lvgl.label.update": {"id": "lbl_modulation_value", "text": "2-FSK"}},
                {"lvgl.label.update": {"id": "lbl_tx_power_value", "text": "10"}},
                {"lvgl.label.update": {"id": "lbl_cc1101_packet", "text": "RX OK"}},
            ]
        )
    if "lcd_cc1101_packet" in ctx.sim_flags:
        mock_then.extend(
            [
                {"lvgl.label.update": {"id": "lbl_rssi_value", "text": "-71"}},
                {"lvgl.label.update": {"id": "lbl_lqi_value", "text": "4"}},
            ]
        )
    if ctx.has_3d_printer:
        mock_then.append(
            {
                "script.execute": {
                    "id": f"{ctx.printer_3d_uid}_sync_ui",
                    "printer_state": "ready",
                    "print_state": "printing",
                    "printer_msg": "Printer is ready",
                    "filename": "[Ext] [T] SeeedTRMNL EnclosurePrism [PLA] Wood DarkBrown 04@016.gcode",
                    "progress": 64,
                    "cur_layer": 142,
                    "tot_layer": 220,
                    "time_left": 47,
                    "eta_str": "kl. 21:18",
                    "nozzle_cur": 215,
                    "nozzle_tgt": 215,
                    "bed_cur": 60,
                    "bed_tgt": 60,
                    "spool_text": "3DJAKE | magicPLA Cotton Candy",
                    "spool_colors": "CA7942,C13E75",
                }
            }
        )
    for mp in ctx.media_player_tiles:
        uid = mp["uid"]
        mock_then.extend(
            [
                {"script.execute": {"id": f"{uid}_set_ui_volume", "vol": 70, "muted": False}},
                {"script.execute": {"id": f"{uid}_set_ui_boot_sound", "enabled": True}},
            ]
        )
        if mp["has_mic"]:
            mock_then.extend(
                [
                    {"script.execute": {"id": f"{uid}_set_ui_mic_mute", "muted": False}},
                    {"script.execute": {"id": f"{uid}_set_ui_sound_level", "enabled": True}},
                ]
            )
    for lt in ctx.light_tiles:
        uid = lt["uid"]
        mock_then.extend(
            [
                {
                    "lambda": Tagged(
                        "!lambda",
                        "\n".join(
                            [
                                f"id({uid}_supports_rgb) = true;",
                                f"id({uid}_supports_ct) = true;",
                                f"id({uid}_supports_brightness) = true;",
                                f"id({uid}_is_on) = true;",
                                f"id({uid}_brightness) = 75;",
                                f"id({uid}_hue) = 210.0f;",
                                f"id({uid}_sat) = 85.0f;",
                                f"id({uid}_kelvin) = 2900;",
                                f"id({uid}_min_kelvin) = 2000;",
                                f"id({uid}_max_kelvin) = 6500;",
                                f"id({uid}_active_ct) = false;",
                            ]
                        ),
                    )
                },
                {"script.execute": f"{uid}_sync_ui"},
            ]
        )
    for uid in ctx.remote_light_tiles:
        mock_then.extend(
            [
                {
                    "lambda": Tagged(
                        "!lambda",
                        "\n".join(
                            [
                                f"id({uid}_supports_rgb) = true;",
                                f"id({uid}_supports_ct) = true;",
                                f"id({uid}_supports_brightness) = true;",
                                f"id({uid}_is_on) = true;",
                                f"id({uid}_brightness) = 75;",
                                f"id({uid}_hue) = 205.0f;",
                                f"id({uid}_sat) = 80.0f;",
                                f"id({uid}_kelvin) = 3200;",
                                f"id({uid}_min_kelvin) = 2000;",
                                f"id({uid}_max_kelvin) = 6500;",
                                f"id({uid}_active_ct) = false;",
                                f"id({uid}_mode_kelvin) = false;",
                            ]
                        ),
                    )
                },
                {"script.execute": f"{uid}_sync_ui"},
            ]
        )

    actions.append({"priority": -200, "then": mock_then})
    return actions


def build_epaper_on_boot(ctx: VirtualContext, live: bool) -> list[dict[str, Any]]:
    """Build `esphome.on_boot` actions for e-Paper devices."""
    if live:
        return [
            {
                "priority": -150,
                "then": [
                    {"delay": "1500ms"},
                    {
                        "lambda": Tagged(
                            "!lambda",
                            "if (!id(initial_data_received)) {\n"
                            "  id(initial_data_received) = true;\n"
                            "  id(data_updated) = true;\n"
                            "}",
                        )
                    },
                    {"script.execute": "update_screen"},
                ],
            }
        ]

    lines: list[str] = [
        "id(initial_data_received) = true;",
        "id(data_updated) = true;",
    ]
    if ctx.has_combined_env:
        lines.append("id(temperature_simulated).publish_state(21.6f);")
        lines.append("id(humidity_simulated).publish_state(44.0f);")
        if not ctx.pressure_removed:
            lines.append("id(pressure_simulated).publish_state(1013.0f);")

    for uid in ctx.epaper_remote_temps:
        lines.extend(
            [
                f"id({uid}_sensor).publish_state(22.4f);",
                f'id(epaper_set_series_{uid}).execute("20.8,20.9,21.0,21.1,21.2,21.4,21.5,21.6,21.8,21.9,22.0,22.2,22.3,22.4,22.3,22.2,22.1,22.2,22.3,22.4");',
            ]
        )

    if ctx.has_epaper_daily:
        lines.extend(
            [
                "id(ep_temp_measured).publish_state(1.0f);",
                "id(ep_temp_forecast).publish_state(-2.5f);",
                "id(ep_weather_temp_0).publish_state(-2.7f);",
                "id(ep_weather_temp_1).publish_state(-3.1f);",
                "id(ep_weather_temp_2).publish_state(-3.5f);",
                "id(ep_weather_temp_3).publish_state(-3.6f);",
                "id(ep_weather_temp_4).publish_state(-3.6f);",
                'id(ep_weather_cond_now).publish_state("clear-night");',
                'id(ep_weather_cond_0).publish_state("cloudy");',
                'id(ep_weather_cond_1).publish_state("cloudy");',
                'id(ep_weather_cond_2).publish_state("cloudy");',
                'id(ep_weather_cond_3).publish_state("cloudy");',
                'id(ep_weather_cond_4).publish_state("cloudy");',
                'id(ep_weather_time_0).publish_state("21:00");',
                'id(ep_weather_time_1).publish_state("22:00");',
                'id(ep_weather_time_2).publish_state("23:00");',
                'id(ep_weather_time_3).publish_state("00:00");',
                'id(ep_weather_time_4).publish_state("01:00");',
                'id(ep_np_prices_text).publish_state("[97.95, 97.95, 97.95, 82.95, 82.95, 82.95, 82.95, 82.95, 82.95]");',
                'id(ep_np_times_text).publish_state("20:00,21:00,22:00,23:00,00:00,01:00,02:00,03:00,04:00");',
                'id(ep_fl_next).publish_state("Om 1 uke");',
                'id(ep_fl_today_types).publish_state("mat");',
                'id(ep_fl_next_types).publish_state("rest");',
                'id(ep_fl_restavfall).publish_state("04. Des");',
                'id(ep_fl_papir).publish_state("18. Des");',
                'id(ep_fl_glass).publish_state("11. Des");',
                'id(ep_fl_mat).publish_state("27. Nov");',
                'id(ep_bus_line_0).publish_state("- Seiersten");',
                'id(ep_bus_time_0).publish_state("20:16");',
                'id(ep_bus_line_1).publish_state("- Frogn");',
                'id(ep_bus_time_1).publish_state("20:29");',
                'id(ep_bus_line_2).publish_state("- Seiersten");',
                'id(ep_bus_time_2).publish_state("20:46");',
                'id(ep_car_pct).publish_state("78");',
                'id(ep_car_range).publish_state("312");',
            ]
        )

    if ctx.has_epaper_ws:
        lines.extend(
            [
                'id(ep_wh_condition_now).publish_state("clear-night");',
                'id(ep_wh_condition_next).publish_state("cloudy");',
                "id(graph_temp_ute_sensor).publish_state(1.1f);",
                'id(epaper_set_series_graph_temp_ute).execute("-0.4,-0.3,-0.5,-0.5,-0.3,0.0,-0.1,0.2,0.2,0.6,0.8,0.7,0.9,0.7,1.0,1.0,0.9,0.9,1.2,0.9,0.9,0.5,0.1,0.2,0.7,0.6,0.6,0.6,0.7,0.7,0.7,0.9,0.9,1.1,0.9,1.1");',
                "id(graph_temp_foran_sensor).publish_state(-1.4f);",
                'id(epaper_set_series_graph_temp_foran).execute("-2.9,-2.7,-2.8,-3.0,-2.9,-2.5,-2.5,-2.2,-2.3,-1.9,-1.8,-1.7,-1.5,-1.6,-1.4,-1.6,-1.7,-1.8,-1.4,-1.6,-1.7,-1.9,-2.0,-1.9,-1.6,-1.8,-1.7,-1.9,-1.8,-1.8,-1.8,-1.5,-1.5,-1.2,-1.4,-1.4");',
                "id(graph_temp_bak_sensor).publish_state(3.6f);",
                'id(epaper_set_series_graph_temp_bak).execute("2.1,2.1,1.8,1.9,2.3,2.5,2.4,2.5,2.8,3.1,3.3,3.1,3.4,3.1,3.4,3.6,3.4,3.5,3.8,3.4,3.5,2.8,2.2,2.3,3.0,3.0,3.0,3.0,3.1,3.1,3.2,3.4,3.4,3.5,3.3,3.6");',
            ]
        )

    then_actions: list[dict[str, Any]] = [
        {"delay": "300ms"},
        {"lambda": Tagged("!lambda", "\n".join(lines))},
    ]

    if "epaper_airq" in ctx.sim_flags:
        aq_labels = [
            ("lbl_ep_aq_pm1", "2.4"),
            ("lbl_ep_aq_pm25", "4.1"),
            ("lbl_ep_aq_pm4", "5.2"),
            ("lbl_ep_aq_pm10", "6.8"),
            ("lbl_ep_aq_co2", "542"),
            ("lbl_ep_aq_voc", "118"),
            ("lbl_ep_aq_nox", "1"),
        ]
        for lbl_id, text_val in aq_labels:
            then_actions.append({"lvgl.label.update": {"id": lbl_id, "text": text_val}})

    if ctx.has_epaper_info:
        disp_info = (ctx.substitutions.get("display") or {}).get("page", {}).get("info", {})
        if str(disp_info.get("show_battery_pct", "false")).lower() == "true":
            then_actions.append({"lvgl.label.update": {"id": "lbl_ep_info_bat_pct", "text": "87%"}})
        if str(disp_info.get("show_battery_volt", "false")).lower() == "true":
            then_actions.append({"lvgl.label.update": {"id": "lbl_ep_info_bat_volt", "text": "4.04V"}})
        if str(disp_info.get("show_temp", "false")).lower() == "true":
            then_actions.append({"lvgl.label.update": {"id": "lbl_ep_info_temp", "text": "21.6 °C"}})
        if str(disp_info.get("show_humidity", "false")).lower() == "true":
            then_actions.append({"lvgl.label.update": {"id": "lbl_ep_info_hum", "text": "44.0 %"}})
        if str(disp_info.get("show_sd", "false")).lower() == "true":
            then_actions.append({"lvgl.label.update": {"id": "lbl_ep_info_sd", "text": "oppdaget"}})

    then_actions.extend(
        [
            {"delay": "200ms"},
            {"lvgl.widget.hide": "epaper_boot_overlay"},
            {"script.execute": "go_home"},
            {"script.execute": "update_screen"},
        ]
    )
    return [{"priority": -160, "then": then_actions}]


def build_sensor_section(ctx: VirtualContext) -> list[dict[str, Any]]:
    """Build host sensor definitions, simulated env sources, and IMU template sensors."""
    sensors: list[dict[str, Any]] = [{"id": Tagged("!remove", "cpu_temperature")}]

    if ctx.has_combined_env:
        sensors.extend(
            [
                {
                    "platform": "template",
                    "id": "temperature_simulated",
                    "name": "Temperature Simulated",
                    "unit_of_measurement": "°C",
                    "device_class": "temperature",
                    "state_class": "measurement",
                    "accuracy_decimals": 2,
                    "entity_category": "diagnostic",
                    "disabled_by_default": True,
                    "update_interval": "15s",
                    "lambda": Tagged("!lambda", "return 21.6f;"),
                },
                {
                    "platform": "template",
                    "id": "humidity_simulated",
                    "name": "Humidity Simulated",
                    "unit_of_measurement": "%",
                    "device_class": "humidity",
                    "state_class": "measurement",
                    "accuracy_decimals": 1,
                    "entity_category": "diagnostic",
                    "disabled_by_default": True,
                    "update_interval": "15s",
                    "lambda": Tagged("!lambda", "return 44.0f;"),
                },
                {
                    "id": Tagged("!extend", "temperature_local"),
                    "sources": [{"source": "temperature_simulated"}],
                },
                {
                    "id": Tagged("!extend", "humidity_local"),
                    "sources": [{"source": "humidity_simulated"}],
                },
            ]
        )
        if ctx.pressure_removed:
            sensors.append({"id": Tagged("!remove", "pressure_local")})
        else:
            sensors.extend(
                [
                    {
                        "platform": "template",
                        "id": "pressure_simulated",
                        "name": "Pressure Simulated",
                        "unit_of_measurement": "hPa",
                        "device_class": "atmospheric_pressure",
                        "state_class": "measurement",
                        "accuracy_decimals": 1,
                        "entity_category": "diagnostic",
                        "disabled_by_default": True,
                        "update_interval": "15s",
                        "lambda": Tagged("!lambda", "return 1013.0f;"),
                    },
                    {
                        "id": Tagged("!extend", "pressure_local"),
                        "sources": [{"source": "pressure_simulated"}],
                    },
                ]
            )

    seen_imu_ids: set[str] = set()
    for imu in ctx.imu_tiles:
        for sid, val, label in (
            (imu["roll"], "5.0f", "Simulated Roll"),
            (imu["pitch"], "-3.0f", "Simulated Pitch"),
        ):
            if sid in seen_imu_ids:
                continue
            seen_imu_ids.add(sid)
            sensors.append(
                {
                    "platform": "template",
                    "id": sid,
                    "name": label,
                    "internal": True,
                    "update_interval": "5s",
                    "lambda": Tagged("!lambda", f"return {val};"),
                }
            )

    return sensors


def build_binary_sensor_section(ctx: VirtualContext) -> list[dict[str, Any]]:
    """Keep display awake via `presence_detected` and map SDL arrow keys to page nav."""
    bsensors: list[dict[str, Any]] = [
        {
            "id": Tagged("!extend", "presence_detected"),
            "lambda": Tagged("!lambda", "return true;"),
        }
    ]
    if ctx.mode == "epaper":
        bsensors.extend(
            [
                {
                    "id": Tagged("!extend", "btn_a"),
                    "on_press": [
                        {"lvgl.page.previous": {"animation": "NONE", "time": "0ms"}},
                        {"script.execute": "update_screen"},
                    ],
                },
                {
                    "id": Tagged("!extend", "btn_b"),
                    "on_press": [
                        {"lvgl.page.show": {"id": "${display.home_page}", "animation": "NONE", "time": "0ms"}},
                        {"script.execute": "update_screen"},
                    ],
                },
                {
                    "id": Tagged("!extend", "btn_c"),
                    "on_press": [
                        {"lvgl.page.next": {"animation": "NONE", "time": "0ms"}},
                        {"script.execute": "update_screen"},
                    ],
                },
            ]
        )
    else:
        bsensors.extend(
            [
                {"id": Tagged("!extend", "btn_a"), "on_press": ["lvgl.page.previous"]},
                {"id": Tagged("!extend", "btn_b"), "on_press": [{"script.execute": "go_home"}]},
                {"id": Tagged("!extend", "btn_c"), "on_press": ["lvgl.page.next"]},
            ]
        )
    return bsensors


def generate_host_config(
    ctx: VirtualContext,
    live: bool,
    debug_outline: bool = False,
    hardware_rotation: bool = False,
) -> dict[str, Any]:
    """Assemble the complete virtualized host-sdl YAML configuration dictionary."""
    on_time_script = "epaper_refresh_status" if ctx.mode == "epaper" else "lvgl_time_update"

    out: dict[str, Any] = {
        "packages": ctx.packages,
        "substitutions": ctx.substitutions,
        "esphome": {
            "comment": f"{ctx.orig_model} @ {ctx.orig_location} (virtual {ctx.device_name})",
            "name": "host-sdl",
            "friendly_name": "host-sdl",
            "area": "${device.location}",
            "on_boot": build_epaper_on_boot(ctx, live) if ctx.mode == "epaper" else build_lcd_on_boot(ctx, live),
        },
        "api": {
            "id": "component_api",
            "reboot_timeout": "0s",
            "encryption": {"key": Tagged("!secret", "homeassistant_api")},
        },
        "wifi": Tagged("!remove", None),
        "time": [
            {"id": Tagged("!remove", "time_homeassistant")},
            {
                "platform": "host",
                "id": "time_homeassistant",
                "timezone": "${time_timezone}",
                "on_time_sync": [{"script.execute": on_time_script}],
                **(
                    {}
                    if ctx.mode == "epaper"
                    else {
                        "on_time": [
                            {
                                "minutes": "*",
                                "seconds": 0,
                                "then": [{"script.execute": "lvgl_time_update"}],
                            }
                        ]
                    }
                ),
            },
        ],
        "sensor": build_sensor_section(ctx),
        "binary_sensor": build_binary_sensor_section(ctx),
    }

    mock_scripts: list[dict[str, Any]] = []
    for mp in ctx.media_player_tiles:
        uid = mp["uid"]
        mock_scripts.append(
            {
                "id": Tagged("!extend", f"{uid}_apply_volume"),
                "then": [
                    {
                        "script.execute": {
                            "id": f"{uid}_set_ui_volume",
                            "vol": Tagged("!lambda", "return vol;"),
                            "muted": False,
                        }
                    }
                ],
            }
        )
        if mp["has_mic"]:
            mock_scripts.append(
                {
                    "id": Tagged("!extend", f"{uid}_apply_mic_mute"),
                    "then": [
                        {
                            "script.execute": {
                                "id": f"{uid}_set_ui_mic_mute",
                                "muted": Tagged("!lambda", "return enabled;"),
                            }
                        }
                    ],
                }
            )
    for lt in ctx.light_tiles:
        uid = lt["uid"]
        mock_scripts.extend(
            [
                {
                    "id": Tagged("!extend", f"{uid}_refresh_ui"),
                    "then": [{"script.execute": f"{uid}_sync_ui"}],
                },
                {
                    "id": Tagged("!extend", f"{uid}_apply_toggle"),
                    "then": [
                        {"lambda": Tagged("!lambda", f"id({uid}_is_on) = !id({uid}_is_on);")},
                        {"script.execute": f"{uid}_sync_ui"},
                    ],
                },
                {
                    "id": Tagged("!extend", f"{uid}_apply_brightness"),
                    "then": [
                        {
                            "lambda": Tagged(
                                "!lambda",
                                f"id({uid}_brightness) = std::max(0, std::min(100, pct)); id({uid}_is_on) = (pct > 0);",
                            )
                        },
                        {"script.execute": f"{uid}_sync_ui"},
                    ],
                },
                {
                    "id": Tagged("!extend", f"{uid}_apply_hs"),
                    "then": [
                        {
                            "lambda": Tagged(
                                "!lambda",
                                f"id({uid}_hue) = hue; id({uid}_sat) = sat; id({uid}_active_ct) = false; id({uid}_is_on) = true;",
                            )
                        },
                        {"script.execute": f"{uid}_sync_ui"},
                    ],
                },
                {
                    "id": Tagged("!extend", f"{uid}_apply_kelvin"),
                    "then": [
                        {
                            "lambda": Tagged(
                                "!lambda",
                                f"id({uid}_kelvin) = kelvin; id({uid}_active_ct) = true; id({uid}_is_on) = true;",
                            )
                        },
                        {"script.execute": f"{uid}_sync_ui"},
                    ],
                },
            ]
        )
    if mock_scripts:
        out["script"] = mock_scripts

    lvgl_cfg: dict[str, Any] = {}
    if debug_outline:
        lvgl_cfg["debug_outline"] = True

    if str(ctx.substitutions.get("screen_round", "false")).lower() == "true":
        w = int(str(ctx.substitutions.get("screen_width", "240")))
        h = int(str(ctx.substitutions.get("screen_height", "240")))
        outline_w = max(w, h) // 2
        lvgl_cfg.setdefault("top_layer", {}).setdefault("widgets", []).append(
            {
                "obj": {
                    "id": "host_sdl_round_bezel_mask",
                    "align": "CENTER",
                    "width": w,
                    "height": h,
                    "radius": "CIRCLE",
                    "bg_opa": "TRANSP",
                    "border_width": 1,
                    "border_color": "0x00FF00",
                    "border_opa": "60%",
                    "outline_width": outline_w,
                    "outline_color": "0x000000",
                    "outline_opa": "85%",
                    "pad_all": 0,
                    "clickable": False,
                    "scrollable": False,
                }
            }
        )

    if ctx.mode == "epaper" and not hardware_rotation:
        # Render upright on the desktop monitor (logical screen_width x screen_height, LVGL rotation 0)
        # while keeping substitutions display.rotation intact for layout & bezel nav placement.
        lvgl_cfg["rotation"] = 0
        out["display"] = [
            {
                "id": Tagged("!extend", "display_eink"),
                "dimensions": {
                    "width": "${screen_width}",
                    "height": "${screen_height}",
                },
            }
        ]

    if ctx.lvgl_pages:
        lvgl_cfg["pages"] = ctx.lvgl_pages

    if lvgl_cfg:
        out["lvgl"] = lvgl_cfg

    return out


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("device", help="Device YAML filename or stem (e.g. m5s-c3se-4d0a70)")
    parser.add_argument("--repo", type=Path, default=Path(__file__).resolve().parents[2], help="Repository root")
    parser.add_argument("--out", type=Path, default=None, help="Output generated YAML path")
    parser.add_argument("--size", default=None, help="Explicit panel/screen WxH override (e.g. 320x240)")
    parser.add_argument("--live", "--no-mock", action="store_true", dest="live", help="Skip offline mock values")
    parser.add_argument("--debug-outline", action="store_true", help="Enable lvgl.debug_outline: true")
    parser.add_argument(
        "--hardware-rotation",
        action="store_true",
        help="Keep physical panel orientation and LVGL rotation on host SDL instead of rotating upright",
    )
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    args = parse_args(argv)
    repo_root = args.repo.resolve()

    if args.size and not re.match(r"^\d+x\d+$", args.size):
        print(f"ERROR: Invalid --size '{args.size}' (expected <width>x<height>)", file=sys.stderr)
        return 1

    dev_arg = args.device[:-5] if args.device.endswith(".yaml") else args.device
    device_path = repo_root / f"{dev_arg}.yaml"
    if not device_path.is_file():
        print(f"ERROR: Device file not found: {device_path}", file=sys.stderr)
        return 1

    out_path = args.out.resolve() if args.out else (repo_root / ".host-sdl-device.yaml")

    try:
        ctx = build_virtual_context(device_path, repo_root, args.size)
    except ValueError as exc:
        print(f"ERROR: {device_path.name}: {exc}", file=sys.stderr)
        return 1

    doc = generate_host_config(
        ctx,
        args.live,
        debug_outline=args.debug_outline,
        hardware_rotation=args.hardware_rotation,
    )
    header = (
        f"# AUTO-GENERATED by tools/host_sdl/virtualize_device.py — DO NOT COMMIT\n"
        f"# Source device: {device_path.name} ({ctx.mode.upper()})\n\n"
    )
    rendered = yaml.dump(doc, Dumper=EspHomeDumper, sort_keys=False, allow_unicode=True, width=120)
    # PyYAML renders Tagged('!remove', None) as '!remove null' and quotes '<<' as string key.
    rendered = rendered.replace("!remove null", "!remove").replace("!remove ''", "!remove")
    rendered = re.sub(r"^([ \t-]*)['\"]<<['\"]:", r"\1<<:", rendered, flags=re.M)
    out_path.write_text(header + rendered, encoding="utf-8")

    dims = (
        f"{ctx.substitutions.get('panel_width')}x{ctx.substitutions.get('panel_height')}"
        if ctx.mode == "epaper"
        else f"{ctx.substitutions.get('screen_width')}x{ctx.substitutions.get('screen_height')}"
    )
    rot_info = f", rot={'hardware' if args.hardware_rotation else 'upright'}" if ctx.mode == "epaper" else ""
    print(
        f"Virtualized {device_path.name} -> {out_path.name} "
        f"(mode={ctx.mode}, size={dims}{rot_info}, mock={'off' if args.live else 'on'}, "
        f"debug_outline={'on' if args.debug_outline else 'off'})"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
