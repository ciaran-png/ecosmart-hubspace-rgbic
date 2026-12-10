"""Light platform: the strip's 20 segments as one addressable light.

Frame (one per tick, only while driving is on):
  AF | 01 | len16 (big-endian) | 00 | 20 records of (segment, R, G, B, warm, cool) | XOR of every byte before
"""

import esphome.codegen as cg
from esphome.components import light, uart
import esphome.config_validation as cv
from esphome.const import CONF_NUM_LEDS, CONF_OUTPUT_ID

DEPENDENCIES = ["uart"]

CONF_FRAME_INTERVAL = "frame_interval"
NUM_SEGMENTS = 20

ecosmart_rgbic_ns = cg.esphome_ns.namespace("ecosmart_rgbic")
EcoSmartRGBICLight = ecosmart_rgbic_ns.class_(
    "EcoSmartRGBICLight", light.AddressableLight, uart.UARTDevice
)

CONFIG_SCHEMA = light.ADDRESSABLE_LIGHT_SCHEMA.extend(
    {
        cv.GenerateID(CONF_OUTPUT_ID): cv.declare_id(EcoSmartRGBICLight),
        # The strip has exactly 20 segments. The key exists so the partition platform can check ranges.
        cv.Optional(CONF_NUM_LEDS, default=NUM_SEGMENTS): cv.int_range(
            min=NUM_SEGMENTS, max=NUM_SEGMENTS
        ),
        # The stock radio sends about 40 frames a second. 25 ms here gave a measured 39 per second.
        cv.Optional(CONF_FRAME_INTERVAL, default="25ms"): cv.All(
            cv.positive_time_period_milliseconds,
            cv.Range(
                min=cv.TimePeriod(milliseconds=15), max=cv.TimePeriod(milliseconds=200)
            ),
        ),
    }
).extend(uart.UART_DEVICE_SCHEMA)

FINAL_VALIDATE_SCHEMA = uart.final_validate_device_schema(
    "ecosmart_rgbic", baud_rate=115200, require_tx=True
)


async def to_code(config):
    var = cg.new_Pvariable(config[CONF_OUTPUT_ID])
    await light.register_light(var, config)
    await cg.register_component(var, config)
    await uart.register_uart_device(var, config)
    cg.add(var.set_frame_interval(config[CONF_FRAME_INTERVAL]))
