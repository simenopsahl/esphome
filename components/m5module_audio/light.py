import esphome.codegen as cg
from esphome.components import light
import esphome.config_validation as cv
from esphome.const import CONF_OUTPUT_ID
from esphome.types import ConfigType

from . import CONF_M5MODULE_AUDIO_ID, M5ModuleAudio, m5module_audio_ns

DEPENDENCIES = ["m5module_audio"]

M5ModuleAudioLight = m5module_audio_ns.class_(
    "M5ModuleAudioLight", light.AddressableLight
)

CONFIG_SCHEMA = light.ADDRESSABLE_LIGHT_SCHEMA.extend(
    {
        cv.GenerateID(CONF_OUTPUT_ID): cv.declare_id(M5ModuleAudioLight),
        cv.GenerateID(CONF_M5MODULE_AUDIO_ID): cv.use_id(M5ModuleAudio),
    }
)


async def to_code(config: ConfigType) -> None:
    hub = await cg.get_variable(config[CONF_M5MODULE_AUDIO_ID])
    var = cg.new_Pvariable(config[CONF_OUTPUT_ID])
    await light.register_light(var, config)
    await cg.register_component(var, config)
    cg.add(var.set_parent(hub))
