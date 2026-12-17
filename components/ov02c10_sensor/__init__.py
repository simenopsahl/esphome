from pathlib import Path

from esphome.bundle import add_bundle_file
from esphome.components import esp32
import esphome.config_validation as cv

DEPENDENCIES = ["esp32"]

IDF_COMPONENT_PATH = (
    Path(__file__).resolve().parent.parent.parent / "idf_components" / "ov02c10"
)


def _register_bundle_files(config):
    if IDF_COMPONENT_PATH.is_dir():
        for path in sorted(IDF_COMPONENT_PATH.rglob("*")):
            if path.is_file():
                add_bundle_file(path)
    return config


CONFIG_SCHEMA = cv.All(cv.Schema({}), _register_bundle_files)


async def to_code(config):
    esp32.add_idf_component(name="ov02c10", path=str(IDF_COMPONENT_PATH))
