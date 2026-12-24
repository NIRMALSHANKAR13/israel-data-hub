/* Israel Data Hub: Quantitative & Econometric Engine (v1.0 — Zero Dependencies) */
(function (global) {
  'use strict';

  function logGamma(z) {
    const p = [
      676.5203681218851, -1259.1392167224028, 771.32342877765313,
      -176.61502916214059, 12.507343278686905, -0.13857109526572012,
      9.9843695780195716e-6, 1.5056327351493116e-7
    ];
    if (z < 0.5) return Math.log(Math.PI / Math.sin(Math.PI * z)) - logGamma(1 - z);
    z -= 1;
    let x = 0.99999999999980993;
    for (let i = 0; i < p.length; i++) x += p[i] / (z + i + 1);
    const t = z + p.length - 0.5;
    return 0.5 * Math.log(2 * Math.PI) + (z + 0.5) * Math.log(t) - t + Math.log(x);
  }

  function betacf(a, b, x) {
    const MAXIT = 200, EPS = 3e-12, FPMIN = 1e-30;
    let qab = a + b, qap = a + 1, qam = a - 1;
    let c = 1, d = 1 - qab * x / qap;
    if (Math.abs(d) < FPMIN) d = FPMIN;
    d = 1 / d;
    let h = d;
    for (let m = 1; m <= MAXIT; m++) {
      const m2 = 2 * m;
      let aa = m * (b - m) * x / ((qam + m2) * (a + m2));
      d = 1 + aa * d; if (Math.abs(d) < FPMIN) d = FPMIN;
      c = 1 + aa / c; if (Math.abs(c) < FPMIN) c = FPMIN;
      d = 1 / d; h *= d * c;
      aa = -(a + m) * (qab + m) * x / ((a + m2) * (qap + m2));
      d = 1 + aa * d; if (Math.abs(d) < FPMIN) d = FPMIN;
      c = 1 + aa / c; if (Math.abs(c) < FPMIN) c = FPMIN;
      d = 1 / d;
      const del = d * c;
      h *= del;
      if (Math.abs(del - 1) < EPS) break;
    }
    return h;
  }

  function betaInc(a, b, x) {
    if (x <= 0) return 0;
    if (x >= 1) return 1;
    const bt = Math.exp(
      logGamma(a + b) - logGamma(a) - logGamma(b) +
      a * Math.log(x) + b * Math.log(1 - x)
    );
    if (x < (a + 1) / (a + b + 2)) return bt * betacf(a, b, x) / a;
    return 1 - bt * betacf(b, a, 1 - x) / b;
  }

  function tPValue(t, df) {
    if (!Number.isFinite(t) || !Number.isFinite(df) || df <= 0) return null;
    if (t === 0) return 1;
    const x = df / (df + t * t);
    return Math.min(1, Math.max(0, betaInc(df / 2, 0.5, x)));
  }

  function fPValue(f, d1, d2) {
    if (!Number.isFinite(f) || d1 <= 0 || d2 <= 0) return null;
    if (f <= 0) return 1;
    const x = d2 / (d2 + d1 * f);
    return Math.min(1, Math.max(0, betaInc(d2 / 2, d1 / 2, x)));
  }

  function tCrit95(df) {
    if (!Number.isFinite(df) || df < 1) return 1.96;
    let lo = 0, hi = 120;
    for (let i = 0; i < 48; i++) {
      const mid = (lo + hi) / 2;
      if (tPValue(mid, df) > 0.05) lo = mid; else hi = mid;
    }
    return (lo + hi) / 2;
  }

  function sigStars(p) {
    if (p === null || !Number.isFinite(p)) return '';
    if (p < 0.001) return '***';
    if (p < 0.01) return '**';
    if (p < 0.05) return '*';
    if (p < 0.1) return '†';
    return '';
  }

  function quantile(sorted, q) {
    const n = sorted.length;
    if (!n) return null;
    const pos = (n - 1) * q;
    const base = Math.floor(pos);
    const rest = pos - base;
    return sorted[base + 1] !== undefined
      ? sorted[base] + rest * (sorted[base + 1] - sorted[base])
      : sorted[base];
  }

  function describe(rows) {
    // rows: [{ label, val }]
    const clean = rows.filter(r => r && Number.isFinite(r.val));
    const n = clean.length;
    if (!n) return null;
    const vals = clean.map(r => r.val);
    const sorted = vals.slice().sort((a, b) => a - b);
    const sum = vals.reduce((s, v) => s + v, 0);
    const mean = sum / n;
    const median = quantile(sorted, 0.5);
    const q1 = quantile(sorted, 0.25);
    const q3 = quantile(sorted, 0.75);
    const p10 = quantile(sorted, 0.10);
    const p90 = quantile(sorted, 0.90);
    const iqr = q3 - q1;

    let minRow = clean[0], maxRow = clean[0];
    for (const r of clean) {
      if (r.val < minRow.val) minRow = r;
      if (r.val > maxRow.val) maxRow = r;
    }

    let m2 = 0, m3 = 0, m4 = 0;
    for (const v of vals) {
      const d = v - mean;
      m2 += d * d; m3 += d * d * d; m4 += d * d * d * d;
    }
    const variance = n > 1 ? m2 / (n - 1) : 0;
    const sd = Math.sqrt(variance);
    const cv = mean !== 0 ? Math.abs(sd / mean) * 100 : null;
    let skewness = null, kurtosis = null;
    if (n >= 3 && sd > 0) {
      skewness = (n / ((n - 1) * (n - 2))) * (m3 / Math.pow(sd, 3));
    }
    if (n >= 4 && sd > 0) {
      const term1 = (n * (n + 1)) / ((n - 1) * (n - 2) * (n - 3)) * (m4 / Math.pow(sd, 4));
      const term2 = (3 * (n - 1) * (n - 1)) / ((n - 2) * (n - 3));
      kurtosis = term1 - term2;
    }

    const first = clean[0], last = clean[n - 1];
    const totalChange = last.val - first.val;
    const totalPct = first.val !== 0 ? (totalChange / Math.abs(first.val)) * 100 : null;

    // Linear time-trend OLS against index t = 0..n-1
    let trend = null;
    if (n >= 3) {
      trend = bivariateOLS(clean.map((r, i) => ({ label: r.label, x: i, y: r.val })));
    }

    // Outliers |Z| >= 2
    const outliers = sd > 0
      ? clean.map(r => ({ label: r.label, val: r.val, z: (r.val - mean) / sd }))
             .filter(r => Math.abs(r.z) >= 2.0)
      : [];

    return {
      n, sum, mean, median, q1, q3, iqr, p10, p90,
      min: minRow.val, minLabel: minRow.label,
      max: maxRow.val, maxLabel: maxRow.label,
      variance, sd, cv, skewness, kurtosis,
      first, last, totalChange, totalPct, trend, outliers
    };
  }

  // Position of a period on the calendar: 2024 -> 2024, 2024-03 -> 24291, K07 -> 7. Null if unknown.
  function periodIndex(key) {
    const s = String(key || '');
    let m = s.match(/^((?:19|20)\d{2})-(\d{2})$/);
    if (m) return Number(m[1]) * 12 + Number(m[2]);
    m = s.match(/^K?(\d{1,4})$/);
    return m ? Number(m[1]) : null;
  }

  // Calendar positions of all rows plus the normal distance between two of them (1 for monthly or
  // yearly data, 3 for quarterly data stored by month). Falls back to row numbers for unknown keys.
  function calendar(rows) {
    let pos = rows.map(r => periodIndex(r.key));
    if (pos.some(p => p === null)) pos = rows.map((_, i) => i);
    const count = new Map();
    for (let i = 1; i < pos.length; i++) {
      const g = pos[i] - pos[i - 1];
      count.set(g, (count.get(g) || 0) + 1);
    }
    let step = 1, best = 0;
    count.forEach((c, g) => { if (g > 0 && c > best) { best = c; step = g; } });
    return { pos, step, at: new Map(pos.map((p, i) => [p, i])) };
  }

  // Change against the period exactly `back` calendar units earlier; skipped where that period is missing.
  function changeFrom(rows, back, fn) {
    const cal = calendar(rows), gap = back || cal.step, out = [];
    rows.forEach((r, i) => {
      const j = cal.at.get(cal.pos[i] - gap);
      if (j === undefined) return;
      const val = fn(r.val, rows[j].val);
      if (val !== null) out.push({ ...r, val });
    });
    return out;
  }

  function transformSeries(rows, mode, axis) {
    // rows: [{ key, label, val }], in time order
    const pctChange = (a, b) => (b !== 0 ? ((a - b) / Math.abs(b)) * 100 : null);
    if (!rows.length || mode === 'raw') return rows.map(r => ({ ...r }));
    if (mode === 'diff') {
      return changeFrom(rows, 0, (a, b) => a - b);
    }
    if (mode === 'pct') {
      return changeFrom(rows, 0, pctChange);
    }
    if (mode === 'yoy') {
      return changeFrom(rows, axis === 'MONTH' ? 12 : 1, pctChange);
    }
    if (mode === 'ma3' || mode === 'ma6' || mode === 'ma12') {
      const w = Number(mode.slice(2));
      const cal = calendar(rows);
      const out = [];
      for (let i = w - 1; i < rows.length; i++) {
        if (cal.pos[i] - cal.pos[i - w + 1] !== (w - 1) * cal.step) continue; // gap inside the window
        let s = 0;
        for (let j = i - w + 1; j <= i; j++) s += rows[j].val;
        out.push({ ...rows[i], val: s / w });
      }
      return out;
    }
    if (mode === 'zscore') {
      const st = describe(rows);
      if (!st || !st.sd) return [];
      return rows.map(r => ({ ...r, val: (r.val - st.mean) / st.sd }));
    }
    if (mode === 'index100') {
      const base = rows.find(r => r.val !== 0);
      if (!base) return [];
      return rows.map(r => ({ ...r, val: (r.val / base.val) * 100 }));
    }
    if (mode === 'log') {
      return rows.filter(r => r.val > 0).map(r => ({ ...r, val: Math.log(r.val) }));
    }
    return rows.map(r => ({ ...r }));
  }

  function rankArray(arr) {
    const indexed = arr.map((v, i) => ({ v, i })).sort((a, b) => a.v - b.v);
    const ranks = new Array(arr.length);
    for (let i = 0; i < indexed.length; ) {
      let j = i;
      while (j + 1 < indexed.length && indexed[j + 1].v === indexed[i].v) j++;
      const avgRank = (i + j) / 2 + 1;
      for (let k = i; k <= j; k++) ranks[indexed[k].i] = avgRank;
      i = j + 1;
    }
    return ranks;
  }

  function bivariateOLS(pairs) {
    // pairs: [{ label, x, y }]
    const clean = pairs.filter(p => Number.isFinite(p.x) && Number.isFinite(p.y));
    const n = clean.length;
    if (n < 3) return { n, error: 'insufficient' };

    let sx = 0, sy = 0;
    for (const p of clean) { sx += p.x; sy += p.y; }
    const mx = sx / n, my = sy / n;

    let sxx = 0, syy = 0, sxy = 0;
    for (const p of clean) {
      const dx = p.x - mx, dy = p.y - my;
      sxx += dx * dx; syy += dy * dy; sxy += dx * dy;
    }
    if (sxx <= 0 || syy <= 0) return { n, error: 'constant' };

    const slope = sxy / sxx;
    const intercept = my - slope * mx;
    const r = sxy / Math.sqrt(sxx * syy);
    const r2 = r * r;
    const df = n - 2;
    const adjR2 = 1 - (1 - r2) * (n - 1) / df;

    let sse = 0, dwNum = 0;
    const residuals = [];
    for (let i = 0; i < n; i++) {
      const yhat = intercept + slope * clean[i].x;
      const e = clean[i].y - yhat;
      sse += e * e;
      if (i > 0) dwNum += Math.pow(e - residuals[i - 1].resid, 2);
      residuals.push({ label: clean[i].label, x: clean[i].x, y: clean[i].y, yhat, resid: e });
    }
    const mse = sse / df;
    const rmse = Math.sqrt(sse / n);
    const seResid = Math.sqrt(mse);
    const seSlope = seResid / Math.sqrt(sxx);
    const seIntercept = seResid * Math.sqrt(1 / n + (mx * mx) / sxx);
    const tSlope = seSlope > 0 ? slope / seSlope : null;
    const pSlope = tSlope !== null ? tPValue(tSlope, df) : null;
    const tc = tCrit95(df);
    const ciLo = slope - tc * seSlope;
    const ciHi = slope + tc * seSlope;
    const durbinWatson = sse > 0 ? dwNum / sse : null;

    // Newey-West (HAC) standard error of the slope: valid when residuals are correlated over time
    const hacLags = Math.min(n - 2, Math.floor(4 * Math.pow(n / 100, 2 / 9)));
    const score = residuals.map(q => (q.x - mx) * q.resid);
    let meat = score.reduce((a, s) => a + s * s, 0);
    for (let l = 1; l <= hacLags; l++) {
      let g = 0;
      for (let i = l; i < n; i++) g += score[i] * score[i - l];
      meat += 2 * (1 - l / (hacLags + 1)) * g;
    }
    const seSlopeHac = Math.sqrt(Math.max(0, meat) * (n / df)) / sxx;
    const tSlopeHac = seSlopeHac > 0 ? slope / seSlopeHac : null;
    const pSlopeHac = tSlopeHac !== null ? tPValue(tSlopeHac, df) : null;
    const ciLoHac = slope - tc * seSlopeHac;
    const ciHiHac = slope + tc * seSlopeHac;

    // Spearman rank correlation
    const rx = rankArray(clean.map(p => p.x));
    const ry = rankArray(clean.map(p => p.y));
    let rmX = 0, rmY = 0;
    for (let i = 0; i < n; i++) { rmX += rx[i]; rmY += ry[i]; }
    rmX /= n; rmY /= n;
    let rsxx = 0, rsyy = 0, rsxy = 0;
    for (let i = 0; i < n; i++) {
      const dx = rx[i] - rmX, dy = ry[i] - rmY;
      rsxx += dx * dx; rsyy += dy * dy; rsxy += dx * dy;
    }
    const spearmanRho = (rsxx > 0 && rsyy > 0) ? rsxy / Math.sqrt(rsxx * rsyy) : null;
    const tSpear = (spearmanRho !== null && Math.abs(spearmanRho) < 0.999999)
      ? spearmanRho * Math.sqrt(df / (1 - spearmanRho * spearmanRho))
      : null;
    const pSpear = tSpear !== null ? tPValue(tSpear, df) : (spearmanRho !== null ? 0 : null);

    // 95% confidence band points along X
    const xs = clean.map(p => p.x);
    const minX = Math.min(...xs), maxX = Math.max(...xs);
    const band = [];
    const steps = 28;
    for (let i = 0; i <= steps; i++) {
      const x = minX + (maxX - minX) * (i / steps);
      const yhat = intercept + slope * x;
      const seFit = seResid * Math.sqrt(1 / n + Math.pow(x - mx, 2) / sxx);
      band.push({ x, yhat, lo: yhat - tc * seFit, hi: yhat + tc * seFit });
    }

    return {
      n, df, mx, my, slope, intercept, r, r2, adjR2,
      seSlope, seIntercept, tSlope, pSlope, ciLo, ciHi,
      seSlopeHac, tSlopeHac, pSlopeHac, ciLoHac, ciHiHac, hacLags,
      seResid, rmse, durbinWatson, spearmanRho, pSpear,
      residuals, band
    };
  }

  function crossCorrelation(pairs, maxLag) {
    // pairs ordered chronologically: [{ key, label, x, y }]. Lags follow the calendar, so a missing
    // year is never treated as if the years around it were neighbours.
    const cal = calendar(pairs);
    // lag k > 0 => X(t - k) vs Y(t) (X leads Y by k periods)
    const out = [];
    for (let k = -maxLag; k <= maxLag; k++) {
      const shifted = [];
      for (let t = 0; t < pairs.length; t++) {
        const tx = cal.at.get(cal.pos[t] - k * cal.step);
        if (tx !== undefined) {
          shifted.push({ label: pairs[t].label, x: pairs[tx].x, y: pairs[t].y });
        }
      }
      const res = shifted.length >= 4 ? bivariateOLS(shifted) : null;
      out.push({
        lag: k,
        n: shifted.length,
        r: res && !res.error ? res.r : null,
        p: res && !res.error ? res.pSlopeHac : null
      });
    }
    return out;
  }

  // The same regression on period-to-period changes. Two series that merely trend together
  // usually lose their correlation here.
  function changesOLS(pairs) {
    const dx = changeFrom(pairs.map(p => ({ ...p, val: p.x })), 0, (a, b) => a - b);
    const dy = new Map(changeFrom(pairs.map(p => ({ ...p, val: p.y })), 0, (a, b) => a - b).map(r => [r.key, r.val]));
    return bivariateOLS(dx.filter(r => dy.has(r.key)).map(r => ({ key: r.key, label: r.label, x: r.val, y: dy.get(r.key) })));
  }

  function invertMatrix(mat) {
    const n = mat.length;
    const aug = mat.map((row, i) => [
      ...row.slice(),
      ...Array.from({ length: n }, (_, j) => (i === j ? 1 : 0))
    ]);
    for (let col = 0; col < n; col++) {
      let pivot = col;
      for (let r = col + 1; r < n; r++) {
        if (Math.abs(aug[r][col]) > Math.abs(aug[pivot][col])) pivot = r;
      }
      if (Math.abs(aug[pivot][col]) < 1e-11) return null;
      [aug[col], aug[pivot]] = [aug[pivot], aug[col]];
      const div = aug[col][col];
      for (let j = 0; j < 2 * n; j++) aug[col][j] /= div;
      for (let r = 0; r < n; r++) {
        if (r === col) continue;
        const factor = aug[r][col];
        for (let j = 0; j < 2 * n; j++) aug[r][j] -= factor * aug[col][j];
      }
    }
    return aug.map(row => row.slice(n));
  }

  function multipleOLS(rows, yCol, xCols) {
    // rows: [{ label, vals: [y, x1, x2, ...] }] -> pass y values & x matrix directly
    const k = xCols.length;
    const n = rows.length;
    if (k < 1 || n <= k + 2) return { n, k, error: 'insufficient' };

    const p = k + 1; // intercept + k predictors
    const X = rows.map(r => [1, ...xCols.map(c => r[c])]);
    const Y = rows.map(r => r[yCol]);

    // XtX and XtY
    const XtX = Array.from({ length: p }, () => new Array(p).fill(0));
    const XtY = new Array(p).fill(0);
    for (let i = 0; i < n; i++) {
      for (let a = 0; a < p; a++) {
        XtY[a] += X[i][a] * Y[i];
        for (let b = 0; b < p; b++) XtX[a][b] += X[i][a] * X[i][b];
      }
    }

    const inv = invertMatrix(XtX);
    if (!inv) return { n, k, error: 'collinear' };

    const beta = new Array(p).fill(0);
    for (let a = 0; a < p; a++) {
      for (let b = 0; b < p; b++) beta[a] += inv[a][b] * XtY[b];
    }

    const my = Y.reduce((s, v) => s + v, 0) / n;
    let sst = 0, sse = 0, dwNum = 0;
    const fitted = [];
    for (let i = 0; i < n; i++) {
      let yhat = 0;
      for (let a = 0; a < p; a++) yhat += X[i][a] * beta[a];
      const e = Y[i] - yhat;
      sst += Math.pow(Y[i] - my, 2);
      sse += e * e;
      if (i > 0) dwNum += Math.pow(e - fitted[i - 1].resid, 2);
      fitted.push({ label: rows[i].label, y: Y[i], yhat, resid: e });
    }
    if (sst <= 0) return { n, k, error: 'constant_y' };

    const dfModel = k;
    const dfResid = n - k - 1;
    const r2 = 1 - sse / sst;
    const adjR2 = 1 - (1 - r2) * (n - 1) / dfResid;
    const mse = sse / dfResid;
    const seResid = Math.sqrt(mse);
    const ssr = sst - sse;
    const fStat = mse > 0 ? (ssr / dfModel) / mse : null;
    const fP = fStat !== null ? fPValue(fStat, dfModel, dfResid) : null;
    const aic = sse > 0 ? n * Math.log(sse / n) + 2 * p : null;
    const bic = sse > 0 ? n * Math.log(sse / n) + p * Math.log(n) : null;
    const durbinWatson = sse > 0 ? dwNum / sse : null;
    const tc = tCrit95(dfResid);

    // Sample SDs for standardized betas & correlation matrix for VIF
    const sdY = Math.sqrt(sst / (n - 1));
    const xMeans = xCols.map(c => rows.reduce((s, r) => s + r[c], 0) / n);
    const xSds = xCols.map((c, idx) => {
      const v = rows.reduce((s, r) => s + Math.pow(r[c] - xMeans[idx], 2), 0) / (n - 1);
      return Math.sqrt(v);
    });

    let vifs = new Array(k).fill(1);
    if (k >= 2) {
      const Rxx = Array.from({ length: k }, () => new Array(k).fill(0));
      for (let a = 0; a < k; a++) {
        for (let b = 0; b < k; b++) {
          if (a === b) { Rxx[a][b] = 1; continue; }
          let cov = 0;
          for (let i = 0; i < n; i++) cov += (rows[i][xCols[a]] - xMeans[a]) * (rows[i][xCols[b]] - xMeans[b]);
          Rxx[a][b] = (xSds[a] > 0 && xSds[b] > 0) ? (cov / (n - 1)) / (xSds[a] * xSds[b]) : 0;
        }
      }
      const invR = invertMatrix(Rxx);
      if (invR) vifs = invR.map((row, idx) => row[idx]);
    }

    const coefs = [];
    for (let a = 0; a < p; a++) {
      const b = beta[a];
      const se = Math.sqrt(Math.max(0, mse * inv[a][a]));
      const t = se > 0 ? b / se : null;
      const pv = t !== null ? tPValue(t, dfResid) : null;
      const stdBeta = a === 0 ? null : (sdY > 0 ? b * (xSds[a - 1] / sdY) : null);
      const stdSe = a === 0 ? null : (sdY > 0 ? se * (xSds[a - 1] / sdY) : null);
      coefs.push({
        key: a === 0 ? '__intercept__' : xCols[a - 1],
        beta: b,
        se,
        stdBeta,
        stdSe,
        t,
        p: pv,
        ciLo: b - tc * se,
        ciHi: b + tc * se,
        stdCiLo: stdBeta !== null ? stdBeta - tc * stdSe : null,
        stdCiHi: stdBeta !== null ? stdBeta + tc * stdSe : null,
        vif: a === 0 ? null : vifs[a - 1]
      });
    }

    return {
      n, k, dfModel, dfResid, r2, adjR2, fStat, fP,
      seResid, aic, bic, durbinWatson, coefs, fitted
    };
  }

  function buildHistogram(values, maxBins) {
    const clean = values.filter(Number.isFinite);
    const n = clean.length;
    if (n < 2) return [];
    const min = Math.min(...clean), max = Math.max(...clean);
    if (min === max) return [{ lo: min, hi: max, count: n, pct: 100 }];
    const sturges = Math.ceil(Math.log2(n) + 1);
    const binCount = Math.max(4, Math.min(maxBins || 14, sturges));
    const width = (max - min) / binCount;
    const bins = Array.from({ length: binCount }, (_, i) => ({
      lo: min + i * width,
      hi: min + (i + 1) * width,
      count: 0
    }));
    for (const v of clean) {
      let idx = Math.floor((v - min) / width);
      if (idx >= binCount) idx = binCount - 1;
      if (idx < 0) idx = 0;
      bins[idx].count++;
    }
    return bins.map(b => ({ ...b, pct: (b.count / n) * 100 }));
  }

  function analyzeCrossSection(items) {
    // items: [{ name, val }]
    const clean = items.filter(it => it && Number.isFinite(it.val));
    const n = clean.length;
    if (!n) return null;

    const desc = describe(clean.map(it => ({ label: it.name, val: it.val })));
    const hasNeg = clean.some(it => it.val < 0);
    const descSorted = clean.slice().sort((a, b) => b.val - a.val);
    const ascSorted = descSorted.slice().reverse();
    const total = desc.sum;

    let hhi = null, hhi10k = null, effectiveN = null, gini = null;
    let cr1 = null, cr3 = null, cr5 = null, cr10 = null, pareto80 = null;
    let lorenz = [];

    if (!hasNeg && total > 0) {
      let sumSq = 0;
      for (const it of descSorted) {
        const s = it.val / total;
        sumSq += s * s;
      }
      hhi = sumSq;
      hhi10k = sumSq * 10000;
      effectiveN = sumSq > 0 ? 1 / sumSq : null;

      const topSum = k => descSorted.slice(0, k).reduce((s, it) => s + it.val, 0) / total * 100;
      cr1 = topSum(1);
      cr3 = topSum(Math.min(3, n));
      cr5 = topSum(Math.min(5, n));
      cr10 = topSum(Math.min(10, n));

      let cum = 0;
      for (let i = 0; i < n; i++) {
        cum += descSorted[i].val / total;
        if (pareto80 === null && cum >= 0.8) pareto80 = i + 1;
      }

      // Exact Gini & Lorenz curve (ascending order)
      let num = 0;
      lorenz.push({ popPct: 0, valPct: 0, name: '' });
      let ascCum = 0;
      for (let i = 0; i < n; i++) {
        num += (2 * (i + 1) - n - 1) * ascSorted[i].val;
        ascCum += ascSorted[i].val;
        lorenz.push({
          popPct: ((i + 1) / n) * 100,
          valPct: (ascCum / total) * 100,
          name: ascSorted[i].name
        });
      }
      gini = num / (n * total);
    }

    let running = 0;
    const ranked = descSorted.map((it, i) => {
      running += it.val;
      const sharePct = (!hasNeg && total > 0) ? (it.val / total) * 100 : null;
      const cumPct = (!hasNeg && total > 0) ? (running / total) * 100 : null;
      const z = desc.sd > 0 ? (it.val - desc.mean) / desc.sd : 0;
      return { rank: i + 1, name: it.name, val: it.val, sharePct, cumPct, z };
    });

    const histogram = buildHistogram(clean.map(it => it.val), 12);

    return {
      n, hasNeg, desc, hhi, hhi10k, effectiveN, gini,
      cr1, cr3, cr5, cr10, pareto80, lorenz, ranked, histogram
    };
  }

  global.IDHQuantMath = {
    tPValue, fPValue, tCrit95, sigStars, quantile,
    periodIndex, describe, transformSeries, bivariateOLS, changesOLS, crossCorrelation,
    multipleOLS, buildHistogram, analyzeCrossSection
  };
})(window);
