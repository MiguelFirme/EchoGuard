#include "src/RadarScanner.h"

RadarScanner radar;

void setup() {
  Serial.begin(115200);
  radar.begin();
  Serial.println(F("Sentinela iniciado | Alcance do alvo: 50 cm"));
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
