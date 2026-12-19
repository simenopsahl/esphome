#pragma once

#include <cstdint>
#include <string>

#include "esphome/components/i2c/i2c.h"
#include "esphome/components/key_provider/key_provider.h"
#include "esphome/core/automation.h"
#include "esphome/core/component.h"
#include "esphome/core/defines.h"
#include "esphome/core/hal.h"

#ifdef USE_TEXT_SENSOR
#include "esphome/components/text_sensor/text_sensor.h"
#endif

namespace esphome::m5faces_calculator3 {

class M5FacesCalculator3 : public key_provider::KeyProvider, public Component, public i2c::I2CDevice {
 public:
  void setup() override;
  void loop() override;
  void dump_config() override;
  float get_setup_priority() const override { return setup_priority::DATA; }

  void set_interrupt_pin(GPIOPin *pin) { this->interrupt_pin_ = pin; }
  void set_poll_interval(uint32_t interval_ms) { this->poll_interval_ms_ = interval_ms; }

#ifdef USE_TEXT_SENSOR
  void set_last_key_sensor(text_sensor::TextSensor *sensor) { this->last_key_sensor_ = sensor; }
#endif

  static std::string format_key_name(uint8_t key);

 protected:
  GPIOPin *interrupt_pin_{nullptr};
  uint32_t poll_interval_ms_{50};
  uint32_t last_poll_ms_{0};
  uint32_t last_error_ms_{0};

  uint8_t device_id_{0};
  uint8_t fw_version_{0};
  uint8_t reported_addr_{0};
  uint8_t uid_[12]{};
  bool has_uid_{false};

#ifdef USE_TEXT_SENSOR
  text_sensor::TextSensor *last_key_sensor_{nullptr};
#endif
};

class M5FacesCalculator3KeyTrigger : public Trigger<uint8_t> {
 public:
  explicit M5FacesCalculator3KeyTrigger(M5FacesCalculator3 *parent) {
    parent->add_on_key_callback([this](uint8_t key) { this->trigger(key); });
  }
};

}  // namespace esphome::m5faces_calculator3
