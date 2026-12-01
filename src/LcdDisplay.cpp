#include "LcdDisplay.h"

#include "Config.h"

LcdDisplay::LcdDisplay() : lcd_(Config::kLcdI2cAddress, 16, 2) {}

void LcdDisplay::begin() {
  lcd_.init();
  lcd_.backlight();
  lcd_.setCursor(0, 0);
  lcd_.print(F("SENTINELA OK"));
  lcd_.setCursor(0, 1);
  lcd_.print(F("Alvo: "));
  lcd_.print(Config::kDetectionRangeCm, 0);
  lcd_.print(F(" cm"));
}

void LcdDisplay::clearLine(uint8_t row) {
  lcd_.setCursor(0, row);
  lcd_.print(F("                "));
  lcd_.setCursor(0, row);
}

void LcdDisplay::showDistance(float distanceCm) {
  clearLine(1);
  if (distanceCm < 0) {
    lcd_.print(F("Sem eco valido"));
    return;
  }
  lcd_.print(F("Dist: "));
  lcd_.print(distanceCm, 1);
  lcd_.print(F(" cm"));
}

void LcdDisplay::showSearching(uint8_t angleDeg, float distanceCm) {
  clearLine(0);
  lcd_.print(F("BUSCANDO A:"));
  lcd_.print(angleDeg);
  showDistance(distanceCm);
}

void LcdDisplay::showTracking(uint8_t targetAngleDeg, float targetDistanceCm) {
  clearLine(0);
  lcd_.print(F("RASTREANDO A:"));
  lcd_.print(targetAngleDeg);
  showDistance(targetDistanceCm);
}
