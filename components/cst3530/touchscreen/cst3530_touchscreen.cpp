#include "cst3530_touchscreen.h"

#include <algorithm>
#include <cinttypes>
#include <cstring>

namespace esphome::cst3530 {

static constexpr uint8_t MAX_TOUCH_POINTS = 5;
static constexpr uint8_t MAX_INIT_ATTEMPTS = 3;
static constexpr uint8_t MAX_PROBE_RETRIES = 6;

static constexpr uint32_t CST3530_REG_REPORT = 0xD0070000;
static constexpr uint32_t CST3530_CMD_SYNC_ACK = 0xD00002AB;
static constexpr uint32_t CST3530_CMD_INIT_0 = 0xD0000400;
static constexpr uint32_t CST3530_CMD_INIT_1 = 0xD0000000;
static constexpr uint32_t CST3530_CMD_INIT_2 = 0xD0000C00;
static constexpr uint32_t CST3530_CMD_INIT_3 = 0xD0000100;

ESPHOME_LOG_TAG(TAG, "cst3530.touchscreen");

i2c::ErrorCode CST3530Touchscreen::write_reg32_(uint32_t reg) {
  uint8_t data[4] = {
      static_cast<uint8_t>(reg >> 24),
      static_cast<uint8_t>(reg >> 16),
      static_cast<uint8_t>(reg >> 8),
      static_cast<uint8_t>(reg),
  };
  return this->write(data, sizeof(data));
}

bool CST3530Touchscreen::read_reg32_(uint32_t reg, uint8_t *data, size_t len) {
  uint8_t addr[4] = {
      static_cast<uint8_t>(reg >> 24),
      static_cast<uint8_t>(reg >> 16),
      static_cast<uint8_t>(reg >> 8),
      static_cast<uint8_t>(reg),
  };
  return this->write_read(addr, sizeof(addr), data, len) == i2c::ERROR_OK;
}

void CST3530Touchscreen::setup() { this->start_reset_(); }

void CST3530Touchscreen::start_reset_() {
  this->init_attempt_++;
  if (this->reset_pin_ != nullptr) {
    pulse_reset(this->reset_pin_, {.high_before_ms = 10, .low_ms = 20});
    this->set_timeout(100, [this] { this->continue_setup_(); });
  } else {
    this->continue_setup_();
  }
}

void CST3530Touchscreen::continue_setup_() {
  i2c::ErrorCode err = i2c::ERROR_OK;
  bool probed = false;
  for (uint8_t probe = 0; probe < MAX_PROBE_RETRIES; probe++) {
    err = this->write_reg32_(CST3530_CMD_INIT_0);
    if (err == i2c::ERROR_OK) {
      if (probe > 0) {
        ESP_LOGW(TAG, "CST3530 CMD_INIT_0 recovered on probe %u/%u (attempt %u/%u)",
                 probe + 1, MAX_PROBE_RETRIES, this->init_attempt_, MAX_INIT_ATTEMPTS);
      }
      probed = true;
      break;
    }
    ESP_LOGW(TAG, "CST3530 CMD_INIT_0 (0x%08" PRIX32 ") probe %u/%u failed (i2c err=%d, attempt %u/%u)",
             CST3530_CMD_INIT_0, probe + 1, MAX_PROBE_RETRIES, static_cast<int>(err),
             this->init_attempt_, MAX_INIT_ATTEMPTS);
    delay(25);
  }

  struct InitStep {
    const char *name;
    uint32_t cmd;
    uint32_t delay_after_ms;
  };
  static constexpr InitStep INIT_STEPS[] = {
      {"CMD_INIT_0", CST3530_CMD_INIT_0, 20},
      {"CMD_INIT_1", CST3530_CMD_INIT_1, 0},
      {"CMD_INIT_2", CST3530_CMD_INIT_2, 0},
      {"CMD_INIT_3", CST3530_CMD_INIT_3, 0},
  };

  bool ok = probed;
  if (ok) {
    delay(20);
    for (const auto &step : INIT_STEPS) {
      err = this->write_reg32_(step.cmd);
      if (err != i2c::ERROR_OK) {
        ESP_LOGW(TAG, "CST3530 %s (0x%08" PRIX32 ") failed (i2c err=%d, attempt %u/%u)",
                 step.name, step.cmd, static_cast<int>(err),
                 this->init_attempt_, MAX_INIT_ATTEMPTS);
        ok = false;
        break;
      }
      if (step.delay_after_ms > 0) {
        delay(step.delay_after_ms);
      }
    }
  }

  if (!ok) {
    if (this->init_attempt_ < MAX_INIT_ATTEMPTS && this->reset_pin_ != nullptr) {
      ESP_LOGW(TAG, "CST3530 init failed on attempt %u/%u; retrying hardware reset in 50ms",
               this->init_attempt_, MAX_INIT_ATTEMPTS);
      this->set_timeout(50, [this] { this->start_reset_(); });
      return;
    }
    ESP_LOGE(TAG, "CST3530 initialization failed after %u attempts (last i2c err=%d)",
             this->init_attempt_, static_cast<int>(err));
    this->mark_failed();
    return;
  }

  if (this->interrupt_pin_ != nullptr) {
    this->interrupt_pin_->setup();
    this->attach_interrupt_(this->interrupt_pin_, gpio::INTERRUPT_FALLING_EDGE);
  }

  if (this->x_raw_max_ == 0 || this->y_raw_max_ == 0) {
    if (this->display_ != nullptr) {
      this->x_raw_max_ = this->display_->get_native_width();
      this->y_raw_max_ = this->display_->get_native_height();
    }
  }

  ESP_LOGI(TAG, "CST3530 initialized (attempt %u/%u)", this->init_attempt_, MAX_INIT_ATTEMPTS);
  this->setup_complete_ = true;
}

void CST3530Touchscreen::update_touches() {
  if (!this->setup_complete_) {
    this->skip_update_ = true;
    return;
  }

  uint8_t data[50] = {};
  if (!this->status_comm_result(this->read_reg32_(CST3530_REG_REPORT, data, 9))) {
    this->skip_update_ = true;
    return;
  }

  uint8_t finger_num = data[3] & 0x0F;
  uint8_t key_num = (data[3] >> 4) & 0x0F;
  uint8_t total_num = key_num + finger_num;

  if (total_num > 1) {
    size_t extra_len = std::min<size_t>((total_num - 1) * 5, sizeof(data) - 9);
    if (this->read(&data[9], extra_len) != i2c::ERROR_OK) {
      this->write_reg32_(CST3530_CMD_SYNC_ACK);
      this->skip_update_ = true;
      return;
    }
  }

  this->write_reg32_(CST3530_CMD_SYNC_ACK);

  if (finger_num == 0 || (data[8] >> 4) == 0) {
    return;
  }

  uint8_t points = std::min(finger_num, MAX_TOUCH_POINTS);
  for (uint8_t i = 0; i < points; i++) {
    uint16_t index = static_cast<uint16_t>(key_num + i) * 5;
    if (index + 7u >= sizeof(data)) {
      break;
    }
    int16_t x = static_cast<int16_t>(data[index + 4] | (static_cast<uint16_t>(data[index + 7] & 0x0F) << 8));
    int16_t y = static_cast<int16_t>(data[index + 5] | (static_cast<uint16_t>(data[index + 7] & 0xF0) << 4));
    this->add_raw_touch_position_(i, x, y);
    ESP_LOGV(TAG, "Read touch %u: %d/%d", i, x, y);
  }
}

void CST3530Touchscreen::dump_config() {
  ESP_LOGCONFIG(TAG, "CST3530 Touchscreen:");
  LOG_I2C_DEVICE(this);
  LOG_PIN("  Interrupt Pin: ", this->interrupt_pin_);
  LOG_PIN("  Reset Pin: ", this->reset_pin_);
}

}  // namespace esphome::cst3530
