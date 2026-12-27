#pragma once

// EcoSmart Hubspace RGBIC strip: the 20 segments as an ESPHome addressable light.
// Frames go out on a fixed timer, never from write_state, and nothing is sent unless driving is on.
// The UART has no flow control and no ack is awaited, so a loose data wire cannot stall the loop.

#include <cstring>

#include "esphome/components/light/addressable_light.h"
#include "esphome/components/uart/uart.h"
#include "esphome/core/component.h"
#include "esphome/core/version.h"

namespace esphome::ecosmart_rgbic {

static constexpr int32_t NUM_SEGMENTS = 20;
static constexpr size_t RECORD_SIZE = 6;
static constexpr size_t PAYLOAD_SIZE = NUM_SEGMENTS * RECORD_SIZE;  // 120
static constexpr size_t FRAME_SIZE = 5 + PAYLOAD_SIZE + 1;            // 126

class EcoSmartRGBICLight final : public light::AddressableLight, public uart::UARTDevice {
 public:
  void setup() override;
  void dump_config() override;
  float get_setup_priority() const override { return setup_priority::HARDWARE; }

  int32_t size() const override { return NUM_SEGMENTS; }
  light::LightTraits get_traits() override {
    auto traits = light::LightTraits();
    traits.set_supported_color_modes({light::ColorMode::RGB});
    return traits;
  }
  // The buffer is the truth. The timer sends it, so a write only has to note the change.
  void write_state(light::LightState *state) override { this->mark_shown_(); }
  void clear_effect_data() override { memset(this->effect_data_, 0, sizeof(this->effect_data_)); }

  void set_frame_interval(uint32_t interval_ms) { this->frame_interval_ = interval_ms; }

  // "Drive strip": frames go out only while this is true.
  void set_drive(bool drive) { this->drive_ = drive; }
  bool get_drive() const { return this->drive_; }

  // The two white rails are global on the strip. The same level goes into every record.
  void set_warm_white(float level) { this->warm_ = to_byte_(level); }
  void set_cool_white(float level) { this->cool_ = to_byte_(level); }
  uint8_t get_warm_white() const { return this->warm_; }
  uint8_t get_cool_white() const { return this->cool_; }

  // Frames sent since the last call. The once-a-second diagnostic reads and clears it.
  uint32_t take_frames_sent() {
    uint32_t n = this->frames_sent_;
    this->frames_sent_ = 0;
    return n;
  }

 protected:
#if ESPHOME_VERSION_CODE < VERSION_CODE(2026, 11, 0)
  light::ESPColorView get_view_internal(int32_t index) const override;
#endif
  void send_frame_();
  static uint8_t to_byte_(float level) {
    if (!(level > 0.0f))
      return 0;
    if (level >= 1.0f)
      return 255;
    return static_cast<uint8_t>(level * 255.0f + 0.5f);
  }

  // Fixed buffers: no allocation, so no view can ever point at a null buffer.
  mutable uint8_t rgb_[NUM_SEGMENTS * 3]{};
  mutable uint8_t effect_data_[NUM_SEGMENTS]{};
#if ESPHOME_VERSION_CODE >= VERSION_CODE(2026, 11, 0)
  // ESPHome 2026.11.0 replaced get_view_internal() with a colour accessor over the same buffers.
  light::CorrectedBufferColorAccessor buffer_accessor_{this->rgb_, this->effect_data_, light::ChannelColors(0, 1, 2),
                                                       &this->correction_};
#endif
  uint8_t frame_[FRAME_SIZE]{};
  uint32_t frame_interval_{25};
  uint32_t frames_sent_{0};
  uint8_t warm_{0};
  uint8_t cool_{0};
  bool drive_{false};
};

}  // namespace esphome::ecosmart_rgbic
