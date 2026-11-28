"""Parser do protocolo serial enviado pelo EchoGuard em modo visual."""

from dataclasses import dataclass
import math


@dataclass(frozen=True)
class Reading:
    angle: int
    distance_cm: float
    mode: str
    target_angle: int


def parse_data_line(line: str) -> Reading | None:
    """Converte DATA,angulo,distancia,modo,alvo; ignora outras linhas."""
    parts = line.strip().split(",")
    if len(parts) != 5 or parts[0] != "DATA":
        return None

    try:
        angle = int(parts[1])
        distance = float(parts[2])
        target = int(parts[4])
    except ValueError:
        return None

    mode = parts[3]
    if not 0 <= angle <= 180 or not math.isfinite(distance):
        return None
    if distance != -1.0 and not 2.0 <= distance <= 400.0:
        return None
    if mode == "SCAN" and target != -1:
        return None
    if mode == "TRACK" and not 0 <= target <= 180:
        return None
    if mode not in ("SCAN", "TRACK"):
        return None
    return Reading(angle, distance, mode, target)
