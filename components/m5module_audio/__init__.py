import esphome.codegen as cg
from esphome.components import i2c
import esphome.config_validation as cv
from esphome.const import CONF_ID
from esphome.types import ConfigType

CODEOWNERS = []
DEPENDENCIES = ["i2c"]
AUTO_LOAD = []
MULTI_CONF = True

CONF_M5MODULE_AUDIO_ID = "m5module_audio_id"
CONF_HEADPHONE_MODE = "headphone_mode"
CONF_MIC_ENABLE = "mic_enable"

m5module_audio_ns = cg.esphome_ns.namespace("m5module_audio")
M5ModuleAudio = m5module_audio_ns.class_(
    "M5ModuleAudio", cg.PollingComponent, i2c.I2CDevice
)

HeadphoneMode = m5module_audio_ns.enum("HeadphoneMode")
HEADPHONE_MODES = {
    "ctia": HeadphoneMode.HEADPHONE_MODE_CTIA,
    "omtp": HeadphoneMode.HEADPHONE_MODE_OMTP,
}

CONFIG_SCHEMA = (
    cv.Schema(
        {
            cv.GenerateID(): cv.declare_id(M5ModuleAudio),
            cv.Optional(CONF_HEADPHONE_MODE, default="ctia"): cv.enum(
                HEADPHONE_MODES, lower=True
            ),
            cv.Optional(CONF_MIC_ENABLE, default=True): cv.boolean,
        }
    )
    .extend(cv.polling_component_schema("500ms"))
    .extend(i2c.i2c_device_schema(0x33))
)


async def to_code(config: ConfigType) -> None:
    var = cg.new_Pvariable(config[CONF_ID])
    await cg.register_component(var, config)
    await i2c.register_i2c_device(var, config)
    cg.add(var.set_headphone_mode(config[CONF_HEADPHONE_MODE]))
    cg.add(var.set_mic_enable(config[CONF_MIC_ENABLE]))
