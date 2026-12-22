#include "m5module_audio.h"

#include "esphome/core/hal.h"
#include "esphome/core/log.h"

namespace esphome::m5module_audio {

static const char *const TAG = "m5module_audio";

void M5ModuleAudio::setup() {
  bool probed = false;
  for (uint8_t attempt = 0; attempt < 3; ++attempt) {
    if (this->read_byte(REG_FW_VERSION, &this->fw_version_)) {
      probed = true;
      break;
    }
    if (attempt < 2) {
      delay(10);
    }
  }
  if (!probed) {
    this->mark_failed(LOG_STR("STM32G030F6P6 did not respond on I2C"));
    return;
  }

  this->write_byte(REG_MIC_STATUS, this->mic_enable_ ? 1 : 0);
  this->write_byte(REG_HP_MODE, static_cast<uint8_t>(this->headphone_mode_));
  if (this->write_byte(REG_RGB_BRIGHTNESS, 100)) {
    this->rgb_brightness_set_ = true;
  }

#ifdef USE_BINARY_SENSOR
  if (this->headphone_binary_sensor_ != nullptr) {
    uint8_t val = 0;
    if (this->read_byte(REG_HP_INSERT_STATUS, &val)) {
      bool inserted = (val != 0);
      this->last_hp_state_ = inserted;
      this->has_hp_state_ = true;
      this->headphone_binary_sensor_->publish_state(inserted);
    }
  }
#endif
}

void M5ModuleAudio::update() {
#ifdef USE_BINARY_SENSOR
  if (this->headphone_binary_sensor_ == nullptr) {
    return;
  }
  uint8_t val = 0;
  if (!this->read_byte(REG_HP_INSERT_STATUS, &val)) {
    this->status_set_warning();
    return;
  }
  this->status_clear_warning();
  bool inserted = (val != 0);
  if (!this->has_hp_state_ || inserted != this->last_hp_state_) {
    this->last_hp_state_ = inserted;
    this->has_hp_state_ = true;
    this->headphone_binary_sensor_->publish_state(inserted);
  }
#endif
}

bool M5ModuleAudio::write_rgb_leds(const uint8_t *rgb, size_t len) {
  if (this->is_failed()) {
    return false;
  }
  if (!this->rgb_brightness_set_) {
    if (this->write_byte(REG_RGB_BRIGHTNESS, 100)) {
      this->rgb_brightness_set_ = true;
    }
  }
  auto err = this->write_register(REG_RGB_LED, rgb, len);
  if (err != i2c::ERROR_OK) {
    ESP_LOGW(TAG, "Failed to write RGB LEDs (I2C error %d)", static_cast<int>(err));
    return false;
  }
  return true;
}

void M5ModuleAudio::dump_config() {
  ESP_LOGCONFIG(TAG,
                "M5Stack Module Audio (STM32G030F6P6):\n"
                "  Firmware version: 0x%02X\n"
                "  Headphone mode: %s\n"
                "  LINE/MIC path: %s",
                this->fw_version_,
                this->headphone_mode_ == HEADPHONE_MODE_OMTP ? "OMTP (0x01)" : "CTIA (0x00)",
                this->mic_enable_ ? "ON" : "OFF");
  LOG_I2C_DEVICE(this);
#ifdef USE_BINARY_SENSOR
  LOG_BINARY_SENSOR("  ", "Headphone Detect", this->headphone_binary_sensor_);
#endif
}

#ifdef USE_LIGHT
void M5ModuleAudioLight::setup() {
  this->accessor_ = &this->internal_accessor_;
}

light::LightTraits M5ModuleAudioLight::get_traits() {
  auto traits = light::LightTraits();
  traits.set_supported_color_modes({light::ColorMode::RGB});
  return traits;
}

void M5ModuleAudioLight::dump_config() {
  ESP_LOGCONFIG(TAG, "  RGB LEDs: %d (I2C via STM32G030F6P6)", NUM_LEDS);
}

void M5ModuleAudioLight::write_state(light::LightState *state) {
  if (this->parent_ != nullptr) {
    this->parent_->write_rgb_leds(this->color_buf_, sizeof(this->color_buf_));
  }
  this->mark_shown_();
}
#endif

}  // namespace esphome::m5module_audio
