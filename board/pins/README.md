# Board Pins

Physical GPIO assignments for every board variant, separated from functional YAML code so extensions (`board/extension/`), peripherals (`board/module/`), and boards share uniform semantic names.

Each file in `board/pins/` defines **only `substitutions: pin: ...`** (no ESPHome components).

---

## Semantic `${pin...}` Namespace

| Namespace | Purpose | Examples |
| :--- | :--- | :--- |
| `${pin.int.i2c.*}` | Onboard internal I2C bus (`sda`, `scl`, `int`, optional `rst`) | `${pin.int.i2c.sda}`, `${pin.int.i2c.scl}` |
| `${pin.int.spi.*}` | Onboard SPI bus & display/SD/radio pins | `${pin.int.spi.clk}`, `${pin.int.spi.disp.cs}`, `${pin.int.spi.disp.dc}`, `${pin.int.spi.card.cs}` |
| `${pin.touch.*}` | Capacitive/resistive touch interrupts and resets | `${pin.touch.int}`, `${pin.touch.rst}` |
| `${pin.cam.*}` | DVP / MIPI camera data, sync, clock, power, reset | `${pin.cam.y2}`..`y9`, `${pin.cam.vs}`, `${pin.cam.hs}`, `${pin.cam.p_clk}`, `${pin.cam.m_clk}` |
| `${pin.audio.*}` | I2S clocks/data and speaker amplifier control | `${pin.audio.i2s_mclk}`, `${pin.audio.i2s_bclk}`, `${pin.audio.i2s_lrclk}`, `${pin.audio.i2s_din}`, `${pin.audio.i2s_dout}` |
| `${pin.btn.*}` / `${pin.led.*}` | Onboard physical buttons and status LEDs | `${pin.btn.a}`, `${pin.led.rgb}` |
| `${pin.ext.i2c.*}` | External expansion I2C pins (`grove`, `hat`, `mbus`, `port_abc`) | `${pin.ext.i2c.grove.sda}`, `${pin.ext.i2c.hat.scl}`, `${pin.ext.i2c.port_abc.sda}` |
| `${pin.ext.uart.*}` | External expansion UART TX/RX pins (`grove`, `hat`, `mbus`, `port_abc`) | `${pin.ext.uart.mbus.tx}`, `${pin.ext.uart.mbus.rx}` |
| `${pin.ext.gpio.*}` | External digital GPIO pairs (`in`/`out` for Grove, HAT, M-BUS, Port ABC) | `${pin.ext.gpio.grove.in}`, `${pin.ext.gpio.port_abc.in}` |
| `${pin.ext.mbus.p*}` | Raw M5Stack M-BUS header pin aliases | `${pin.ext.mbus.p17}` (SDA), `${pin.ext.mbus.p18}` (SCL), `${pin.ext.mbus.p20}`, `${pin.ext.mbus.p21}` |
| `${pin.reTerminal.*}` | Seeed reTerminal E1001/E1002/E1003 display/touch/battery pins on XIAO S3 Plus | `${pin.reTerminal.e1003.touch.int}` |

> **Conventions**:
> - Pins marked `-1` or `nc` in a pinmap indicate lines handled through an I2C I/O expander (such as `AW9523B` on CoreS3) or unpopulated pins required by an ESPHome schema.
> - Hardware pinout notes and schematic references live in [`../../pinmap/`](../../pinmap/).

---

## Examples

### 1. Defining Board Pins (`board/pins/m5stack_core_s3lite.yaml`)

```yaml
substitutions:
  pin:
    int:
      i2c: { sda: GPIO12, scl: GPIO11, int: GPIO21 }
      spi:
        clk: GPIO36
        mosi: GPIO37
        miso: GPIO35
        disp: { cs: GPIO3, dc: GPIO35, rst: -1 } # AW9523B P1_1
    ext:
      i2c:
        mbus: { sda: GPIO2, scl: GPIO1 }
        grove: { sda: GPIO2, scl: GPIO1 }
      gpio:
        mbus: { in: GPIO8, out: GPIO9 }
        grove: { in: GPIO8, out: GPIO9 }
```

### 2. Consuming `${pin...}` in Extensions and Modules

Extensions never hardcode GPIO numbers — [`board/extension/mbus_i2c.yaml`](../extension/mbus_i2c.yaml) simply binds `i2c_mbus` to M-BUS pins:

```yaml
i2c:
  - id: i2c_mbus
    sda: { number: ${pin.ext.mbus.p17}, allow_other_uses: ${extension.i2c.mbus.shared} }
    scl: { number: ${pin.ext.mbus.p18}, allow_other_uses: ${extension.i2c.mbus.shared} }
```

### 3. Remapping a Module GPIO in a Root Device YAML

Because GPIO units (like [`unit_pir.yaml`](../module/unit_pir.yaml)) default to `${pin.ext.gpio.grove.in}`, moving a sensor to Port ABC on an AtomS3/AtomS3R only takes one substitution line (`m5s-atom-s3r-0387f4.yaml`):

```yaml
packages:
  board: !include board/m5stack_atom_s3r.yaml
  extension: !include board/extension/port_abc_i2c.yaml
  pir: !include board/module/unit_pir.yaml

substitutions:
  module:
    pir_in_pin: ${pin.ext.gpio.port_abc.in}
```
