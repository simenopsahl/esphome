#include "esphome/core/defines.h"
#ifdef USE_LIGHT

#include "m5pm1_light.h"
#include "esphome/core/log.h"

namespace esphome {
namespace m5pm1 {

static const char *const TAG = "m5pm1.light";

void M5PM1Light::setup() {
  RAMAllocator<uint8_t> allocator;
  if (!this->internal_accessor_.allocate(allocator, this->num_leds_)) {
    ESP_LOGE(TAG, "Failed to allocate LED buffer");
    this->mark_failed();
    return;
  }
  this->accessor_ = &this->internal_accessor_;
  this->parent_->set_led_count((uint8_t) this->num_leds_);
}

void M5PM1Light::write_state(light::LightState *state) {
  const uint8_t *buf = this->internal_accessor_.color_data;
  for (uint16_t i = 0; i < this->num_leds_; i++) {
    size_t pos = i * 3;
    this->parent_->set_led_color((uint8_t) i, buf[pos + 0], buf[pos + 1], buf[pos + 2]);
  }
  this->parent_->refresh_leds();
  this->mark_shown_();
}

void M5PM1Light::dump_config() { ESP_LOGCONFIG(TAG, "M5PM1 NeoPixel light: %u LEDs", this->num_leds_); }

}  // namespace m5pm1
}  // namespace esphome


#endif  // USE_LIGHT
