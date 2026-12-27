#include "ecosmart_rgbic.h"
#include "esphome/core/log.h"

namespace esphome::ecosmart_rgbic {

static const char *const TAG = "ecosmart_rgbic";

void EcoSmartRGBICLight::setup() {
#if ESPHOME_VERSION_CODE >= VERSION_CODE(2026, 11, 0)
  this->accessor_ = &this->buffer_accessor_;
#endif
  // Fixed header: start byte, type 0x01 (pixel data), payload length 120 big-endian, one zero byte.
  this->frame_[0] = 0xAF;
  this->frame_[1] = 0x01;
  this->frame_[2] = static_cast<uint8_t>(PAYLOAD_SIZE >> 8);
  this->frame_[3] = static_cast<uint8_t>(PAYLOAD_SIZE & 0xFF);
  this->frame_[4] = 0x00;
  for (int32_t s = 0; s < NUM_SEGMENTS; s++)
    this->frame_[5 + s * RECORD_SIZE] = static_cast<uint8_t>(s);
  // The same scheduler path the proven YAML interval used.
  this->set_interval("frame", this->frame_interval_, [this]() { this->send_frame_(); });
}

void EcoSmartRGBICLight::send_frame_() {
  if (!this->drive_)
    return;
  for (int32_t s = 0; s < NUM_SEGMENTS; s++) {
    uint8_t *p = &this->frame_[5 + s * RECORD_SIZE];
    // p[0] is the segment number, set once in setup().
    p[1] = this->rgb_[s * 3 + 0];
    p[2] = this->rgb_[s * 3 + 1];
    p[3] = this->rgb_[s * 3 + 2];
    p[4] = this->warm_;  // white_a: warm white, verified on the bench
    p[5] = this->cool_;  // white_b: cool white, verified on the bench
  }
  uint8_t x = 0;
  for (size_t i = 0; i < FRAME_SIZE - 1; i++)
    x ^= this->frame_[i];
  this->frame_[FRAME_SIZE - 1] = x;
  this->write_array(this->frame_, FRAME_SIZE);
  this->frames_sent_++;
}

#if ESPHOME_VERSION_CODE < VERSION_CODE(2026, 11, 0)
light::ESPColorView EcoSmartRGBICLight::get_view_internal(int32_t index) const {
  // The buffer holds the final bytes (brightness and correction already applied by the view).
  return {&this->rgb_[index * 3 + 0], &this->rgb_[index * 3 + 1], &this->rgb_[index * 3 + 2], nullptr,
          &this->effect_data_[index], &this->correction_};
}
#endif

void EcoSmartRGBICLight::dump_config() {
  ESP_LOGCONFIG(TAG,
                "EcoSmart RGBIC strip:\n"
                "  Segments: %d\n"
                "  Frame interval: %u ms\n"
                "  Frame size: %u bytes",
                (int) NUM_SEGMENTS, (unsigned) this->frame_interval_, (unsigned) FRAME_SIZE);
}

}  // namespace esphome::ecosmart_rgbic
