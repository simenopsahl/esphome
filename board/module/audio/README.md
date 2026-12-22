# Board Audio Hardware Modules (`board/module/audio/`)

Hardware-specific I2S buses, codecs, microphones, speaker amplifiers, and diagnostic controls for audio-capable boards and external audio bases.

## Why Audio Is Separated From General Board Files

1. **Zero overhead when unused**: Boards like `m5stack_core_s3se`, `m5stack_core_s3lite`, `jc1060p470ciwy`, and `jc4880p443ciwy` include speakers/codecs on hardware, but ESPHome nodes built solely as displays or sensor hubs don't need I2S DMA buffers, codec drivers, PSRAM ring buffers, or `media_player` tasks compiled in.
2. **Conditional inclusion (`feature_audio_enabled`)**: General board YAMLs include their audio hardware conditionally:
   ```yaml
   audio: !include
     file: module/audio/${feature.audio.hardware_module | default(feature_audio_module)}
     condition: ${feature_audio_enabled | default("false")}
   ```
   Using `default(feature_audio_module)` (instead of a quoted string literal) ensures ESPHome's remote bundler captures alternate audio modules when overridden in a root device YAML.
   When you include [`../../../features/media_player.yaml`](../../../features/media_player.yaml) or [`../../../features/voice_assistant.yaml`](../../../features/voice_assistant.yaml), `feature_audio_enabled` becomes `"true"` and the board automatically pulls in its matching audio module.
3. **Full-duplex dual I2S bus pattern**: On shared-clock codecs (such as `ES8311` + `ES7210` on P4/Tab5/S3 boards), audio files configure `i2s_input` (mic, I2S master) and `i2s_output` (speaker, secondary) cleanly without I2S driver contention.
4. **Swappable add-on audio bases**: Boards without built-in speakers (such as `m5stack_atom_s3r.yaml`) can attach an Atomic Echo Base or Voice Pyramid by pointing `feature.audio.hardware_module` to `atomic_voice_base.yaml` or `atomic_voice_pyramid.yaml`.

> **Important package ordering rule**: Always declare `board:` **before** `media_player:` or `voice_assist:` in the root device YAML's `packages:` block. ESPHome evaluates `packages:` in reverse order for `condition:`, so placing `voice_assist` / `media_player` *after* `board` ensures `feature_audio_enabled: "true"` is set before `board:` evaluates the conditional include.

---

## Audio Module Catalog

| File | Target Hardware | Codec / Amplifier / Notes |
| :--- | :--- | :--- |
| `common_mic.yaml` | Shared fragment (all mic boards) | `diag_disable_mic` switch (`boot` mute guard) and shared `sound_level` sensors |
| `atomic_voice_base.yaml` | M5Stack Atomic Echo Base | `ES8311` codec + `MSM381A3729H9BPC` mic + speaker + `i2s_audio` |
| `atomic_voice_pyramid.yaml` | M5Stack Atomic Voice Pyramid | `ES8311` codec, speaker, `i2s_audio`, RGB status light *(do not use with Atom S3R Voice)* |
| `jc1060p470ciwy_audio.yaml` | Guition 7.0" ESP32-P4 (`JC1060P470`) | `ES8311` (`0x18` on `i2c_internal`), dual I2S bus |
| `jc3248w535c_audio.yaml` | Sunton/Guition 3.5" (`JC3248W535C`) | Speaker-only `MAX98357A` I2S amp (no mic) |
| `jc4880p443ciwy_audio.yaml` | Guition 4.3" ESP32-P4 (`JC4880P443`) | `ES8311` (`0x18` on `i2c_internal`), dual I2S bus |
| `m5stack_atom_s3r_voice_audio.yaml` | M5Stack Atom EchoS3R / Voice S3R | `ES8311` on `${module.internal.i2c_bus}` |
| `m5stack_core_p4x_audio.yaml` | M5Stack CoreP4X | `ES8311` (`0x18`) + `ES7210` (`0x40`) + `AW8737A` amp (via `M5IOE1`), dual I2S bus |
| `m5stack_core_s3_audio.yaml` | CoreS3 / CoreS3-SE / CoreS3-Lite | `AW88298` speaker amp + `ES7210` 4-ch ADC on `${module.internal.i2c_bus}` |
| `m5stack_core_tab5_audio.yaml` | M5Stack Core Tab5 | `ES8388` (`0x10`) + `ES7210` (`0x40`) on `i2c_internal`, dual I2S bus |
| `m5stack_module_audio.yaml` | M5Stack Module Audio (Stack add-on) | `ES8388` (`0x10`) stereo headphone DAC + mic ADC, `STM32G030F6P6` (`0x33`, `components/m5module_audio`) for headphone detect & 3× WS2812C RGB LEDs |
| `m5stack_module_rca.yaml` | M5Stack Module13.2 RCA (Stack add-on) | Speaker-only `PCM5102APWR` 3-wire I2S stereo DAC (48 kHz, internal PLL — no I2C/MCLK), RCA + 3.5 mm outputs |
| `m5stack_stick_s3_audio.yaml` | M5Stack StickS3 | `ES8311` + `AW8737` amp (via `M5PM1` GPIO3) |
| `waveshare_p4_audio.yaml` | Waveshare P4-Nano & P4-WIFI6 | `ES8311` (`0x18` on `i2c_internal`), dual I2S bus |
| `waveshare_s3_audio_board_audio.yaml` | Waveshare ESP32-S3 Audio Board | `ES8311` DAC + `ES7210` dual-mic ADC |
| `zectrix_note4_audio.yaml` | Zectrix Note4C | `ES8311` speaker + microphone + sound level |

---

## Usage Examples

### Built-in Audio on a Board (`m5s-atom-s3r-voice-0f4dfc.yaml` / `m5s-c3se-4d0a70.yaml`)

```yaml
packages:
  <<: !include_dir_named common
  <<: !include_dir_named bluetooth

  # 1. Board BEFORE media_player / voice_assistant
  board: !include board/m5stack_atom_s3r_voice.yaml

  # 2. Triggers feature_audio_enabled: "true" -> includes board/module/audio/m5stack_atom_s3r_voice_audio.yaml
  media_player: !include features/media_player.yaml
```

### Attaching an Add-On Audio Base (`atomic_voice_base.yaml`)

```yaml
packages:
  board: !include board/m5stack_atom_s3r.yaml
  voice_assist: !include features/voice_assistant.yaml

substitutions:
  feature:
    audio:
      hardware_module: atomic_voice_base.yaml
      volume_initial: "0.7"
      volume_max: "0.9"
```
