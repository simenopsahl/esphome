#pragma once

#include <cstddef>
#include <cstdint>

#include "esphome/core/component.h"
#include "esphome/core/defines.h"
#include "esphome/components/i2c/i2c.h"

#ifdef USE_BINARY_SENSOR
#include "esphome/components/binary_sensor/binary_sensor.h"
#endif

#ifdef USE_LIGHT
#include "esphome/components/light/addressable_light.h"
#endif

namespace esphome::m5module_audio {

static constexpr uint8_t REG_MIC_STATUS = 0x00;
static constexpr uint8_t REG_HP_MODE = 0x10;
static constexpr uint8_t REG_HP_MIC_STATUS = 0x11;
static constexpr uint8_t REG_HP_INSERT_STATUS = 0x20;
static constexpr uint8_t REG_RGB_BRIGHTNESS = 0x30;
static constexpr uint8_t REG_RGB_LED = 0x40;
static constexpr uint8_t REG_FW_VERSION = 0xFE;

enum HeadphoneMode : uint8_t {
  HEADPHONE_MODE_CTIA = 0x00,  // PA2 LOW  (modern global / Apple / Android / PC standard)
  HEADPHONE_MODE_OMTP = 0x01,  // PA2 HIGH (legacy Nokia / China "National" standard)
};

class M5ModuleAudio : public PollingComponent, public i2c::I2CDevice {
 public:
  void setup() override;
  void update() override;
  void dump_config() override;
  float get_setup_priority() const override { return setup_priority::DATA - 10.0f; }

  void set_headphone_mode(HeadphoneMode mode) { this->headphone_mode_ = mode; }
  void set_mic_enable(bool enable) { this->mic_enable_ = enable; }

#ifdef USE_BINARY_SENSOR
  void set_headphone_binary_sensor(binary_sensor::BinarySensor *bs) { this->headphone_binary_sensor_ = bs; }
#endif

  bool write_rgb_leds(const uint8_t *rgb, size_t len);

 protected:
  HeadphoneMode headphone_mode_{HEADPHONE_MODE_CTIA};
  bool mic_enable_{true};
  uint8_t fw_version_{0};
  bool rgb_brightness_set_{false};
  bool has_hp_state_{false};
  bool last_hp_state_{false};

#ifdef USE_BINARY_SENSOR
  binary_sensor::BinarySensor *headphone_binary_sensor_{nullptr};
#endif
};

#ifdef USE_LIGHT
class M5ModuleAudioLight final : public light::AddressableLight {
 public:
  static constexpr int32_t NUM_LEDS = 3;

  M5ModuleAudioLight() { this->accessor_ = &this->internal_accessor_; }
  void set_parent(M5ModuleAudio *parent) { this->parent_ = parent; }
  void setup() override;
  float get_setup_priority() const override { return setup_priority::DATA - 20.0f; }
  int32_t size() const override { return NUM_LEDS; }
  light::LightTraits get_traits() override;
  void dump_config() override;
  void write_state(light::LightState *state) override;
  void clear_effect_data() override { this->internal_accessor_.clear_effect_data(NUM_LEDS); }

 protected:
  M5ModuleAudio *parent_{nullptr};
  uint8_t color_buf_[NUM_LEDS * 3]{};
  uint8_t effect_buf_[NUM_LEDS]{};
  light::CorrectedBufferColorAccessor internal_accessor_{
      this->color_buf_, this->effect_buf_, {0, 1, 2, light::ChannelColors::NO_WHITE}, &this->correction_};
};
#endif

}  // namespace esphome::m5module_audio
