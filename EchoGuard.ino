#include "src/RadarScanner.h"

RadarScanner radar;

void setup() {
  Serial.begin(115200);
  radar.begin();
  Serial.println(F("Sentinela iniciado | Alcance do alvo: 50 cm"));
}

void loop() {
  radar.update();
}
