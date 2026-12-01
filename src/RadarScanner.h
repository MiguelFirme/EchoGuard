#pragma once

#include <Arduino.h>
#include <Servo.h>
#include "LcdDisplay.h"

class RadarScanner {
 public:
  void begin();
  void update();
  void setVisualizationMode(bool enabled);

 private:
  enum class Mode : uint8_t { Searching, Tracking };

  float measureDistanceCm();
  void processReading(float distanceCm);
  void finishTrackingPass();
  void advanceServo();
  void printStatus(float distanceCm);
  void printVisualizationData(float distanceCm);

  Servo servo_;
  LcdDisplay lcd_;
  Mode mode_ = Mode::Searching;
  uint8_t angleDeg_ = 0;
  int8_t direction_ = 1;
  uint8_t candidateAngleDeg_ = 0;
  bool hasCandidate_ = false;
  uint8_t targetAngleDeg_ = 0;
  float targetDistanceCm_ = -1.0f;
  uint16_t hitAngleSum_ = 0;
  uint8_t hitCount_ = 0;
  uint8_t missedPasses_ = 0;
  bool visualizationMode_ = false;
  unsigned long lastMoveMs_ = 0;
  unsigned long lastStatusMs_ = 0;
};
