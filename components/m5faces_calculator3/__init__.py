from esphome import automation, pins
import esphome.codegen as cg
from esphome.components import i2c, key_provider
import esphome.config_validation as cv
from esphome.const import (
    CONF_ID,
    CONF_INTERRUPT_PIN,
    CONF_ON_KEY,
    CONF_TRIGGER_ID,
)

DEPENDENCIES = ["i2c"]
AUTO_LOAD = ["key_provider"]
MULTI_CONF = True

m5faces_calculator3_ns = cg.esphome_ns.namespace("m5faces_calculator3")
M5FacesCalculator3 = m5faces_calculator3_ns.class_(
    "M5FacesCalculator3", key_provider.KeyProvider, cg.Component, i2c.I2CDevice
)
M5FacesCalculator3KeyTrigger = m5faces_calculator3_ns.class_(
    "M5FacesCalculator3KeyTrigger", automation.Trigger.template(cg.uint8)
)

CONF_M5FACES_CALCULATOR3_ID = "m5faces_calculator3_id"
CONF_POLL_INTERVAL = "poll_interval"

CONFIG_SCHEMA = (
    cv.Schema(
        {
            cv.GenerateID(): cv.declare_id(M5FacesCalculator3),
            cv.Optional(CONF_INTERRUPT_PIN): pins.gpio_input_pin_schema,
            cv.Optional(
                CONF_POLL_INTERVAL, default="50ms"
            ): cv.positive_time_period_milliseconds,
            cv.Optional(CONF_ON_KEY): automation.validate_automation(
                {
                    cv.GenerateID(CONF_TRIGGER_ID): cv.declare_id(
                        M5FacesCalculator3KeyTrigger
                    ),
                }
            ),
        }
    )
    .extend(cv.COMPONENT_SCHEMA)
    .extend(i2c.i2c_device_schema(0x08))
)


async def to_code(config):
    var = cg.new_Pvariable(config[CONF_ID])
    await cg.register_component(var, config)
    await i2c.register_i2c_device(var, config)

    if CONF_INTERRUPT_PIN in config:
        pin = await cg.gpio_pin_expression(config[CONF_INTERRUPT_PIN])
        cg.add(var.set_interrupt_pin(pin))

    cg.add(var.set_poll_interval(config[CONF_POLL_INTERVAL]))

    for conf in config.get(CONF_ON_KEY, []):
        trigger = cg.new_Pvariable(conf[CONF_TRIGGER_ID], var)
        await automation.build_automation(trigger, [(cg.uint8, "x")], conf)
