// Formato emitido pelo Arduino no modo visual: DATA,angulo,distancia,modo,alvo
function parseDataLine(line) {
  const parts = line.trim().split(',');
  if (parts.length !== 5 || parts[0] !== 'DATA') return null;

  const angle = Number(parts[1]);
  const distance = Number(parts[2]);
  const mode = parts[3];
  const target = Number(parts[4]);
  if (!Number.isInteger(angle) || angle < 0 || angle > 180 ||
      !Number.isFinite(distance) || (distance !== -1 && (distance < 2 || distance > 400)) ||
      !['SCAN', 'TRACK'].includes(mode) ||
      !Number.isInteger(target) || target < -1 || target > 180 ||
      (mode === 'SCAN' && target !== -1) ||
      (mode === 'TRACK' && target === -1)) {
    return null;
  }
  return { angle, distance, mode, target };
}

if (typeof window !== 'undefined') window.EchoGuardProtocol = { parseDataLine };
if (typeof module !== 'undefined') module.exports = { parseDataLine };
