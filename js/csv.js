export function parseCSV(text) {
  const lines = text.replace(/^\uFEFF/, '').trim().split(/\r?\n/);
  if (lines.length < 2) throw new Error('CSV has no data');
  const header = lines[0].split(',').map(x => x.trim().toLowerCase()), required = ['timestamp','open','high','low','close','volume'];
  const indexes = required.map(name => header.indexOf(name));
  if (indexes.some(index => index < 0)) throw new Error(`Required columns: ${required.join(', ')}`);
  const bars = [];
  for (let line = 1; line < lines.length; line++) {
    const cells = lines[line].split(','), numbers = indexes.slice(1).map(index => Number(cells[index]));
    if (cells.length < header.length || numbers.some(value => !Number.isFinite(value))) continue;
    bars.push({timestamp:cells[indexes[0]].trim(), open:numbers[0], high:numbers[1], low:numbers[2], close:numbers[3], volume:numbers[4]});
  }
  if (!bars.length) throw new Error('No recognizable market rows');
  return bars;
}
