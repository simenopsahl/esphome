#!/usr/bin/env python3
"""Auto-populate ESPHome Device Builder dashboard labels in .device-builder.json.

Reads YAML frontmatter `labels: [...]` from each root device YAML and every local
package it includes (via `!include` / `!include_dir_*`), normalizes raw chip/tag
names into category-colored canonical labels, and updates `.device-builder.json`.

Usage:
    python tools/sync_device_labels.py                                     # dry-run all root devices
    python tools/sync_device_labels.py --check-unmapped                    # dry-run + unmapped tag check
    python tools/sync_device_labels.py --apply                             # backup & update all devices
    python tools/sync_device_labels.py --apply --prune-unused              # full sync + prune unused labels
    python tools/sync_device_labels.py m5s-c3se-e93464                     # single device (dry-run + provenance)
    python tools/sync_device_labels.py m5s-c3se-e93464.yaml --apply        # single device (apply)
    python tools/sync_device_labels.py m5s-c3se-e93464 m5s-coreink-9fc390  # multiple devices (space-separated)
    python tools/sync_device_labels.py m5s-c3se-e93464,m5s-coreink-9fc390  # multiple devices (comma-separated)
    python tools/sync_device_labels.py --device m5s-c3se-e93464 --device m5s-coreink-9fc390
"""

from __future__ import annotations

import argparse
from collections import Counter, defaultdict
from dataclasses import dataclass, field
import json
import os
from pathlib import Path
import re
import shutil
import sys
import tempfile
import time
from typing import Any
import uuid

import yaml

REPO_ROOT = Path(__file__).resolve().parent.parent
DB_PATH = REPO_ROOT / ".device-builder.json"

# Category definitions: (category_name, hex_color, ordered canonical labels)
CATEGORIES: list[tuple[str, str, list[str]]] = [
    (
        "Platform / Memory",
        "#9333ea",
        ["esp32", "esp32s3", "esp32p4", "esp32c6", "esp32c3", "esp8266", "psram"],
    ),
    (
        "HMI",
        "#84cc16",
        [
            "display",
            "LCD",
            "OLED",
            "ePaper",
            "Touch",
            "camera",
            "speaker",
            "microphone",
            "Button",
            "RGB",
        ],
    ),
    (
        "Sensors",
        "#0ea5e9",
        [
            "IMU",
            "Environment",
            "Air Quality",
            "Presence",
            "Distance",
            "Illuminance",
            "Hall",
        ],
    ),
    (
        "Connectivity",
        "#f59e0b",
        ["Radio", "IR", "Ethernet", "UART", "BLE Proxy"],
    ),
    (
        "System / Features",
        "#64748b",
        ["RTC", "Battery", "LVGL", "Voice", "tflite"],
    ),
]

LABEL_META: dict[str, tuple[str, str, int]] = {}
for _cat_idx, (_cat_name, _color, _labels) in enumerate(CATEGORIES):
    for _lbl_idx, _lbl in enumerate(_labels):
        LABEL_META[_lbl] = (_cat_name, _color, _cat_idx * 100 + _lbl_idx)

# Raw frontmatter tag (lowercased) -> canonical label
RAW_TO_CANONICAL: dict[str, str] = {
    # Platform / Memory
    "esp32": "esp32",
    "esp32s3": "esp32s3",
    "esp32p4": "esp32p4",
    "esp32c6": "esp32c6",
    "esp32c3": "esp32c3",
    "esp8266": "esp8266",
    "psram": "psram",
    # HMI
    "display": "display",
    "lcd": "LCD",
    "st7102": "LCD",
    "st7121": "LCD",
    "st7123": "LCD",
    "st7789v": "LCD",
    "st7789p3": "LCD",
    "st7789t3": "LCD",
    "st7735": "LCD",
    "ili9342": "LCD",
    "ili9881c": "LCD",
    "gc9107": "LCD",
    "dsi": "LCD",
    "mipi_dsi": "LCD",
    "oled": "OLED",
    "sh1107": "OLED",
    "epaper": "ePaper",
    "touch": "Touch",
    "touchscreen": "Touch",
    "cst3530": "Touch",
    "cst816d": "Touch",
    "gt911": "Touch",
    "camera": "camera",
    "mipi_csi": "camera",
    "esp32_camera": "camera",
    "gc0308": "camera",
    "ov3660": "camera",
    "ov5640": "camera",
    "ov02c10": "camera",
    "sc2356": "camera",
    "speaker": "speaker",
    "aw88298": "speaker",
    "pcm5102a": "speaker",
    "microphone": "microphone",
    "es7210": "microphone",
    "msm381a3729h9bpc": "microphone",
    "sound_level": "microphone",
    "gpio_input": "Button",
    "gpio_button": "Button",
    "button": "Button",
    "switch": "Button",
    "rgb": "RGB",
    "sk6812": "RGB",
    "ws2812": "RGB",
    "rmt_led": "RGB",
    "led": "RGB",
    "light": "RGB",
    # Sensors
    "imu": "IMU",
    "mpu6050": "IMU",
    "bmi270": "IMU",
    "mpu6886": "IMU",
    "lsm6ds3tr-c": "IMU",
    "qmi8658": "IMU",
    "bmm150": "IMU",
    "magnetometer": "IMU",
    "motion": "IMU",
    "environment": "Environment",
    "temperature": "Environment",
    "humidity": "Environment",
    "pressure": "Environment",
    "sht30": "Environment",
    "sht40": "Environment",
    "qmp6988": "Environment",
    "bme280": "Environment",
    "bme688": "Environment",
    "bmp280": "Environment",
    "mlx90614": "Environment",
    "kmeter": "Environment",
    "climate": "Environment",
    "air_quality": "Air Quality",
    "co2": "Air Quality",
    "voc": "Air Quality",
    "particulates": "Air Quality",
    "scd40": "Air Quality",
    "pmsa003": "Air Quality",
    "sen55": "Air Quality",
    "sgp30": "Air Quality",
    "mq5": "Air Quality",
    "combusible_gas": "Air Quality",
    "combustible_gas": "Air Quality",
    "presence": "Presence",
    "pir": "Presence",
    "sths34pf80": "Presence",
    "distance": "Distance",
    "vl53l0x": "Distance",
    "vl53l1x": "Distance",
    "rcwl-9620": "Distance",
    "illuminance": "Illuminance",
    "bh1750": "Illuminance",
    "ltr553": "Illuminance",
    "a3144e": "Hall",
    "hall": "Hall",
    # Connectivity
    "radio": "Radio",
    "cc1101": "Radio",
    "wmbus": "Radio",
    "infrared": "IR",
    "ir": "IR",
    "ethernet": "Ethernet",
    "uart": "UART",
    # System / Features
    "rtc": "RTC",
    "bm8563": "RTC",
    "rx8130ce": "RTC",
    "rx8025t": "RTC",
    "pcf8563": "RTC",
    "battery": "Battery",
    "lvgl": "LVGL",
    "voice_assistant": "Voice",
    "micro_wake_word": "Voice",
    "tflite": "tflite",
}

DROPPED_TAGS: set[str] = {
    "i2c",
    "spi",
    "i2s",
    "i2s_audio",
    "gpio",
    "extension",
    "audio",
    "es8311",
    "es8388",
    "m5pm1",
    "m5ioe1",
    "tca9548a",
    "jc1060p470",
    "jc4832w535",
    "jc4880p443",
    "host",
    "sdl",
    "virtual",
    "simulated",
    "media_player",
}

FRONTMATTER_RE = re.compile(r"\A(.*?)\r?\n---[ \t]*(?:\r?\n|\Z)", re.DOTALL)
EXPR_RE = re.compile(r"\$\{\s*([^}]+?)\s*\}")
DEFAULT_RE = re.compile(r"^(.+?)\s*\|\s*default\s*\(\s*(.+?)\s*\)\s*$")
DIR_INCLUDE_TAGS = {
    "!include_dir_named",
    "!include_dir_list",
    "!include_dir_merge_named",
    "!include_dir_merge_list",
}
HEX_UUID_RE = re.compile(r"^[0-9a-f]{32}$")


@dataclass
class IncludeDirective:
    kind: str  # "file" or "dir"
    target: str
    condition: str | None = None
    vars: dict[str, Any] = field(default_factory=dict)


@dataclass
class ParsedFile:
    path: Path
    labels: list[str]
    substitutions: dict[str, Any]
    includes: list[IncludeDirective]


class ESPHomeLoader(yaml.SafeLoader):
    """Permissive YAML loader that records ESPHome !include directives without resolving them."""

    def __init__(self, stream: str) -> None:
        super().__init__(stream)
        self.directives: list[IncludeDirective] = []

    def construct_mapping(self, node: yaml.MappingNode, deep: bool = False) -> dict[Any, Any]:
        mapping: dict[Any, Any] = {}
        for key_node, value_node in node.value:
            key = self.construct_object(key_node, deep=deep)
            val = self.construct_object(value_node, deep=deep)
            try:
                hash(key)
            except TypeError:
                key = str(key)
            # Duplicate keys (e.g. multiple `<<:` entries under `packages:`) are valid in ESPHome.
            mapping[key] = val
        return mapping


def _construct_include(loader: ESPHomeLoader, node: yaml.Node) -> IncludeDirective | None:
    if isinstance(node, yaml.ScalarNode):
        target = loader.construct_scalar(node)
        directive = IncludeDirective(kind="file", target=str(target))
        loader.directives.append(directive)
        return directive
    if isinstance(node, yaml.MappingNode):
        data = loader.construct_mapping(node, deep=True)
        target = data.get("file")
        if target is None:
            return None
        cond = data.get("condition")
        vars_map = data.get("vars") if isinstance(data.get("vars"), dict) else {}
        directive = IncludeDirective(
            kind="file",
            target=str(target),
            condition=None if cond is None else str(cond),
            vars=vars_map,
        )
        loader.directives.append(directive)
        return directive
    return None


def _construct_include_dir(loader: ESPHomeLoader, node: yaml.Node) -> IncludeDirective | None:
    if isinstance(node, yaml.ScalarNode):
        target = loader.construct_scalar(node)
        directive = IncludeDirective(kind="dir", target=str(target))
        loader.directives.append(directive)
        return directive
    return None


def _construct_unknown_tag(loader: ESPHomeLoader, tag_suffix: str, node: yaml.Node) -> Any:
    if isinstance(node, yaml.ScalarNode):
        return loader.construct_scalar(node)
    if isinstance(node, yaml.SequenceNode):
        return loader.construct_sequence(node, deep=True)
    if isinstance(node, yaml.MappingNode):
        return loader.construct_mapping(node, deep=True)
    return None


ESPHomeLoader.add_constructor("tag:yaml.org,2002:merge", lambda loader, node: "<<")
ESPHomeLoader.add_constructor("!include", _construct_include)
for _tag in DIR_INCLUDE_TAGS:
    ESPHomeLoader.add_constructor(_tag, _construct_include_dir)
ESPHomeLoader.add_multi_constructor("!", _construct_unknown_tag)


_FILE_CACHE: dict[Path, ParsedFile] = {}
_DIR_CACHE: dict[Path, list[Path]] = {}
_NORM_CACHE: dict[Path, Path] = {}


def _norm(path: Path) -> Path:
    cached = _NORM_CACHE.get(path)
    if cached is not None:
        return cached
    out = Path(os.path.normpath(os.path.abspath(path)))
    _NORM_CACHE[path] = out
    return out


def parse_yaml_file(path: Path) -> ParsedFile:
    resolved = _norm(path)
    cached = _FILE_CACHE.get(resolved)
    if cached is not None:
        return cached

    text = resolved.read_text(encoding="utf-8", errors="replace")
    labels: list[str] = []
    body = text

    fm_match = FRONTMATTER_RE.match(text)
    if fm_match:
        fm_text = fm_match.group(1)
        body = text[fm_match.end() :]
        try:
            fm_data = yaml.safe_load(fm_text)
        except yaml.YAMLError:
            fm_data = None
        if isinstance(fm_data, dict) and isinstance(fm_data.get("labels"), list):
            labels = [str(item).strip() for item in fm_data["labels"] if str(item).strip()]

    loader = ESPHomeLoader(body)
    try:
        doc = loader.get_single_data()
    except yaml.YAMLError as exc:
        print(f"WARNING: YAML parse error in {_rel(resolved)}: {exc}", file=sys.stderr)
        doc = None
    finally:
        loader.dispose()

    subs: dict[str, Any] = {}
    if isinstance(doc, dict) and isinstance(doc.get("substitutions"), dict):
        subs = doc["substitutions"]

    # Record only directives reachable from top-level `packages:` or nested structures
    # (filtering out stray includes like non-package sensor snippets still works well,
    # and we skip external URLs when resolving).
    parsed = ParsedFile(
        path=resolved,
        labels=labels,
        substitutions=subs,
        includes=list(loader.directives),
    )
    _FILE_CACHE[resolved] = parsed
    return parsed


def list_dir_yamls(directory: Path) -> list[Path]:
    resolved = _norm(directory)
    cached = _DIR_CACHE.get(resolved)
    if cached is not None:
        return cached
    if not resolved.is_dir():
        _DIR_CACHE[resolved] = []
        return []
    files = sorted(
        _norm(p)
        for p in resolved.iterdir()
        if p.is_file() and p.suffix in (".yaml", ".yml") and not p.name.startswith(".")
    )
    _DIR_CACHE[resolved] = files
    return files


def merge_defaults(target: dict[str, Any], defaults: dict[str, Any]) -> bool:
    """Recursively fill missing keys in `target` from `defaults`. Returns True if modified."""
    changed = False
    for key, val in defaults.items():
        if key not in target:
            target[key] = _deep_copy_simple(val)
            changed = True
        elif isinstance(target[key], dict) and isinstance(val, dict):
            if merge_defaults(target[key], val):
                changed = True
    return changed


def _deep_copy_simple(val: Any) -> Any:
    if isinstance(val, dict):
        return {k: _deep_copy_simple(v) for k, v in val.items()}
    if isinstance(val, list):
        return [_deep_copy_simple(v) for v in val]
    if isinstance(val, IncludeDirective):
        return val
    return val


def lookup_sub(subs: dict[str, Any], expr: str) -> tuple[bool, Any]:
    expr = expr.strip()
    # Quoted string literal
    if (expr.startswith('"') and expr.endswith('"')) or (
        expr.startswith("'") and expr.endswith("'")
    ):
        return True, expr[1:-1]
    if expr in subs:
        return True, subs[expr]
    parts = expr.split(".")
    cur: Any = subs
    for part in parts:
        if isinstance(cur, dict) and part in cur:
            cur = cur[part]
        else:
            return False, None
    return True, cur


def eval_expr(expr: str, subs: dict[str, Any]) -> str | None:
    expr = expr.strip()
    default_val: str | None = None
    dm = DEFAULT_RE.match(expr)
    if dm:
        var_part = dm.group(1).strip()
        def_part = dm.group(2).strip()
        ok_def, def_resolved = lookup_sub(subs, def_part)
        default_val = str(def_resolved) if ok_def and def_resolved is not None else def_part.strip("\"'")
        expr = var_part

    ok, val = lookup_sub(subs, expr)
    if not ok or val is None:
        return default_val
    if isinstance(val, bool):
        return "true" if val else "false"
    if isinstance(val, (str, int, float)):
        s = str(val)
        # Recursively expand simple embedded ${...}
        if "${" in s:
            return expand_string(s, subs, depth=1)
        return s
    return default_val


def expand_string(text: str, subs: dict[str, Any], depth: int = 0) -> str | None:
    if depth > 4:
        return None
    unresolved = False

    def _repl(m: re.Match[str]) -> str:
        nonlocal unresolved
        res = eval_expr(m.group(1), subs)
        if res is None:
            unresolved = True
            return m.group(0)
        return res

    out = EXPR_RE.sub(_repl, text)
    if unresolved or "${" in out:
        return None
    return out


def is_truthy(val: Any) -> bool:
    if isinstance(val, bool):
        return val
    if isinstance(val, (int, float)):
        return val != 0
    if isinstance(val, str):
        return val.strip().lower() in ("true", "1", "yes", "on")
    return False


def eval_condition(cond_str: str, subs: dict[str, Any]) -> bool:
    s = cond_str.strip()
    if "${" in s:
        expanded = expand_string(s, subs)
        if expanded is None:
            return False
        return is_truthy(expanded)
    return is_truthy(s)


def _is_external_target(target: str) -> bool:
    return "://" in target or target.startswith("github://")


@dataclass
class DeviceResult:
    filename: str
    canonical_labels: list[str]
    provenance: dict[str, list[str]]  # canonical -> list of "raw (relpath)"
    unmapped_raw: list[tuple[str, str]]  # (raw_tag, relpath)
    visited_files: list[Path]


def _rel(path: Path) -> str:
    try:
        return _norm(path).relative_to(_norm(REPO_ROOT)).as_posix()
    except ValueError:
        return str(path)


def resolve_device(root_yaml: Path) -> DeviceResult:
    root_parsed = parse_yaml_file(root_yaml)
    subs: dict[str, Any] = _deep_copy_simple(root_parsed.substitutions)
    visited: dict[Path, ParsedFile] = {root_parsed.path: root_parsed}

    # Fixed-point traversal so root substitutions take precedence over package defaults
    # while conditional includes inside board/*.yaml still see root flags (and defaults).
    for _ in range(5):
        prev_count = len(visited)
        subs_changed = False

        # Snapshot currently visited files
        for pf in list(visited.values()):
            for directive in pf.includes:
                if _is_external_target(directive.target):
                    continue
                if directive.condition is not None and not eval_condition(directive.condition, subs):
                    continue
                expanded = expand_string(directive.target, subs)
                if expanded is None:
                    continue
                target_path = _norm(pf.path.parent / expanded)
                if directive.kind == "dir":
                    candidates = list_dir_yamls(target_path)
                else:
                    if target_path in visited:
                        candidates = [target_path]
                    elif target_path in _FILE_CACHE:
                        candidates = [target_path]
                    else:
                        candidates = [target_path] if target_path.is_file() else []

                for cand in candidates:
                    if cand not in visited:
                        cand_parsed = parse_yaml_file(cand)
                        visited[cand] = cand_parsed
                        if merge_defaults(subs, cand_parsed.substitutions):
                            subs_changed = True

        if len(visited) == prev_count and not subs_changed:
            break

    provenance: dict[str, list[str]] = defaultdict(list)
    unmapped: list[tuple[str, str]] = []
    canonical_set: set[str] = set()

    for path, pf in visited.items():
        rel = _rel(path)
        for raw in pf.labels:
            key = raw.strip().lower()
            if key in DROPPED_TAGS:
                continue
            canon = RAW_TO_CANONICAL.get(key)
            if canon is None:
                unmapped.append((raw, rel))
                continue
            canonical_set.add(canon)
            entry = f"{raw} ({rel})"
            if entry not in provenance[canon]:
                provenance[canon].append(entry)

    # Inferred labels from included package paths
    gui_dir = _norm(REPO_ROOT / "gui")
    ble_proxy_path = _norm(REPO_ROOT / "bluetooth" / "bluetooth_proxy.yaml")

    for path in visited:
        if gui_dir in path.parents:
            canonical_set.add("LVGL")
            entry = f"<inferred> ({_rel(path)})"
            if entry not in provenance["LVGL"]:
                provenance["LVGL"].append(entry)
                break

    if ble_proxy_path in visited:
        ok_ble, ble_val = lookup_sub(subs, "device_config.bluetooth_enabled")
        ble_enabled = True if not ok_ble else is_truthy(ble_val)
        if ble_enabled:
            canonical_set.add("BLE Proxy")
            provenance["BLE Proxy"].append(f"<inferred> ({_rel(ble_proxy_path)})")

    ordered = sorted(canonical_set, key=lambda lbl: LABEL_META[lbl][2])
    return DeviceResult(
        filename=root_yaml.name,
        canonical_labels=ordered,
        provenance=dict(provenance),
        unmapped_raw=unmapped,
        visited_files=sorted(visited.keys()),
    )


def get_root_devices() -> list[Path]:
    return sorted(
        _norm(p)
        for p in REPO_ROOT.glob("*.yaml")
        if p.is_file() and not p.name.startswith(".") and p.name != "secrets.yaml"
    )


def load_db() -> dict[str, Any]:
    if not DB_PATH.is_file():
        return {"_labels": []}
    return json.loads(DB_PATH.read_text(encoding="utf-8"))


def save_db_atomic(data: dict[str, Any]) -> Path:
    backup = DB_PATH.with_suffix(DB_PATH.suffix + ".bak")
    if DB_PATH.is_file():
        shutil.copy2(DB_PATH, backup)

    fd, tmp_name = tempfile.mkstemp(dir=str(DB_PATH.parent), prefix=".device-builder.", suffix=".tmp")
    tmp_path = Path(tmp_name)
    try:
        with os.fdopen(fd, "w", encoding="utf-8", newline="\n") as fh:
            json.dump(data, fh, indent=2, ensure_ascii=False)
            fh.write("\n")
        os.replace(tmp_path, DB_PATH)
    except Exception:
        if tmp_path.exists():
            tmp_path.unlink(missing_ok=True)
        raise
    return backup


def plan_db_updates(
    db: dict[str, Any],
    results: list[DeviceResult],
    prune_unused: bool,
) -> tuple[dict[str, Any], dict[str, str], list[str], list[str]]:
    existing_labels: list[dict[str, Any]] = list(db.get("_labels", []))
    by_lower: dict[str, dict[str, Any]] = {}
    new_catalog: list[dict[str, Any]] = []

    for entry in existing_labels:
        name = str(entry.get("name", "")).strip()
        if not name:
            continue
        cloned = dict(entry)
        by_lower[name.lower()] = cloned
        new_catalog.append(cloned)

    used_canonical: set[str] = set()
    for res in results:
        used_canonical.update(res.canonical_labels)

    ordered_used = sorted(used_canonical, key=lambda lbl: LABEL_META[lbl][2])
    name_to_id: dict[str, str] = {}
    created_names: list[str] = []
    updated_names: list[str] = []

    for canon in ordered_used:
        _, color, _ = LABEL_META[canon]
        existing = by_lower.get(canon.lower())
        if existing is not None:
            old_id = existing.get("id", "")
            if not isinstance(old_id, str) or not HEX_UUID_RE.match(old_id):
                old_id = uuid.uuid4().hex
                existing["id"] = old_id
            if existing.get("name") != canon or existing.get("color") != color:
                existing["name"] = canon
                existing["color"] = color
                updated_names.append(canon)
            name_to_id[canon] = old_id
        else:
            new_id = uuid.uuid4().hex
            new_entry = {"id": new_id, "name": canon, "color": color}
            new_catalog.append(new_entry)
            by_lower[canon.lower()] = new_entry
            name_to_id[canon] = new_id
            created_names.append(canon)

    new_db = dict(db)
    for res in results:
        ids = [name_to_id[lbl] for lbl in res.canonical_labels]
        existing_dev = new_db.get(res.filename)
        if isinstance(existing_dev, dict):
            dev_copy = dict(existing_dev)
            if ids:
                dev_copy["labels"] = ids
            else:
                dev_copy.pop("labels", None)
            new_db[res.filename] = dev_copy
        elif ids:
            new_db[res.filename] = {"labels": ids}

    if prune_unused:
        assigned_ids: set[str] = set()
        for key, val in new_db.items():
            if not key.startswith("_") and isinstance(val, dict):
                assigned_ids.update(val.get("labels", []))
        new_catalog = [entry for entry in new_catalog if entry.get("id") in assigned_ids]

    # Sort catalog cleanly by category order, keeping any custom/unmanaged entries at the end
    def _cat_sort_key(entry: dict[str, Any]) -> tuple[int, str]:
        name = str(entry.get("name", ""))
        if name in LABEL_META:
            return (LABEL_META[name][2], name.lower())
        return (9999, name.lower())

    new_catalog.sort(key=_cat_sort_key)
    new_db["_labels"] = new_catalog
    return new_db, name_to_id, created_names, updated_names


def resolve_target_devices(raw_specs: list[str]) -> list[Path]:
    """Expand space-/comma-separated device names into validated root YAML paths."""
    resolved: list[Path] = []
    seen: set[Path] = set()
    missing: list[str] = []

    for spec in raw_specs:
        for token in spec.split(","):
            name = token.strip()
            if not name:
                continue
            filename = name if name.endswith((".yaml", ".yml")) else f"{name}.yaml"
            path = _norm(REPO_ROOT / filename)
            if not path.is_file():
                missing.append(filename)
                continue
            if path not in seen:
                seen.add(path)
                resolved.append(path)

    if missing:
        print(f"ERROR: Device file(s) not found: {', '.join(missing)}", file=sys.stderr)
        raise SystemExit(1)

    return resolved


def print_provenance(res: DeviceResult) -> None:
    print(f"\nDevice: {res.filename} ({len(res.visited_files)} files scanned)")
    print(f"Labels ({len(res.canonical_labels)}): {', '.join(res.canonical_labels)}")
    if res.canonical_labels:
        print("Provenance:")
        for lbl in res.canonical_labels:
            cat, color, _ = LABEL_META[lbl]
            srcs = ", ".join(res.provenance.get(lbl, []))
            print(f"  [{cat:17s} {color}] {lbl:12s} <- {srcs}")
    if res.unmapped_raw:
        print("Unmapped raw tags:")
        for raw, rel in res.unmapped_raw:
            print(f"  {raw!r} in {rel}")


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument(
        "devices",
        nargs="*",
        metavar="DEVICE",
        help="Optional target device name(s) or .yaml filename(s) (space- or comma-separated).",
    )
    parser.add_argument(
        "--device",
        action="append",
        default=[],
        metavar="FILE",
        help="Target a specific root device YAML (repeatable; also accepts comma-separated names).",
    )
    parser.add_argument("--apply", action="store_true", help="Write updated labels to .device-builder.json (with .bak backup).")
    parser.add_argument(
        "--provenance",
        action="store_true",
        help="Show per-label source file provenance (auto-enabled when 1-5 target devices are specified).",
    )
    parser.add_argument("--check-unmapped", action="store_true", help="Report raw frontmatter labels not in mapping or drop list.")
    parser.add_argument("--prune-unused", action="store_true", help="Remove labels from _labels that are not assigned to any device (full sync only).")
    args = parser.parse_args()

    raw_targets = [*args.devices, *args.device]
    is_targeted = bool(raw_targets)

    if is_targeted and args.prune_unused:
        print("ERROR: --prune-unused requires a full sync across all devices.", file=sys.stderr)
        return 1

    t0 = time.perf_counter()

    if is_targeted:
        target_devices = resolve_target_devices(raw_targets)
    else:
        target_devices = get_root_devices()

    results = [resolve_device(p) for p in target_devices]
    elapsed = time.perf_counter() - t0

    db = load_db()
    new_db, _name_to_id, created, updated = plan_db_updates(db, results, prune_unused=args.prune_unused)

    counts: Counter[str] = Counter()
    missing_mcu: list[str] = []
    mcu_labels = {"esp32", "esp32s3", "esp32p4", "esp32c6", "esp32c3", "esp8266"}
    unmapped_all: dict[str, set[str]] = defaultdict(set)

    for res in results:
        counts.update(res.canonical_labels)
        if not (mcu_labels & set(res.canonical_labels)):
            missing_mcu.append(res.filename)
        for raw, rel in res.unmapped_raw:
            unmapped_all[raw].add(rel)

    scope_str = f"{len(results)} targeted device(s)" if is_targeted else f"{len(results)} root devices"
    print(f"Scanned {scope_str} ({len(_FILE_CACHE)} unique YAML files) in {elapsed:.2f}s")
    print(f"Mode: {'APPLY' if args.apply else 'DRY-RUN'}{' (partial sync)' if is_targeted else ''}")
    print(f"Catalog changes: {len(created)} created, {len(updated)} recolored/renamed, {len(new_db['_labels'])} total labels")
    if created:
        print(f"  Created: {', '.join(created)}")
    if updated:
        print(f"  Updated: {', '.join(updated)}")

    show_provenance = args.provenance or (is_targeted and len(results) <= 5)

    if show_provenance:
        for res in results:
            print_provenance(res)
    else:
        print("\n=== LABEL SUMMARY ===")
        for cat_name, color, labels in CATEGORIES:
            active = [f"{lbl} ({counts[lbl]})" for lbl in labels if counts[lbl] > 0]
            if active:
                print(f"  {cat_name:18s} {color}: {', '.join(active)}")

        print("\n=== PER-DEVICE LABELS ===")
        for res in results:
            print(f"  {res.filename:36s}: {', '.join(res.canonical_labels)}")

    if missing_mcu:
        print(f"\nWARNING: Devices missing MCU label ({len(missing_mcu)}): {', '.join(missing_mcu)}")
    else:
        print("\nMCU check: all devices have an MCU label.")

    if args.check_unmapped:
        if unmapped_all:
            print(f"\nUNMAPPED TAGS ({len(unmapped_all)}):")
            for raw in sorted(unmapped_all):
                files = ", ".join(sorted(unmapped_all[raw])[:4])
                more = f" (+{len(unmapped_all[raw]) - 4} more)" if len(unmapped_all[raw]) > 4 else ""
                print(f"  {raw!r}: {files}{more}")
        else:
            print("Unmapped tag check: 0 unmapped tags.")

    if args.apply:
        backup = save_db_atomic(new_db)
        print(f"\nBackup saved to: {backup}")
        print(f"Updated: {DB_PATH}")
        print("NOTE: Restart ESPHome Device Builder so it reloads .device-builder.json cleanly.")
    else:
        print("\nDry-run only; no files modified. Re-run with --apply to update .device-builder.json.")

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
