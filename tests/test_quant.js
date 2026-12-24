// Run with: node tests/test_quant.js
const fs = require('fs'), path = require('path'), assert = require('assert');
global.window = global;
require('../assets/quant_math.js');
const M = global.IDHQuantMath;
const near = (a, b, tol = 1e-6) => assert(Math.abs(a - b) < tol, `${a} is not ${b}`);
const yr = o => Object.entries(o).map(([key, val]) => ({ key, label: key, val }));

// A missing year must not be read as a one-year step
const gap = yr({ 1995: 100, 2003: 200, 2004: 210, 2005: 220 });
assert.deepStrictEqual(M.transformSeries(gap, 'diff', 'YEAR').map(r => r.key), ['2004', '2005']);
assert.deepStrictEqual(M.transformSeries(gap, 'yoy', 'YEAR').map(r => r.key), ['2004', '2005']);
assert.deepStrictEqual(M.transformSeries(gap, 'ma3', 'YEAR').map(r => r.key), ['2005']);

// Year-on-year in monthly data compares with the same month
const months = [];
for (let i = 0; i < 30; i++) {
  const key = `${2020 + Math.floor(i / 12)}-${String(i % 12 + 1).padStart(2, '0')}`;
  if (key !== '2020-05') months.push({ key, label: key, val: 100 + i });
}
const yoy = M.transformSeries(months, 'yoy', 'MONTH');
assert(!yoy.some(r => r.key === '2021-05'));
near(yoy.find(r => r.key === '2021-06').val, (117 - 105) / 105 * 100);

// Lag correlation finds the true lead and skips the gap
const base = [3, 7, 1, 9, 4, 8, 2, 6, 5, 11, 0, 10];
const pairs = base.map((v, i) => ({ key: String(2000 + i), label: '', x: v, y: i > 1 ? base[i - 2] : 5 }));
const ccf = M.crossCorrelation(pairs, 3);
near(ccf.find(c => c.lag === 2).r, 1);

// Newey-West reference values from statsmodels 0.15 (HAC, small-sample correction)
const ref = JSON.parse(fs.readFileSync(path.join(__dirname, 'newey_west_reference.json')));
const nw = M.bivariateOLS(ref.x.map((x, i) => ({ label: '', x, y: ref.y[i] })));
near(nw.slope, ref.slope); near(nw.seSlopeHac, ref.se); near(nw.pSlopeHac, ref.p, 1e-5); assert.strictEqual(nw.hacLags, ref.lags);

// Two unrelated random walks: levels correlate, changes do not
const ch = M.changesOLS(ref.x.map((x, i) => ({ key: String(1950 + i), label: '', x, y: ref.y[i] })));
near(ch.r, ref.r_changes);
console.log('Quantitative Studio tests: OK');
