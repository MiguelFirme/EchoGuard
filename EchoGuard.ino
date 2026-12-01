#include "src/RadarScanner.h"
#include "src/Config.h"

RadarScanner radar;

void setup() {
  Serial.begin(115200);
  radar.begin();
  Serial.print(F("Sentinela iniciado | Alcance do alvo: "));
  Serial.print(Config::kDetectionRangeCm, 0);
  Serial.println(F(" cm"));
}

void loop() {
  while (Serial.available() > 0) {
    const char command = Serial.read();
    if (command == 'V') {
      radar.setVisualizationMode(true);
    } else if (command == 'H') {
      radar.setVisualizationMode(false);
    }
  }
  radar.update();
}
