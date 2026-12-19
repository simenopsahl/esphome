#include "m5faces_calculator3.h"

#include <cstdio>

#include "esphome/core/log.h"

namespace esphome::m5faces_calculator3 {

static const char *const TAG = "m5faces_calculator3";

static constexpr uint8_t REG_DEVICE_ID = 0xD0;
static constexpr uint8_t REG_UID_START = 0xE0;
static constexpr uint8_t REG_FW_VERSION = 0xFE;
static constexpr uint8_t EXPECTED_DEVICE_ID = 0x01;
static constexpr uint8_t SETUP_MAX_RETRIES = 5;
static constexpr uint32_t SETUP_RETRY_DELAY_MS = 20;
static constexpr uint32_t ERROR_BACKOFF_MS = 100;

void M5FacesCalculator3::setup() {
  if (this->interrupt_pin_ != nullptr) {
    this->interrupt_pin_->setup();
  }

  // Retry probing Device Type ID (0xD0) so the STM32 has time to boot after L3B rail enable.
  uint8_t reg = REG_DEVICE_ID;
  uint8_t dev_id = 0;
  i2c::ErrorCode err = i2c::ERROR_UNKNOWN;
  for (uint8_t attempt = 0; attempt < SETUP_MAX_RETRIES; attempt++) {
    err = this->write_read(&reg, 1, &dev_id, 1);
    if (err == i2c::ERROR_OK) {
      break;
    }
    if (attempt + 1 < SETUP_MAX_RETRIES) {
      delay(SETUP_RETRY_DELAY_MS);
    }
  }

  if (err != i2c::ERROR_OK) {
    ESP_LOGE(TAG, "Failed to communicate with M5Faces Calculator3 at 0x%02X", this->address_);
    this->mark_failed();
    return;
  }

  this->device_id_ = dev_id;
  if (this->device_id_ != EXPECTED_DEVICE_ID) {
    ESP_LOGW(TAG, "Unexpected Faces device type ID: 0x%02X (expected 0x%02X)", this->device_id_, EXPECTED_DEVICE_ID);
  }

  // Read firmware version (0xFE) and reported 7-bit I2C address (0xFF).
  reg = REG_FW_VERSION;
  uint8_t info[2]{};
  if (this->write_read(&reg, 1, info, sizeof(info)) == i2c::ERROR_OK) {
    this->fw_version_ = info[0];
    this->reported_addr_ = info[1];
  } else {
    ESP_LOGW(TAG, "Failed to read firmware version register (0xFE)");
  }

  // Read 96-bit STM32 MCU UID (0xE0..0xEB).
  reg = REG_UID_START;
  if (this->write_read(&reg, 1, this->uid_, sizeof(this->uid_)) == i2c::ERROR_OK) {
    this->has_uid_ = true;
  } else {
    ESP_LOGW(TAG, "Failed to read MCU UID registers (0xE0..0xEB)");
  }
}

void M5FacesCalculator3::loop() {
  const uint32_t now = millis();
  if (this->last_error_ms_ != 0 && (now - this->last_error_ms_) < ERROR_BACKOFF_MS) {
    return;
  }

  if (this->interrupt_pin_ != nullptr) {
    // Active-low G35_INT should be configured with `inverted: true` in YAML.
    if (!this->interrupt_pin_->digital_read()) {
      return;
    }
  } else {
    if ((now - this->last_poll_ms_) < this->poll_interval_ms_) {
      return;
    }
    this->last_poll_ms_ = now;
  }

  // Key-data read is a direct 1-byte read (no register write) which also clears IRQ high.
  uint8_t key = 0;
  i2c::ErrorCode err = this->read(&key, 1);
  if (err != i2c::ERROR_OK) {
    ESP_LOGW(TAG, "I2C key read failed at 0x%02X (error %d)", this->address_, static_cast<int>(err));
    this->last_error_ms_ = now;
    return;
  }
  this->last_error_ms_ = 0;

  if (key == 0x00) {
    return;
  }

  const std::string key_name = format_key_name(key);
  ESP_LOGD(TAG, "Key pressed: '%s' (0x%02X)", key_name.c_str(), key);
  this->send_key_(key);

#ifdef USE_TEXT_SENSOR
  if (this->last_key_sensor_ != nullptr) {
    this->last_key_sensor_->publish_state(key_name);
  }
#endif
}

std::string M5FacesCalculator3::format_key_name(uint8_t key) {
  switch (key) {
    case 'A':
      return "AC";
    case '`':
      return "+/-";
    case 0x08:
      return "BS";
    case 0x0D:
      return "Enter";
    default:
      if (key >= 0x20 && key <= 0x7E) {
        return std::string(1, static_cast<char>(key));
      }
      char buf[8];
      std::snprintf(buf, sizeof(buf), "0x%02X", key);
      return std::string(buf);
  }
}

void M5FacesCalculator3::dump_config() {
  ESP_LOGCONFIG(TAG, "M5Faces Calculator3:");
  LOG_I2C_DEVICE(this);
  LOG_PIN("  Interrupt Pin: ", this->interrupt_pin_);
  if (this->interrupt_pin_ == nullptr) {
    ESP_LOGCONFIG(TAG, "  Poll Interval: %u ms", this->poll_interval_ms_);
  }
  if (this->is_failed()) {
    ESP_LOGE(TAG, "  Communication with M5Faces Calculator3 failed!");
    return;
  }
  ESP_LOGCONFIG(TAG, "  Device Type ID: 0x%02X", this->device_id_);
  ESP_LOGCONFIG(TAG, "  Firmware Version: 0x%02X", this->fw_version_);
  ESP_LOGCONFIG(TAG, "  Reported I2C Address: 0x%02X", this->reported_addr_);
  if (this->has_uid_) {
    char uid_hex[25];
    for (size_t i = 0; i < sizeof(this->uid_); i++) {
      std::snprintf(uid_hex + (i * 2), 3, "%02X", this->uid_[i]);
    }
    ESP_LOGCONFIG(TAG, "  MCU UID: %s", uid_hex);
  }
}

}  // namespace esphome::m5faces_calculator3
