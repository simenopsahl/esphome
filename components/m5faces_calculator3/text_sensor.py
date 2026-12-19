import esphome.codegen as cg
from esphome.components import text_sensor
import esphome.config_validation as cv

from . import CONF_M5FACES_CALCULATOR3_ID, M5FacesCalculator3

DEPENDENCIES = ["m5faces_calculator3"]

CONFIG_SCHEMA = text_sensor.text_sensor_schema().extend(
    {
        cv.GenerateID(CONF_M5FACES_CALCULATOR3_ID): cv.use_id(M5FacesCalculator3),
    }
)


async def to_code(config):
    var = await text_sensor.new_text_sensor(config)
    parent = await cg.get_variable(config[CONF_M5FACES_CALCULATOR3_ID])
    cg.add(parent.set_last_key_sensor(var))
