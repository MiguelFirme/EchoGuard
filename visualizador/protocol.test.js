const test = require('node:test');
const assert = require('node:assert/strict');
const { parseDataLine } = require('./protocol');

test('interpreta uma medição de busca e uma de acompanhamento', () => {
  assert.deepEqual(parseDataLine('DATA,84,-1.0,SCAN,-1\r'), {
    angle: 84, distance: -1, mode: 'SCAN', target: -1,
  });
  assert.deepEqual(parseDataLine('DATA,96,35.2,TRACK,93'), {
    angle: 96, distance: 35.2, mode: 'TRACK', target: 93,
  });
});

test('ignora mensagens humanas e dados corrompidos', () => {
  for (const line of [
    'Sentinela iniciado | Alcance do alvo: 20 cm',
    'BUSCANDO | Angulo: 84 graus',
    'DATA,181,35.2,TRACK,90',
    'DATA,84,NaN,TRACK,90',
    'DATA,84,35.2,TRACK,-1',
    'DATA,84,35.2,SCAN,90',
    'DATA,84,35.2,SCAN,-1,extra',
  ]) {
    assert.equal(parseDataLine(line), null);
  }
});
