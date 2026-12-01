#pragma once

#include <Arduino.h>

namespace Config {
constexpr uint8_t kTriggerPin = 8;
constexpr uint8_t kEchoPin = 7;
constexpr uint8_t kServoPin = 9;
constexpr uint8_t kAlertLedPin = 6;
constexpr uint8_t kLcdI2cAddress = 0x27;

// configurações do servo
constexpr uint8_t kMinAngleDeg = 0;
constexpr uint8_t kMaxAngleDeg = 180;
constexpr uint8_t kAngleStepDeg = 1;
constexpr unsigned long kSettleTimeMs = 5;
constexpr unsigned long kStatusIntervalMs = 1000;
constexpr float kDetectionRangeCm = 20.0f;
constexpr float kAlertLedRangeCm = 20.0f;
constexpr uint8_t kTrackingWindowDeg = 18;
constexpr uint8_t kLostPasses = 2;

// 25 ms de eco correspondem a aproximadamente 4,3 m de distancia ao objeto.
constexpr unsigned long kEchoTimeoutUs = 25000;
constexpr float kMinDistanceCm = 2.0f;
constexpr float kMaxDistanceCm = 400.0f;
}  // namespace Config
