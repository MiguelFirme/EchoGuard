#include "RadarScanner.h"

#include "Config.h"

void RadarScanner::begin() {
  pinMode(Config::kTriggerPin, OUTPUT);
  pinMode(Config::kEchoPin, INPUT);
  pinMode(Config::kAlertLedPin, OUTPUT);
  digitalWrite(Config::kTriggerPin, LOW);
  digitalWrite(Config::kAlertLedPin, LOW);

  angleDeg_ = Config::kMinAngleDeg;
  servo_.attach(Config::kServoPin);
  servo_.write(angleDeg_);
  lcd_.begin();
  lastMoveMs_ = millis();
  lastStatusMs_ = lastMoveMs_;
}

void RadarScanner::setVisualizationMode(bool enabled) {
  visualizationMode_ = enabled;
}

void RadarScanner::update() {
  // Mede em cada passo para detectar o alvo; resume o estado uma vez por segundo.
  if (millis() - lastMoveMs_ < Config::kSettleTimeMs) {
    return;
  }

  const float distanceCm = measureDistanceCm();
  digitalWrite(Config::kAlertLedPin,
               distanceCm >= Config::kMinDistanceCm &&
                       distanceCm < Config::kAlertLedRangeCm
                   ? HIGH
                   : LOW);
  processReading(distanceCm);

  if (visualizationMode_) {
    printVisualizationData(distanceCm);
  }
  if (millis() - lastStatusMs_ >= Config::kStatusIntervalMs) {
    if (!visualizationMode_) {
      printStatus(distanceCm);
    }
    if (mode_ == Mode::Tracking) {
      lcd_.showTracking(targetAngleDeg_, targetDistanceCm_);
    } else {
      lcd_.showSearching(angleDeg_, distanceCm);
    }
    lastStatusMs_ = millis();
  }

  if (mode_ == Mode::Searching && hasCandidate_) {
    // Confirma um eco no mesmo angulo antes de travar em um objeto pequeno.
    lastMoveMs_ = millis();
    return;
  }

  advanceServo();
  lastMoveMs_ = millis();
}

void RadarScanner::processReading(float distanceCm) {
  const bool found = distanceCm >= Config::kMinDistanceCm &&
                     distanceCm <= Config::kDetectionRangeCm;

  if (mode_ == Mode::Searching) {
    // Duas leituras consecutivas reduzem travamentos por ecos isolados.
    if (!found) {
      hasCandidate_ = false;
      return;
    }
    if (!hasCandidate_) {
      candidateAngleDeg_ = angleDeg_;
      hasCandidate_ = true;
      return;
    }

    mode_ = Mode::Tracking;
    targetAngleDeg_ = (static_cast<uint16_t>(candidateAngleDeg_) +
                       angleDeg_) / 2;
    targetDistanceCm_ = distanceCm;
    hitAngleSum_ = angleDeg_;
    hitCount_ = 1;
    missedPasses_ = 0;
    hasCandidate_ = false;
    return;
  }

  if (found) {
    hitAngleSum_ += angleDeg_;
    ++hitCount_;
    targetDistanceCm_ = distanceCm;
  }
}

void RadarScanner::finishTrackingPass() {
  if (hitCount_ > 0) {
    // Recentraliza a busca curta na media dos angulos que viram o alvo.
    targetAngleDeg_ = hitAngleSum_ / hitCount_;
    missedPasses_ = 0;
  } else if (++missedPasses_ >= Config::kLostPasses) {
    mode_ = Mode::Searching;
    hasCandidate_ = false;
    targetDistanceCm_ = -1.0f;
  }

  hitAngleSum_ = 0;
  hitCount_ = 0;
}

float RadarScanner::measureDistanceCm() {
  digitalWrite(Config::kTriggerPin, LOW);
  delayMicroseconds(2);
  digitalWrite(Config::kTriggerPin, HIGH);
  delayMicroseconds(10);
  digitalWrite(Config::kTriggerPin, LOW);

  const unsigned long echoUs =
      pulseIn(Config::kEchoPin, HIGH, Config::kEchoTimeoutUs);
  if (echoUs == 0) {
    return -1.0f;
  }

  const float distanceCm = echoUs * 0.0343f / 2.0f;
  if (distanceCm < Config::kMinDistanceCm ||
      distanceCm > Config::kMaxDistanceCm) {
    return -1.0f;
  }
  return distanceCm;
}

void RadarScanner::advanceServo() {
  int minAngle = Config::kMinAngleDeg;
  int maxAngle = Config::kMaxAngleDeg;
  if (mode_ == Mode::Tracking) {
    minAngle = max(minAngle,
                   static_cast<int>(targetAngleDeg_) - Config::kTrackingWindowDeg);
    maxAngle = min(maxAngle,
                   static_cast<int>(targetAngleDeg_) + Config::kTrackingWindowDeg);
  }

  int nextAngle = static_cast<int>(angleDeg_) +
                  direction_ * Config::kAngleStepDeg;
  if (nextAngle >= maxAngle || nextAngle <= minAngle) {
    const bool wasTracking = mode_ == Mode::Tracking;
    if (mode_ == Mode::Tracking) {
      finishTrackingPass();
      if (mode_ == Mode::Tracking) {
        minAngle = max(static_cast<int>(Config::kMinAngleDeg),
                       static_cast<int>(targetAngleDeg_) - Config::kTrackingWindowDeg);
        maxAngle = min(static_cast<int>(Config::kMaxAngleDeg),
                       static_cast<int>(targetAngleDeg_) + Config::kTrackingWindowDeg);
      } else {
        minAngle = Config::kMinAngleDeg;
        maxAngle = Config::kMaxAngleDeg;
      }
    }

    // Ao perder o alvo, continua a busca a partir da posicao atual.
    if (wasTracking && mode_ == Mode::Searching) {
      nextAngle = static_cast<int>(angleDeg_) +
                  direction_ * Config::kAngleStepDeg;
    } else {
      if (direction_ > 0) {
        nextAngle = maxAngle;
        direction_ = -1;
      } else {
        nextAngle = minAngle;
        direction_ = 1;
      }
    }
  }

  angleDeg_ = static_cast<uint8_t>(constrain(nextAngle, minAngle, maxAngle));
  servo_.write(angleDeg_);
}

void RadarScanner::printStatus(float distanceCm) {
  if (mode_ == Mode::Tracking) {
    Serial.print(F("RASTREANDO | Alvo: "));
    Serial.print(targetAngleDeg_);
    Serial.print(F(" graus | Distancia: "));
    Serial.print(targetDistanceCm_, 1);
    Serial.println(F(" cm"));
    return;
  }

  Serial.print(F("BUSCANDO | Angulo: "));
  Serial.print(angleDeg_);
  Serial.print(F(" graus | Distancia: "));
  if (distanceCm < 0) {
    Serial.println(F("sem leitura valida"));
  } else {
    Serial.print(distanceCm, 1);
    Serial.println(F(" cm"));
  }
}

void RadarScanner::printVisualizationData(float distanceCm) {
  // DATA,angulo,distancia,modo,angulo_do_alvo
  Serial.print(F("DATA,"));
  Serial.print(angleDeg_);
  Serial.print(',');
  Serial.print(distanceCm, 1);
  Serial.print(',');
  Serial.print(mode_ == Mode::Tracking ? F("TRACK") : F("SCAN"));
  Serial.print(',');
  if (mode_ == Mode::Tracking) {
    Serial.println(targetAngleDeg_);
  } else {
    Serial.println(-1);
  }
}
