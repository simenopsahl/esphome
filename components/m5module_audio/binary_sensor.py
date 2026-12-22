import esphome.codegen as cg
from esphome.components import binary_sensor
import esphome.config_validation as cv
from esphome.const import DEVICE_CLASS_PLUG, ENTITY_CATEGORY_DIAGNOSTIC
from esphome.types import ConfigType

from . import CONF_M5MODULE_AUDIO_ID, M5ModuleAudio

DEPENDENCIES = ["m5module_audio"]

CONFIG_SCHEMA = binary_sensor.binary_sensor_schema(
    device_class=DEVICE_CLASS_PLUG,
    entity_category=ENTITY_CATEGORY_DIAGNOSTIC,
).extend(
    {
        cv.GenerateID(CONF_M5MODULE_AUDIO_ID): cv.use_id(M5ModuleAudio),
    }
)


async def to_code(config: ConfigType) -> None:
    hub = await cg.get_variable(config[CONF_M5MODULE_AUDIO_ID])
    var = await binary_sensor.new_binary_sensor(config)
    cg.add(hub.set_headphone_binary_sensor(var))
