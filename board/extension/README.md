# Board Extensions

Bus and port definitions (`i2c:`, `uart:`, `tca9548a:`, `adc:`) connecting physical board pins in [`../pins/`](../pins/) to standard bus IDs used by [`../module/`](../module/).

Keeping bus creation separate from modules allows any sensor unit to move between Grove, HAT, M-BUS, Port ABC, or a PaHub multiplexer channel via a single substitution override in the root device YAML.

## Extension Packages

| File | Bus / Component IDs Created | Pin Source / Purpose |
| :--- | :--- | :--- |
| [`internal_i2c.yaml`](internal_i2c.yaml) | `i2c_internal` | Onboard internal I2C (`pin.int.i2c.*`) |
| [`grove_i2c.yaml`](grove_i2c.yaml) | `i2c_grove` | Standard Grove Port A (`pin.ext.i2c.grove.*`) |
| [`hat_i2c.yaml`](hat_i2c.yaml) | `i2c_hat` | StickC / Atom HAT header (`pin.ext.i2c.hat.*`) |
| [`mbus_i2c.yaml`](mbus_i2c.yaml) | `i2c_mbus` | Core / Fire / CoreS3 M-BUS (`pin.ext.mbus.p17`, `p18`) |
| [`port_abc_i2c.yaml`](port_abc_i2c.yaml) | `i2c_port_abc` | Atom Port ABC expansion base (`pin.ext.i2c.port_abc.*`) |
| [`unit_pa_hub.yaml`](unit_pa_hub.yaml) | `multiplex_pa_hub`, `i2c_pa_hub_c0`..`c5` | TCA9548A 6-channel I2C hub (default parent: `i2c_grove`) |
| [`stamp_grove_breakout.yaml`](stamp_grove_breakout.yaml) | `ic2_grove_1`..`ic2_grove_6`, `bat_adc` | Multi-port Stamp Grove breakout buses + battery ADC |
| [`grove_uart.yaml`](grove_uart.yaml) | `uart_grove` (`baud_rate: ${extension.uart.grove.baud_rate}`) | Grove UART (`pin.ext.uart.grove.*`) |
| [`hat_uart.yaml`](hat_uart.yaml) | `uart_hat` (`baud_rate: ${extension.uart.hat.baud_rate}`) | HAT UART (`pin.ext.uart.hat.*`) |
| [`mbus_uart.yaml`](mbus_uart.yaml) | `uart_mbus` (`baud_rate: ${extension.uart.mbus.baud_rate}`) | M-BUS UART (`pin.ext.uart.mbus.*`) |
| [`port_abc_uart.yaml`](port_abc_uart.yaml) | `uart_port_abc` | Port ABC UART (`pin.ext.uart.port_abc.*`) |
| [`alt_uart.yaml`](alt_uart.yaml) | `uart_alt` | Alternate UART (`pin.ext.uart.alt.*`) |
| [`module_extport.yaml`](module_extport.yaml) | *(reserved)* | M5Stack Core ExtPort placeholder |

---

## Examples: Assigning Non-Standard Buses & Pins to Modules

Modules default to `i2c_grove` / `${pin.ext.gpio.grove.in}` (or `i2c_mbus` / `uart_mbus` for Core stack modules). Override them cleanly in the root device YAML under `substitutions:`:

### 1. Assigning a Module to `i2c_hat` (`m5s-atom-s3-lite-953844.yaml`)

When a board has both a Grove port (`unit_env_iii`) and a HAT port (`unit_tvoc`), route the HAT-attached unit to `i2c_hat`:

```yaml
packages:
  board: !include board/m5stack_atom_s3_lite.yaml
  hat: !include board/extension/hat_i2c.yaml
  grove: !include board/extension/grove_i2c.yaml
  env_iii: !include board/module/unit_env_iii.yaml
  tvoc: !include board/module/unit_tvoc.yaml

substitutions:
  module:
    tvoc_i2c_bus: i2c_hat   # Defaults to i2c_grove; move unit_tvoc onto HAT bus
```

### 2. Sharing Port ABC I2C + GPIO (`m5s-atom-s3-lite-b63eb8.yaml`)

Route multiple I2C units onto `i2c_port_abc` and remap a GPIO sensor onto Port ABC's input pin:

```yaml
packages:
  board: !include board/m5stack_atom_s3_lite.yaml
  extension: !include board/extension/port_abc_i2c.yaml
  env_iv: !include board/module/unit_env_iv.yaml
  tmos: !include board/module/unit_tmos_pir.yaml
  pir: !include board/module/unit_pir.yaml

substitutions:
  module:
    env_i2c_bus: i2c_port_abc
    tmos_i2c_bus: i2c_port_abc
    pir_in_pin: ${pin.ext.gpio.port_abc.in}
```

### 3. Routing Sensors Behind a TCA9548A PaHub (`m5s-stickc-plus2-9a09b0.yaml`)

Use [`unit_pa_hub.yaml`](unit_pa_hub.yaml) when connecting multiple devices that share the same I2C address (`0x76`/`0x66`) or split across hub channels (`i2c_pa_hub_c0`..`c5`):

```yaml
packages:
  board: !include board/m5stack_stickc_plus2.yaml
  grove: !include board/extension/grove_i2c.yaml
  multiplexer: !include board/extension/unit_pa_hub.yaml
  kmeter_0: !include
    file: board/module/unit_kmeteriso.yaml
    vars:
      # Or use !-prefixed custom components directly on i2c_id: i2c_pa_hub_c0
```

You can also move the PaHub itself onto another parent bus via `multiplexer_i2c_bus: i2c_hat` (defaults to `i2c_grove`).

### 4. Tuning Shared Pins or Bus Frequency

All I2C extension packages expose `shared` (`allow_other_uses`) and `frequency` under `substitutions: extension.i2c.<bus>`:

```yaml
substitutions:
  extension:
    i2c:
      grove:
        shared: "true"
        frequency: 100kHz
```
