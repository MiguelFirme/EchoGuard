#pragma once

#include <Arduino.h>
#include <LiquidCrystal_I2C.h>

class LcdDisplay {
 public:
  LcdDisplay();
  void begin();
  void showSearching(uint8_t angleDeg, float distanceCm);
  void showTracking(uint8_t targetAngleDeg, float targetDistanceCm);

 private:
  void clearLine(uint8_t row);
  void showDistance(float distanceCm);

  LiquidCrystal_I2C lcd_;
};
