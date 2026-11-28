const { parseDataLine: parseReadingLine } = window.EchoGuardProtocol;
const canvas = document.getElementById('radar');
const ctx = canvas.getContext('2d');
const connection = document.getElementById('connection');
const connectionText = document.getElementById('connectionText');
const readout = document.getElementById('readout');
const helpText = document.getElementById('helpText');
const connectBtn = document.getElementById('connectBtn');
const disconnectBtn = document.getElementById('disconnectBtn');
const demoBtn = document.getElementById('demoBtn');
const rangeSelect = document.getElementById('rangeSelect');

const sweeps = [];
const echoes = [];
const sweepLifeMs = 950;
const echoLifeMs = 5000;
let latest = null;
let latestAt = 0;
let serialPort = null;
let serialReader = null;
let readTask = null;
let commandTimer = null;
let demoTimer = null;
let closing = false;
let receivedData = false;

function setConnection(kind, message) {
  connection.className = `connection ${kind}`;
  connectionText.textContent = message;
  connectBtn.disabled = kind === 'connected';
  disconnectBtn.disabled = kind !== 'connected';
  demoBtn.disabled = kind === 'connected';
}

function acceptReading(reading) {
  latest = reading;
  latestAt = performance.now();
  sweeps.push({ angle: reading.angle, at: latestAt });
  if (sweeps.length > 400) sweeps.splice(0, sweeps.length - 400);
  if (reading.distance >= 0) {
    echoes.push({ angle: reading.angle, distance: reading.distance, at: latestAt });
    if (echoes.length > 800) echoes.splice(0, echoes.length - 800);
  }
  const state = demoTimer ? 'DEMONSTRAÇÃO' : reading.mode === 'TRACK' ? 'RASTREANDO' : 'BUSCANDO';
  const distance = reading.distance < 0 ? 'SEM ECO' : `${reading.distance.toFixed(1).replace('.', ',')} CM`;
  readout.textContent = `${state}  ·  ${reading.angle}°  ·  ${distance}`;
}

async function sendCommand(letter) {
  if (!serialPort?.writable) return;
  const writer = serialPort.writable.getWriter();
  try {
    await writer.write(new TextEncoder().encode(letter));
  } finally {
    writer.releaseLock();
  }
}

async function readSerial(port) {
  const reader = port.readable.getReader();
  serialReader = reader;
  const decoder = new TextDecoder();
  let pending = '';
  try {
    while (true) {
      const { value, done } = await reader.read();
      if (done) break;
      pending += decoder.decode(value, { stream: true });
      const lines = pending.split(/\r?\n/);
      pending = lines.pop() || '';
      if (pending.length > 256) pending = '';
      for (const line of lines) {
        const reading = parseReadingLine(line);
        if (!reading) continue;
        receivedData = true;
        acceptReading(reading);
      }
    }
  } catch (error) {
    if (!closing) helpText.textContent = `Leitura interrompida: ${error.message}`;
  } finally {
    reader.releaseLock();
    if (serialReader === reader) serialReader = null;
    if (serialPort === port && !closing) void disconnect(false);
  }
}

async function connect() {
  if (!('serial' in navigator)) {
    helpText.textContent = 'Conexão serial indisponível. Abra no Edge ou Chrome; no Brave ela vem desativada por padrão.';
    return;
  }
  let selectedPort;
  try {
    selectedPort = await navigator.serial.requestPort();
    await selectedPort.open({ baudRate: 115200 });
  } catch (error) {
    if (error.name !== 'NotFoundError') helpText.textContent = `Não foi possível abrir a porta: ${error.message}`;
    return;
  }

  stopDemo();
  sweeps.length = 0;
  echoes.length = 0;
  latest = null;
  readout.textContent = 'AGUARDANDO DADOS DO ARDUINO';
  serialPort = selectedPort;
  receivedData = false;
  setConnection('connected', 'Aguardando dados');
  helpText.textContent = 'O Uno pode reiniciar ao conectar. Aguarde alguns segundos.';
  readTask = readSerial(selectedPort);
  commandTimer = setInterval(() => {
    if (serialPort === selectedPort && !receivedData) {
      void sendCommand('V').catch(error => { helpText.textContent = `Falha ao ativar visualização: ${error.message}`; });
    } else if (receivedData) {
      clearInterval(commandTimer);
      commandTimer = null;
      setConnection('connected', 'Arduino conectado');
      helpText.textContent = '';
    }
  }, 1800);
}

async function disconnect(sendHuman = true) {
  if (!serialPort || closing) return;
  closing = true;
  clearInterval(commandTimer);
  commandTimer = null;
  const port = serialPort;
  if (sendHuman) {
    try { await sendCommand('H'); } catch { /* Porta removida. */ }
  }
  try { await serialReader?.cancel(); } catch { /* Porta removida. */ }
  try { await readTask; } catch { /* Leitura já interrompida. */ }
  try { await port.close(); } catch { /* Porta removida. */ }
  serialPort = null;
  serialReader = null;
  readTask = null;
  closing = false;
  setConnection('offline', 'Desconectado');
  readout.textContent = 'AGUARDANDO DADOS DO ARDUINO';
}

let demoAngle = 15;
let demoDirection = 1;
function stopDemo() {
  if (demoTimer) clearInterval(demoTimer);
  demoTimer = null;
  demoBtn.textContent = 'Demonstração';
}

function toggleDemo() {
  if (demoTimer) {
    stopDemo();
    setConnection('offline', 'Desconectado');
    readout.textContent = 'AGUARDANDO DADOS DO ARDUINO';
    return;
  }
  sweeps.length = 0;
  echoes.length = 0;
  demoBtn.textContent = 'Parar demo';
  setConnection('demo', 'Demonstração');
  helpText.textContent = 'Dados simulados. Conecte o Arduino para ver ecos reais.';
  demoTimer = setInterval(() => {
    const movingTarget = 75 + 17 * Math.sin(performance.now() / 2300);
    const nearTarget = Math.abs(demoAngle - movingTarget) < 7;
    const fartherObject = demoAngle > 132 && demoAngle < 147;
    const distance = nearTarget ? 36 + 3 * Math.sin(performance.now() / 600) : fartherObject ? 83 : -1;
    acceptReading({ angle: demoAngle, distance, mode: 'SCAN', target: -1 });
    demoAngle += demoDirection * 3;
    if (demoAngle >= 165 || demoAngle <= 15) demoDirection *= -1;
  }, 50);
}

function draw() {
  const { width, height } = canvas.getBoundingClientRect();
  const scale = Math.min(window.devicePixelRatio || 1, 2);
  const pixelWidth = Math.round(width * scale);
  const pixelHeight = Math.round(height * scale);
  if (canvas.width !== pixelWidth || canvas.height !== pixelHeight) {
    canvas.width = pixelWidth;
    canvas.height = pixelHeight;
  }
  ctx.setTransform(scale, 0, 0, scale, 0, 0);
  ctx.fillStyle = '#1b1b1b';
  ctx.fillRect(0, 0, width, height);

  const cx = width / 2;
  const cy = height - 24;
  const radius = Math.max(10, Math.min(width * 0.49, height - 55));
  const maxRange = Number(rangeSelect.value);
  const point = (angle, distance) => {
    const radians = angle * Math.PI / 180;
    const r = radius * distance / maxRange;
    return [cx + Math.cos(radians) * r, cy - Math.sin(radians) * r];
  };

  // Grade fina, como em um visor de sonar clássico.
  ctx.lineWidth = 1;
  ctx.strokeStyle = '#3f9d31';
  for (let i = 1; i <= 4; i++) {
    ctx.beginPath();
    ctx.arc(cx, cy, radius * i / 4, Math.PI, 2 * Math.PI);
    ctx.stroke();
  }
  ctx.strokeStyle = '#367a2d';
  for (const angle of [0, 30, 60, 90, 120, 150, 180]) {
    const edge = point(angle, maxRange);
    ctx.beginPath();
    ctx.moveTo(cx, cy);
    ctx.lineTo(...edge);
    ctx.stroke();
  }
  ctx.font = '11px Consolas, monospace';
  ctx.fillStyle = '#6dbd57';
  ctx.textAlign = 'center';
  for (let i = 1; i <= 4; i++) {
    ctx.fillText(`${Math.round(maxRange * i / 4)}`, cx + 19, cy - radius * i / 4 - 4);
  }
  for (const angle of [30, 60, 90, 120, 150]) {
    const [x, y] = point(angle, maxRange * 0.97);
    ctx.fillText(`${angle}°`, x, y - 6);
  }

  const now = performance.now();
  while (sweeps.length && now - sweeps[0].at > sweepLifeMs) sweeps.shift();
  while (echoes.length && now - echoes[0].at > echoLifeMs) echoes.shift();

  // As linhas verdes recentes deixam um rastro da varredura.
  for (const sweep of sweeps) {
    const alpha = Math.max(0, (1 - (now - sweep.at) / sweepLifeMs) * 0.55);
    const edge = point(sweep.angle, maxRange);
    ctx.strokeStyle = `rgba(46, 238, 57, ${alpha})`;
    ctx.lineWidth = 1;
    ctx.beginPath();
    ctx.moveTo(cx, cy);
    ctx.lineTo(...edge);
    ctx.stroke();
  }

  // Ecos aparecem como raios vermelhos até a distância medida.
  for (const echo of echoes) {
    if (echo.distance > maxRange) continue;
    const alpha = Math.max(0, 1 - (now - echo.at) / echoLifeMs);
    const edge = point(echo.angle, echo.distance);
    ctx.strokeStyle = `rgba(255, 35, 35, ${alpha * 0.85})`;
    ctx.lineWidth = echo.distance <= 50 ? 3 : 2;
    ctx.beginPath();
    ctx.moveTo(cx, cy);
    ctx.lineTo(...edge);
    ctx.stroke();
    ctx.fillStyle = `rgba(255, 65, 55, ${alpha})`;
    ctx.beginPath();
    ctx.arc(edge[0], edge[1], 2.5, 0, Math.PI * 2);
    ctx.fill();
  }

  if (latest && now - latestAt < 3000) {
    const edge = point(latest.angle, maxRange);
    ctx.strokeStyle = '#4cff4f';
    ctx.lineWidth = 2.5;
    ctx.shadowColor = '#4cff4f';
    ctx.shadowBlur = 12;
    ctx.beginPath();
    ctx.moveTo(cx, cy);
    ctx.lineTo(...edge);
    ctx.stroke();
    ctx.shadowBlur = 0;
  }
  ctx.fillStyle = '#64ff55';
  ctx.beginPath();
  ctx.arc(cx, cy, 4, 0, Math.PI * 2);
  ctx.fill();
  requestAnimationFrame(draw);
}

connectBtn.addEventListener('click', connect);
disconnectBtn.addEventListener('click', () => { void disconnect(); });
demoBtn.addEventListener('click', toggleDemo);
window.addEventListener('beforeunload', () => { if (serialPort) void disconnect(); });
if (!('serial' in navigator)) {
  helpText.textContent = 'Conexão serial indisponível. Use Edge ou Chrome; no Brave ela vem desativada por padrão.';
}
requestAnimationFrame(draw);
