/* Israel Data Hub: Quantitative Studio Companion UI (v2.2.0 — Cite, Deep-Links, Presets, Residuals) */
(function () {
  'use strict';

  if (window.__IDH_QUANT_V2__) return;
  window.__IDH_QUANT_V2__ = true;

  const COLOR_A = '#1F3A52';
  const COLOR_B = '#7A1C2E';
  const COLOR_C = '#2A7B6F';
  const PALETTE = ['#1F3A52', '#7A1C2E', '#2A7B6F', '#B87333', '#2E6F95', '#8C6D46'];
  const csvCache = {};
  const stateByRoot = new WeakMap();

  const T = {
    en: {
      badge: 'Econometrics & Statistics',
      cardTitle: 'Quantitative Analysis Studio',
      cardDesc: 'Run descriptive diagnostics, series transforms, bivariate & lag OLS, multiple regression with VIF, and cross-sectional Gini/HHI concentration across every hub dataset.',
      cardTags: ['OLS & VIF', 'Lag CCF', 'Gini & HHI', 'LaTeX / CSV'],
      cardCta: 'Open Quant Studio →',
      back: '← Back to Chooser',
      subtabs: {
        ts: 'Time-Series Diagnostics',
        biv: 'Bivariate & Lag OLS',
        ols: 'Multiple OLS (VIF)',
        cs: 'Cross-Section & Concentration'
      },
      axes: { YEAR: 'Annual', MONTH: 'Monthly', KNESSET: 'Knesset Terms', CITY: 'Major Cities' },
      transforms: {
        raw: 'Raw Values', diff: 'First Difference (Δ)', pct: 'Period % Change',
        yoy: 'YoY % Change', ma3: '3-Period Moving Avg', ma6: '6-Period Moving Avg',
        ma12: '12-Period Moving Avg', zscore: 'Z-Score (Std)', index100: 'Indexed (Base = 100)', log: 'Natural Log (ln)'
      },
      lbl: {
        axis: 'Axis', dataset: 'Dataset', series: 'Indicator', transform: 'Transform',
        xDs: 'X Dataset (Predictor)', xCol: 'X Indicator', yDs: 'Y Dataset (Outcome)', yCol: 'Y Indicator',
        depDs: 'Dependent Y Dataset', depCol: 'Dependent Y Indicator', addX: '+ Add Predictor X (max 5)…',
        predictors: 'Predictors (X):', view: 'Chart View', period: 'Period', filter: 'Category / Flow', metric: 'Metric'
      },
      views: {
        scatter: 'Scatter + 95% CI', lag: 'Lag Correlation (CCF)',
        fit: 'Actual vs. Fitted', coef: 'Std. Beta Plot', resid: 'Residuals vs. Fitted',
        lorenz: 'Lorenz Curve', hist: 'Frequency Histogram'
      },
      presetsLabel: 'Presets:',
      btn: { cite: 'Cite', link: 'Copy Link', copy: 'Copy', png: 'PNG', csv: 'Download CSV', md: 'Copy Markdown', tex: 'Copy LaTeX', copied: 'Copied!', close: 'Close', pngHint: 'Long-press or tap image to save on mobile', citeTitle: 'Cite This Analysis' },
      msg: {
        pick: 'Select a dataset and indicator above to run quantitative diagnostics.',
        pickPair: 'Select both X and Y indicators to compute OLS regression and lag correlation.',
        pickOls: 'Select Dependent Y and add at least 1 Predictor X (up to 5) on the same axis.',
        pickCs: 'Select any Explore dataset above to compute Gini, HHI, percentiles, and concentration.',
        noOverlap: 'Not enough overlapping observations (minimum n = 4 required).',
        collinear: 'Model matrix is singular (perfect collinearity among predictors). Remove a redundant X.',
        loading: 'Computing quantitative analysis…',
        catLoading: 'Loading catalogs…',
        mathMissing: 'Quantitative math engine (quant_math.js) has not finished loading yet.'
      }
    },
    he: {
      badge: 'אקונומטריקה וסטטיסטיקה',
      cardTitle: 'סטודיו לניתוח כמותי',
      cardDesc: 'הריצו סטטיסטיקה תיאורית, טרנספורמציות, רגרסיית OLS דו-משתנית ורב-משתנית עם VIF, מתאמי פיגור ומדדי ריכוזיות (ג׳יני ו-HHI) על כל מערכי הנתונים.',
      cardTags: ['OLS ו-VIF', 'מתאם פיגור', 'ג׳יני ו-HHI', 'LaTeX / CSV'],
      cardCta: '← כניסה למעבדה הכמותית',
      back: 'חזרה לבחירה →',
      subtabs: {
        ts: 'אבחון סדרות עתיות',
        biv: 'רגרסיה ומתאם פיגור',
        ols: 'רגרסיה מרובה (VIF)',
        cs: 'חתך רוחב וריכוזיות'
      },
      axes: { YEAR: 'שנתי', MONTH: 'חודשי', KNESSET: 'כנסות', CITY: 'ערים גדולות' },
      transforms: {
        raw: 'ערכים גולמיים', diff: 'הפרש ראשון (Δ)', pct: 'שינוי % תקופתי',
        yoy: 'שינוי % שנתי (YoY)', ma3: 'ממוצע נע 3', ma6: 'ממוצע נע 6',
        ma12: 'ממוצע נע 12', zscore: 'ציון תקן (Z)', index100: 'מדד (בסיס 100)', log: 'לוגריתם טבעי (ln)'
      },
      lbl: {
        axis: 'ציר', dataset: 'מערך נתונים', series: 'מדד', transform: 'טרנספורמציה',
        xDs: 'מערך X (מסביר)', xCol: 'מדד X', yDs: 'מערך Y (מוסבר)', yCol: 'מדד Y',
        depDs: 'מערך Y תלוי', depCol: 'מדד Y תלוי', addX: '+ הוסף משתנה מסביר X (עד 5)…',
        predictors: 'משתנים מסבירים (X):', view: 'תצוגת גרף', period: 'תקופה', filter: 'קטגוריה / זרם', metric: 'מדד'
      },
      views: {
        scatter: 'פיזור + רווח סמך 95%', lag: 'מתאם פיגור (CCF)',
        fit: 'בפועל מול חזוי', coef: 'מקדמי בטא מתוקננים', resid: 'שאריות מול חזוי',
        lorenz: 'עקומת לורנץ', hist: 'היסטוגרמת שכיחויות'
      },
      presetsLabel: 'דוגמאות מהירות:',
      btn: { cite: 'ציטוט', link: 'העתק קישור', copy: 'העתק', png: 'PNG', csv: 'הורדת CSV', md: 'העתק Markdown', tex: 'העתק LaTeX', copied: 'הועתק!', close: 'סגור', pngHint: 'לחיצה ארוכה על התמונה לשמירה בנייד', citeTitle: 'ציטוט הניתוח' },
      msg: {
        pick: 'בחרו מערך נתונים ומדד למעלה להצגת ניתוח כמותי.',
        pickPair: 'בחרו משתנה X ומשתנה Y לחישוב רגרסיית OLS ומתאם פיגור.',
        pickOls: 'בחרו משתנה תלוי Y והוסיפו לפחות משתנה מסביר X אחד (עד 5).',
        pickCs: 'בחרו מערך נתונים לחישוב מדד ג׳יני, HHI, אחוזונים וריכוזיות.',
        noOverlap: 'אין מספיק תצפיות חופפות (נדרש לפחות n = 4).',
        collinear: 'מולטיקולינאריות מושלמת בין המשתנים המסבירים. הסירו משתנה חופף.',
        loading: 'מחשב ניתוח כמותי…',
        catLoading: 'טוען קטלוגים…',
        mathMissing: 'מנוע החישוב (quant_math.js) עדיין נטען.'
      }
    }
  };

  function injectScopedStyles() {
    if (document.getElementById('idh-quant-v2-style')) return;
    const style = document.createElement('style');
    style.id = 'idh-quant-v2-style';
    style.textContent = `
      .idh-pane-quant .idh-q-subtabs { display: flex; flex-wrap: wrap; align-items: center; gap: 8px; margin-bottom: 10px; }
      .idh-pane-quant .idh-q-presets { display: flex; flex-wrap: wrap; align-items: center; gap: 6px; margin-bottom: 14px; }
      .idh-pane-quant .idh-q-preset-label { font-size: 11.5px; font-weight: 600; text-transform: uppercase; letter-spacing: 0.04em; opacity: 0.72; margin-inline-end: 4px; }
      .idh-pane-quant .idh-q-preset-btn { font-size: 12px; padding: 4px 10px; border-radius: 999px; }
      .idh-pane-quant .idh-q-back-pill { margin-inline-start: auto; white-space: nowrap; }
      .idh-pane-quant .idh-q-chart { width: 100%; height: 390px; display: none; }
      .idh-pane-quant .idh-q-chart.is-ready { display: block; }
      .idh-pane-quant .idh-lab-footer.is-empty { display: none; }
      .idh-q-cite-modal { position: fixed; inset: 0; z-index: 99999; background: rgba(15,23,32,0.55); display: flex; align-items: center; justify-content: center; padding: 16px; }
      .idh-q-cite-card { width: 100%; max-width: 640px; border-radius: 10px; padding: 18px 20px; box-shadow: 0 18px 48px rgba(0,0,0,0.28); border: 1px solid rgba(128,128,128,0.25); }
      .idh-q-cite-head { display: flex; align-items: center; justify-content: space-between; gap: 12px; margin-bottom: 14px; font-weight: 600; font-size: 15px; }
      .idh-q-cite-item { margin-bottom: 12px; }
      .idh-q-cite-item:last-child { margin-bottom: 0; }
      .idh-q-cite-bar { display: flex; align-items: center; justify-content: space-between; margin-bottom: 5px; font-size: 12px; font-weight: 600; opacity: 0.82; }
      .idh-q-cite-pre { margin: 0; padding: 10px 12px; border-radius: 6px; font-size: 12.5px; line-height: 1.48; white-space: pre-wrap; word-break: break-word; border: 1px solid rgba(128,128,128,0.22); font-family: ui-monospace, SFMono-Regular, Menlo, monospace; }
      @media (max-width: 680px) {
        .idh-pane-quant .idh-q-back-pill { margin-inline-start: 0; }
        .idh-pane-quant .idh-q-chart { height: 320px; }
      }
    `;
    document.head.appendChild(style);
  }

  function esc(s) {
    return String(s ?? '').replace(/[&<>"']/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));
  }
  function fmt(v, d = 2) {
    if (v === null || v === undefined || !Number.isFinite(v)) return '—';
    const abs = Math.abs(v);
    if (abs >= 10000) return Math.round(v).toLocaleString('en-US');
    return v.toLocaleString('en-US', { minimumFractionDigits: 0, maximumFractionDigits: d });
  }
  function fmtP(p) {
    if (p === null || !Number.isFinite(p)) return '—';
    return p < 0.001 ? '<0.001' : p.toFixed(3);
  }
  function isRtl(root) {
    return root.getAttribute('dir') === 'rtl' || document.documentElement.dir === 'rtl';
  }
  function parseCSV(text) {
    const clean = text.replace(/^\uFEFF/, '').trim();
    const rows = [];
    let row = [], cell = '', inQ = false;
    for (let i = 0; i < clean.length; i++) {
      const ch = clean[i], nx = clean[i + 1];
      if (inQ) {
        if (ch === '"' && nx === '"') { cell += '"'; i++; }
        else if (ch === '"') inQ = false;
        else cell += ch;
      } else {
        if (ch === '"') inQ = true;
        else if (ch === ',') { row.push(cell.trim()); cell = ''; }
        else if (ch === '\r' && nx === '\n') { row.push(cell.trim()); rows.push(row); row = []; cell = ''; i++; }
        else if (ch === '\n' || ch === '\r') { row.push(cell.trim()); rows.push(row); row = []; cell = ''; }
        else cell += ch;
      }
    }
    if (cell.length || row.length) { row.push(cell.trim()); rows.push(row); }
    const f = rows.filter(r => r.some(v => v !== ''));
    return { headers: f[0] || [], rows: f.slice(1) };
  }
  function toNum(v) {
    if (v === null || v === undefined) return null;
    const s = String(v).trim().replace(/,/g, '');
    if (!s || s === '..' || s === '-' || s.toLowerCase() === 'na' || s.toLowerCase() === 'null') return null;
    const n = Number(s);
    return Number.isFinite(n) ? n : null;
  }
  async function fetchCSV(url) {
    if (csvCache[url]) return csvCache[url];
    const r = await fetch(url);
    if (!r.ok) throw new Error('HTTP ' + r.status);
    const p = parseCSV(await r.text());
    csvCache[url] = p;
    return p;
  }
  function normKey(raw, axis) {
    const s = String(raw || '').trim();
    if (!s) return null;
    if (axis === 'YEAR') { const m = s.match(/(19|20)\d{2}/); return m ? m[0] : null; }
    if (axis === 'MONTH') { const m = s.match(/((?:19|20)\d{2})[-/M](\d{1,2})/); return m ? `${m[1]}-${String(m[2]).padStart(2, '0')}` : s; }
    if (axis === 'KNESSET') {
      const st = s.replace(/\b(?:19|20)\d{2}\b/g, '');
      const m = st.match(/(?:^|\D)(\d{1,2})(?!\d)/);
      return m ? `K${String(Number(m[1])).padStart(2, '0')}` : null;
    }
    if (axis === 'CITY') {
      const low = s.toLowerCase().replace(/['"״׳\-–—]/g, ' ').replace(/\s+/g, ' ').trim();
      if (low === 'national average' || low === 'ממוצע ארצי') return null;
      return ({ 'tel aviv': 'tel aviv yafo', 'kefar sava': 'kfar saba', 'תל אביב': 'תל אביב יפו', 'הרצלייה': 'הרצליה' })[low] || low;
    }
    return s;
  }
  function getTheme(el) {
    const cs = getComputedStyle(el);
    const bg = getComputedStyle(document.body).backgroundColor;
    const m = bg.match(/\d+/g);
    const isDark = !!(m && m.length >= 3 && (0.299 * +m[0] + 0.587 * +m[1] + 0.114 * +m[2]) < 128 && (m[3] === undefined || +m[3] > 0));
    return {
      isDark,
      text: cs.color || '#1e242b',
      muted: isDark ? '#b4bcc6' : '#5c6570',
      grid: isDark ? 'rgba(255,255,255,0.12)' : 'rgba(0,0,0,0.09)',
      tipBg: isDark ? '#1e242b' : '#ffffff',
      border: cs.borderColor || '#dcdcdc',
      exportBg: isDark ? '#14181d' : '#ffffff'
    };
  }
  function exportPngMobileSafe(chart, filename, root, lang) {
    if (!chart) return;
    const url = chart.getDataURL({ type: 'png', pixelRatio: 2, backgroundColor: getTheme(root).exportBg });
    const isTouchMobile = /iPhone|iPad|iPod|Android/i.test(navigator.userAgent) || (navigator.maxTouchPoints > 1 && window.innerWidth < 900);
    if (!isTouchMobile) {
      const a = document.createElement('a');
      a.href = url; a.download = filename; a.click();
      return;
    }
    const modal = document.createElement('div');
    modal.className = 'idh-png-modal';
    modal.innerHTML = `<div class="idh-png-modal-card"><div class="idh-png-modal-head"><span>${esc(T[lang].btn.pngHint)}</span><button type="button" class="idh-lab-btn idh-png-close">${esc(T[lang].btn.close)}</button></div><img src="${url}" alt="${esc(filename)}" /></div>`;
    modal.addEventListener('click', e => { if (e.target === modal || e.target.classList.contains('idh-png-close')) modal.remove(); });
    document.body.appendChild(modal);
  }
  function downloadCSV(headers, rows, filename) {
    const q = v => `"${String(v ?? '').replace(/"/g, '""')}"`;
    const lines = [headers.map(q).join(','), ...rows.map(r => r.map(q).join(','))];
    const blob = new Blob(['\uFEFF' + lines.join('\n')], { type: 'text/csv;charset=utf-8;' });
    const url = URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = url; a.download = filename; a.click();
    setTimeout(() => URL.revokeObjectURL(url), 1000);
  }
  function toMarkdownTable(headers, rows) {
    const line = r => '| ' + r.map(c => String(c ?? '').replace(/\|/g, '\\|')).join(' | ') + ' |';
    return [line(headers), '| ' + headers.map(() => '---').join(' | ') + ' |', ...rows.map(line)].join('\n');
  }
  function toLatexTable(headers, rows, caption) {
    const escTex = s => String(s ?? '').replace(/([%&#_$])/g, '\\$1');
    const cols = 'l' + 'r'.repeat(Math.max(0, headers.length - 1));
    return ['\\begin{table}[htbp]', '\\centering', `\\caption{${escTex(caption || 'Quantitative Summary')}}`, `\\begin{tabular}{${cols}}`, '\\hline', headers.map(escTex).join(' & ') + ' \\\\', '\\hline', ...rows.map(r => r.map(escTex).join(' & ') + ' \\\\'), '\\hline', '\\end{tabular}', '\\end{table}'].join('\n');
  }
  function copyText(text, btn, lang, key) {
    const done = () => {
      btn.textContent = T[lang].btn.copied;
      setTimeout(() => { btn.textContent = T[lang].btn[key]; }, 1500);
    };
    if (navigator.clipboard && navigator.clipboard.writeText) {
      navigator.clipboard.writeText(text).then(done).catch(() => {});
    } else {
      const ta = document.createElement('textarea');
      ta.value = text;
      ta.style.position = 'fixed';
      ta.style.opacity = '0';
      document.body.appendChild(ta);
      ta.select();
      try { document.execCommand('copy'); done(); } catch (e) {}
      ta.remove();
    }
  }

  function buildCitations(root, st) {
    const title = (st.lastTable && st.lastTable.title) ? st.lastTable.title : 'Quantitative Analysis Studio';
    const rawSrc = (root.querySelector('.idh-pane-quant .idh-q-sources')?.textContent || '').replace(/^(Sources?|מקור):\s*/i, '').trim();
    const now = new Date();
    const year = now.getFullYear();
    const accessDate = now.toLocaleDateString('en-US', { month: 'long', day: 'numeric', year: 'numeric' });
    const pageUrl = window.location.origin + window.location.pathname + window.location.search;
    const srcClause = rawSrc ? ` (compiled from ${rawSrc})` : '';
    const slug = (st.sub + '_' + title).toLowerCase().replace(/[^a-z0-9]+/g, '_').replace(/^_|_$/g, '').slice(0, 28) || 'analysis';

    const notesBib = `Nirmalshankar M. "${title}." Israel Data Hub: Quantitative Analysis Studio${srcClause}. Accessed ${accessDate}. ${pageUrl}.`;
    const authorDate = `Nirmalshankar M. ${year}. "${title}." Israel Data Hub: Quantitative Analysis Studio${srcClause}. Accessed ${accessDate}. ${pageUrl}.`;
    const bibtex = [
      `@misc{nirmalshankar${year}_${slug},`,
      `  author       = {Nirmalshankar M},`,
      `  title        = {{${title.replace(/[{}]/g, '')}}},`,
      `  howpublished = {Israel Data Hub: Quantitative Analysis Studio},`,
      `  year         = {${year}},`,
      `  note         = {${rawSrc ? 'Compiled from ' + rawSrc + '. ' : ''}Accessed ${accessDate}},`,
      `  url          = {${pageUrl}}`,
      `}`
    ].join('\n');

    return [
      { label: 'Chicago (Notes & Bibliography)', text: notesBib },
      { label: 'Chicago (Author-Date)', text: authorDate },
      { label: 'BibTeX', text: bibtex }
    ];
  }

  function openCiteModal(root, st) {
    document.querySelectorAll('.idh-q-cite-modal').forEach(m => m.remove());
    const th = getTheme(root);
    const b = T[st.lang].btn;
    const items = buildCitations(root, st);
    const cardBg = th.isDark ? '#1a2027' : '#ffffff';
    const preBg = th.isDark ? '#11161c' : '#f7f8fa';

    const modal = document.createElement('div');
    modal.className = 'idh-q-cite-modal';
    modal.innerHTML = `
      <div class="idh-q-cite-card" dir="${isRtl(root) ? 'rtl' : 'ltr'}" style="background:${cardBg};color:${th.text}">
        <div class="idh-q-cite-head">
          <span>${esc(b.citeTitle)}</span>
          <button type="button" class="idh-lab-btn idh-q-cite-close">${esc(b.close)}</button>
        </div>
        ${items.map((it, i) => `
          <div class="idh-q-cite-item">
            <div class="idh-q-cite-bar">
              <span>${esc(it.label)}</span>
              <button type="button" class="idh-lab-btn idh-q-cite-copy" data-idx="${i}">${esc(b.copy)}</button>
            </div>
            <pre class="idh-q-cite-pre" dir="ltr" style="background:${preBg};color:${th.text}">${esc(it.text)}</pre>
          </div>
        `).join('')}
      </div>
    `;
    modal.addEventListener('click', e => {
      if (e.target === modal || e.target.closest('.idh-q-cite-close')) { modal.remove(); return; }
      const cbtn = e.target.closest('.idh-q-cite-copy');
      if (cbtn) {
        const text = items[Number(cbtn.dataset.idx)]?.text || '';
        const done = () => { cbtn.textContent = b.copied; setTimeout(() => { cbtn.textContent = b.copy; }, 1400); };
        if (navigator.clipboard?.writeText) navigator.clipboard.writeText(text).then(done).catch(() => {});
        else {
          const ta = document.createElement('textarea');
          ta.value = text; ta.style.position = 'fixed'; ta.style.opacity = '0';
          document.body.appendChild(ta); ta.select();
          try { document.execCommand('copy'); done(); } catch (err) {}
          ta.remove();
        }
      }
    });
    document.body.appendChild(modal);
  }

  function syncUrl(st) {
    try {
      const url = new URL(window.location.href);
      ['quant', 'axis', 'ds', 'col', 'tr', 'dsX', 'colX', 'dsY', 'colY', 'xs', 'view', 'p', 'f', 'm'].forEach(k => url.searchParams.delete(k));
      if (st.active) {
        url.searchParams.set('quant', st.sub);
        if (st.sub === 'ts') {
          url.searchParams.set('axis', st.axis);
          if (st.ts.ds) {
            url.searchParams.set('ds', st.ts.ds);
            url.searchParams.set('col', String(st.ts.col));
            if (st.ts.tr && st.ts.tr !== 'raw') url.searchParams.set('tr', st.ts.tr);
          }
        } else if (st.sub === 'biv') {
          url.searchParams.set('axis', st.axis);
          if (st.biv.dsX) { url.searchParams.set('dsX', st.biv.dsX); url.searchParams.set('colX', String(st.biv.colX)); }
          if (st.biv.dsY) { url.searchParams.set('dsY', st.biv.dsY); url.searchParams.set('colY', String(st.biv.colY)); }
          if (st.biv.view && st.biv.view !== 'scatter') url.searchParams.set('view', st.biv.view);
        } else if (st.sub === 'ols') {
          url.searchParams.set('axis', st.axis);
          if (st.ols.dsY) { url.searchParams.set('dsY', st.ols.dsY); url.searchParams.set('colY', String(st.ols.colY)); }
          if (st.ols.xs.length) url.searchParams.set('xs', st.ols.xs.map(x => `${x.ds}:${x.col}`).join(','));
          if (st.ols.view && st.ols.view !== 'fit') url.searchParams.set('view', st.ols.view);
        } else if (st.sub === 'cs') {
          if (st.cs.dsId) {
            url.searchParams.set('ds', st.cs.dsId);
            if (st.cs.timeIdx) url.searchParams.set('p', String(st.cs.timeIdx));
            if (st.cs.filterIdx) url.searchParams.set('f', String(st.cs.filterIdx));
            if (st.cs.valIdx) url.searchParams.set('m', String(st.cs.valIdx));
          }
          if (st.cs.view && st.cs.view !== 'lorenz') url.searchParams.set('view', st.cs.view);
        }
      }
      window.history.replaceState(null, '', url.pathname + url.search + url.hash);
    } catch (e) {}
  }

  function applyUrlParams(st) {
    const sp = new URLSearchParams(window.location.search);
    const q = sp.get('quant');
    if (!q || !['ts', 'biv', 'ols', 'cs'].includes(q)) return false;
    st.sub = q;
    const ax = sp.get('axis');
    if (ax && ['YEAR', 'MONTH', 'KNESSET', 'CITY'].includes(ax)) st.axis = ax;
    const num = (k, def) => { const v = sp.get(k); if (v === null || v === '') return def; const n = Number(v); return Number.isFinite(n) ? n : def; };

    if (q === 'ts') {
      const ds = sp.get('ds');
      if (ds && getDs(st, ds)) {
        st.ts.ds = ds;
        const d = getDs(st, ds);
        st.ts.col = num('col', d?.series?.[0]?.col ?? 1);
      }
      const tr = sp.get('tr');
      if (tr && T.en.transforms[tr]) st.ts.tr = tr;
    } else if (q === 'biv') {
      const dx = sp.get('dsX'), dy = sp.get('dsY');
      if (dx && getDs(st, dx)) { st.biv.dsX = dx; st.biv.colX = num('colX', getDs(st, dx)?.series?.[0]?.col ?? 1); }
      if (dy && getDs(st, dy)) { st.biv.dsY = dy; st.biv.colY = num('colY', getDs(st, dy)?.series?.[0]?.col ?? 1); }
      const v = sp.get('view');
      if (v && ['scatter', 'lag'].includes(v)) st.biv.view = v;
    } else if (q === 'ols') {
      const dy = sp.get('dsY');
      if (dy && getDs(st, dy)) { st.ols.dsY = dy; st.ols.colY = num('colY', getDs(st, dy)?.series?.[0]?.col ?? 1); }
      const xsRaw = sp.get('xs');
      if (xsRaw) {
        st.ols.xs = xsRaw.split(',').slice(0, 5).map(tok => {
          const [id, c] = tok.split(':');
          const d = getDs(st, id);
          return d ? { ds: id, col: Number.isFinite(Number(c)) ? Number(c) : (d.series?.[0]?.col ?? 1) } : null;
        }).filter(Boolean);
      }
      const v = sp.get('view');
      if (v && ['fit', 'coef', 'resid'].includes(v)) st.ols.view = v;
    } else if (q === 'cs') {
      const ds = sp.get('ds');
      if (ds && (st.expCat?.datasets || []).some(d => d.id === ds)) {
        st.cs.dsId = ds;
        st.cs.timeIdx = Math.max(0, num('p', 0));
        st.cs.filterIdx = Math.max(0, num('f', 0));
        st.cs.valIdx = Math.max(0, num('m', 0));
        st.cs.csv = null;
      }
      const v = sp.get('view');
      if (v && ['lorenz', 'hist'].includes(v)) st.cs.view = v;
    }
    return true;
  }

  function resolvePresets(st) {
    const out = [];
    const yr = (st.cmpCat?.datasets || []).filter(d => d.axis === 'YEAR' && d.series && d.series.length);
    const findYr = (re, excludeIds = []) => yr.find(d => !excludeIds.includes(d.id) && re.test(`${d.id} ${d.title_en || ''}`));
    const firstCol = d => d?.series?.[0]?.col ?? 1;

    const aliyah = findYr(/aliyah|immigra/i);
    const fiscal = findYr(/fiscal|deficit|budget|debt/i, aliyah ? [aliyah.id] : []);
    const inflation = findYr(/inflation|cpi|consumer price/i, [aliyah?.id, fiscal?.id].filter(Boolean));
    const gdp = findYr(/gdp|growth|product/i, [aliyah?.id, fiscal?.id, inflation?.id].filter(Boolean));
    const labor = findYr(/unemploy|labor|labour|wage|housing/i, [aliyah?.id, fiscal?.id, inflation?.id, gdp?.id].filter(Boolean));

    if (aliyah) {
      out.push({
        en: 'Aliyah Trend (TS)', he: 'מגמת עלייה (סדרה עתית)',
        apply: () => { st.sub = 'ts'; st.axis = 'YEAR'; st.ts = { ds: aliyah.id, col: firstCol(aliyah), tr: 'raw' }; }
      });
    }
    if (fiscal && (inflation || gdp)) {
      const yDs = inflation || gdp;
      out.push({
        en: inflation ? 'Fiscal Balance vs. Inflation' : 'Fiscal Balance vs. GDP',
        he: inflation ? 'מאזן פיסקלי מול אינפלציה' : 'מאזן פיסקלי מול תמ״ג',
        apply: () => { st.sub = 'biv'; st.axis = 'YEAR'; st.biv = { dsX: fiscal.id, colX: firstCol(fiscal), dsY: yDs.id, colY: firstCol(yDs), view: 'scatter' }; }
      });
    }
    if (aliyah && (labor || gdp || inflation)) {
      const yDs = labor || gdp || inflation;
      out.push({
        en: 'Aliyah Lag Effect (CCF)', he: 'מתאם פיגור לעלייה (CCF)',
        apply: () => { st.sub = 'biv'; st.axis = 'YEAR'; st.biv = { dsX: aliyah.id, colX: firstCol(aliyah), dsY: yDs.id, colY: firstCol(yDs), view: 'lag' }; }
      });
    }
    const olsPool = [gdp, fiscal, inflation, labor, aliyah].filter(Boolean);
    if (olsPool.length >= 3) {
      const dep = olsPool[0], preds = olsPool.slice(1, 4);
      out.push({
        en: 'Macro Multiple OLS (VIF)', he: 'רגרסיית מאקרו מרובה (VIF)',
        apply: () => { st.sub = 'ols'; st.axis = 'YEAR'; st.ols = { dsY: dep.id, colY: firstCol(dep), xs: preds.map(d => ({ ds: d.id, col: firstCol(d) })), view: 'fit' }; }
      });
    }
    const expList = st.expCat?.datasets || [];
    const csDs = expList.find(d => /localit|municipal|cit|trade|knesset|election|sector/i.test(`${d.id} ${d.title_en || ''}`)) || expList[0];
    if (csDs) {
      out.push({
        en: 'Concentration (Gini & HHI)', he: 'מדדי ריכוזיות (ג׳יני ו-HHI)',
        apply: () => { st.sub = 'cs'; st.cs = { dsId: csDs.id, timeIdx: 0, filterIdx: 0, valIdx: 0, view: 'lorenz', csv: null, csvLang: null, periods: [], filters: [] }; }
      });
    }
    return out;
  }

  function renderPresets(root) {
    const st = getState(root);
    const u = uiParts(ensurePane(root));
    const presets = resolvePresets(st);
    st.presets = presets;
    if (!presets.length) {
      u.presetsEl.style.display = 'none';
      return;
    }
    u.presetsEl.style.display = 'flex';
    u.presetsEl.innerHTML =
      `<span class="idh-q-preset-label">${esc(T[st.lang].presetsLabel)}</span>` +
      presets.map((pr, i) => `<button type="button" class="idh-lab-btn idh-q-preset-btn" data-qpreset="${i}">${esc(st.lang === 'he' ? pr.he : pr.en)}</button>`).join('');
  }

  function getState(root) {
    let st = stateByRoot.get(root);
    if (!st) {
      st = {
        active: false,
        lang: isRtl(root) ? 'he' : 'en',
        sub: 'ts',
        axis: 'YEAR',
        cmpCat: null,
        expCat: null,
        catPromise: null,
        chart: null,
        ts: { ds: '', col: 1, tr: 'raw' },
        biv: { dsX: '', colX: 1, dsY: '', colY: 1, view: 'scatter' },
        ols: { dsY: '', colY: 1, xs: [], view: 'fit' },
        cs: { dsId: '', timeIdx: 0, filterIdx: 0, valIdx: 0, view: 'lorenz', csv: null, csvLang: null, periods: [], filters: [] },
        lastTable: { headers: [], rows: [], title: 'quant-export' }
      };
      stateByRoot.set(root, st);
    }
    return st;
  }

  function ensureCard(root) {
    const grid = root.querySelector('.idh-chooser-grid');
    if (!grid || grid.querySelector('.is-quant')) return;
    const lang = isRtl(root) ? 'he' : 'en';
    const t = T[lang];
    grid.classList.add('idh-has-quant');
    const card = document.createElement('button');
    card.type = 'button';
    card.className = 'idh-choice-card is-quant';
    card.innerHTML = `
      <div>
        <span class="idh-choice-badge">${esc(t.badge)}</span>
        <h3 class="idh-choice-title">${esc(t.cardTitle)}</h3>
        <p class="idh-choice-desc">${esc(t.cardDesc)}</p>
        <div class="idh-choice-tags">${t.cardTags.map(tag => `<span class="idh-choice-tag">${esc(tag)}</span>`).join('')}</div>
      </div>
      <span class="idh-choice-cta">${esc(t.cardCta)}</span>
    `;
    grid.appendChild(card);
  }

  function ensurePane(root) {
    let pane = root.querySelector('.idh-pane-quant');
    if (!pane) {
      pane = document.createElement('div');
      pane.className = 'idh-pane-quant idh-pane-hidden';
      pane.innerHTML = `
        <div class="idh-q-subtabs"></div>
        <div class="idh-q-presets" style="display:none"></div>
        <div class="idh-q-controls"></div>
        <div class="idh-q-inline-bar" style="display:none"></div>
        <div class="idh-q-kpi-grid"></div>
        <div class="idh-q-equation" style="display:none"></div>
        <div class="idh-lab-status idh-q-status"></div>
        <div class="idh-q-chart"></div>
        <div class="idh-q-table-block" style="display:none">
          <div class="idh-q-table-title"></div>
          <div class="idh-lab-table-scroll">
            <table class="idh-lab-table idh-q-table"><thead></thead><tbody></tbody></table>
          </div>
        </div>
        <div class="idh-lab-footer is-empty">
          <span class="idh-q-sources"></span>
          <div class="idh-lab-group">
            <button type="button" class="idh-lab-btn idh-q-cite"></button>
            <button type="button" class="idh-lab-btn idh-q-link"></button>
            <button type="button" class="idh-lab-btn idh-q-md"></button>
            <button type="button" class="idh-lab-btn idh-q-tex"></button>
            <button type="button" class="idh-lab-btn idh-q-png"></button>
            <button type="button" class="idh-lab-btn idh-q-csv"></button>
          </div>
        </div>
      `;
      root.appendChild(pane);
    }
    return pane;
  }

  function loadCatalogs(root) {
    const st = getState(root);
    if (st.cmpCat) return Promise.resolve(st);
    if (st.catPromise) return st.catPromise;
    const catalogUrl = root.dataset.catalog;
    if (!catalogUrl) return Promise.resolve(st);
    const exploreUrl = root.dataset.explore || catalogUrl.replace(/catalog\.json(\?.*)?$/, 'explore_catalog.json$1');
    st.catPromise = Promise.all([
      fetch(catalogUrl).then(r => r.ok ? r.json() : null).catch(() => null),
      fetch(exploreUrl).then(r => r.ok ? r.json() : null).catch(() => null)
    ]).then(([cmp, exp]) => {
      st.cmpCat = cmp;
      st.expCat = exp;
      st.catPromise = null;
      return st;
    });
    return st.catPromise;
  }

  function ensureChart(root, chartEl) {
    const st = getState(root);
    if (!window.echarts) return null;
    chartEl.classList.add('is-ready');
    const w = chartEl.clientWidth;
    if (w < 40) return null;
    if (st.chart && (st.chart.isDisposed() || st.chart.getDom() !== chartEl)) {
      try { st.chart.dispose(); } catch (e) {}
      st.chart = null;
    }
    if (!st.chart) {
      st.chart = window.echarts.init(chartEl, null, { width: w, height: chartEl.clientHeight || 390 });
    }
    return st.chart;
  }

  function resizeChart(root) {
    const st = getState(root);
    const chartEl = root.querySelector('.idh-pane-quant .idh-q-chart');
    if (st.chart && !st.chart.isDisposed() && chartEl && chartEl.classList.contains('is-ready') && chartEl.clientWidth > 40) {
      try { st.chart.resize({ width: chartEl.clientWidth, height: chartEl.clientHeight }); } catch (e) {}
    }
  }

  function getAxisDs(st, axis) { return (st.cmpCat?.datasets || []).filter(d => d.axis === axis); }
  function getDs(st, id) { return (st.cmpCat?.datasets || []).find(d => d.id === id) || null; }

  function dsOptionsHTML(st, axis, selId) {
    const isHe = st.lang === 'he', list = getAxisDs(st, axis);
    const grouped = {};
    list.forEach(d => { (grouped[d.domain] = grouped[d.domain] || []).push(d); });
    let html = `<option value="">— ${esc(T[st.lang].lbl.dataset)} —</option>`;
    Object.keys(st.cmpCat?.domains || {}).forEach(dk => {
      if (!grouped[dk]) return;
      html += `<optgroup label="${esc(isHe ? st.cmpCat.domains[dk].he : st.cmpCat.domains[dk].en)}">`;
      grouped[dk].forEach(d => {
        html += `<option value="${esc(d.id)}"${d.id === selId ? ' selected' : ''}>${esc(isHe ? d.title_he : d.title_en)} (${esc(d.span)})</option>`;
      });
      html += '</optgroup>';
    });
    return html;
  }

  function colOptionsHTML(st, dsId, selCol) {
    const ds = getDs(st, dsId), isHe = st.lang === 'he';
    if (!ds || !Array.isArray(ds.series)) return `<option value="">—</option>`;
    return ds.series.map(s => `<option value="${s.col}"${s.col === selCol ? ' selected' : ''}>${esc(isHe ? s.he : s.en)}</option>`).join('');
  }

  function seriesLabel(st, dsId, col) {
    const ds = getDs(st, dsId), isHe = st.lang === 'he';
    if (!ds) return '';
    const s = (ds.series || []).find(x => x.col === col);
    return `${isHe ? ds.title_he : ds.title_en}${s ? ' — ' + (isHe ? s.he : s.en) : ''}`;
  }

  async function loadSeriesRows(st, dsId, col) {
    const ds = getDs(st, dsId);
    if (!ds) return [];
    const csv = await fetchCSV(st.lang === 'he' ? ds.he_url : ds.en_url);
    const out = [], seen = new Set();
    for (const r of csv.rows) {
      const k = normKey(r[0], st.axis), v = toNum(r[col]);
      if (!k || v === null || seen.has(k)) continue;
      seen.add(k);
      out.push({ key: k, label: r[0].trim(), val: v });
    }
    if (st.axis !== 'CITY') out.sort((a, b) => a.key.localeCompare(b.key));
    return out;
  }

  function uiParts(pane) {
    return {
      subtabsEl: pane.querySelector('.idh-q-subtabs'),
      presetsEl: pane.querySelector('.idh-q-presets'),
      controlsEl: pane.querySelector('.idh-q-controls'),
      inlineBar: pane.querySelector('.idh-q-inline-bar'),
      kpiEl: pane.querySelector('.idh-q-kpi-grid'),
      eqEl: pane.querySelector('.idh-q-equation'),
      statusEl: pane.querySelector('.idh-q-status'),
      chartEl: pane.querySelector('.idh-q-chart'),
      tblBlock: pane.querySelector('.idh-q-table-block'),
      tblTitle: pane.querySelector('.idh-q-table-title'),
      tblHead: pane.querySelector('.idh-q-table thead'),
      tblBody: pane.querySelector('.idh-q-table tbody'),
      footerEl: pane.querySelector('.idh-lab-footer'),
      srcEl: pane.querySelector('.idh-q-sources'),
      citeBtn: pane.querySelector('.idh-q-cite'),
      linkBtn: pane.querySelector('.idh-q-link'),
      mdBtn: pane.querySelector('.idh-q-md'),
      texBtn: pane.querySelector('.idh-q-tex'),
      pngBtn: pane.querySelector('.idh-q-png'),
      csvBtn: pane.querySelector('.idh-q-csv')
    };
  }

  function clearStage(root, msg) {
    const pane = ensurePane(root);
    const u = uiParts(pane);
    u.kpiEl.innerHTML = '';
    u.eqEl.style.display = 'none';
    u.chartEl.classList.remove('is-ready');
    u.tblBlock.style.display = 'none';
    u.footerEl.classList.add('is-empty');
    u.srcEl.textContent = '';
    u.statusEl.textContent = msg;
    u.statusEl.style.display = 'block';
  }

  function setKPIs(u, items) {
    u.kpiEl.innerHTML = items.map(it => `<div class="idh-q-kpi"><div class="idh-q-kpi-label">${esc(it.label)}</div><div class="idh-q-kpi-val">${esc(it.val)}</div>${it.sub ? `<div class="idh-q-kpi-sub">${esc(it.sub)}</div>` : ''}</div>`).join('');
  }

  function setTable(st, u, title, headers, rows) {
    st.lastTable = { title, headers, rows };
    if (!rows.length) {
      u.tblBlock.style.display = 'none';
      return;
    }
    u.tblBlock.style.display = 'block';
    u.footerEl.classList.remove('is-empty');
    u.tblTitle.textContent = title;
    u.tblHead.innerHTML = `<tr>${headers.map(h => `<th>${esc(h)}</th>`).join('')}</tr>`;
    u.tblBody.innerHTML = rows.map(r => `<tr>${r.map(c => `<td>${c}</td>`).join('')}</tr>`).join('');
  }

  function renderSubtabs(root) {
    const st = getState(root);
    const t = T[st.lang];
    const u = uiParts(ensurePane(root));
    u.subtabsEl.innerHTML =
      ['ts', 'biv', 'ols', 'cs'].map(k => `<button type="button" class="idh-lab-btn${st.sub === k ? ' is-active' : ''}" data-qsub="${k}">${esc(t.subtabs[k])}</button>`).join('') +
      `<button type="button" class="idh-lab-btn idh-q-back-pill">${esc(t.back)}</button>`;
    const b = t.btn;
    u.citeBtn.textContent = b.cite;
    u.linkBtn.textContent = b.link;
    u.mdBtn.textContent = b.md;
    u.texBtn.textContent = b.tex;
    u.pngBtn.textContent = b.png;
    u.csvBtn.textContent = b.csv;
    renderPresets(root);
  }

  function renderControls(root) {
    const st = getState(root);
    const t = T[st.lang], L = t.lbl;
    const u = uiParts(ensurePane(root));
    u.inlineBar.style.display = 'none';
    u.inlineBar.innerHTML = '';

    if (!st.cmpCat && st.sub !== 'cs') {
      u.controlsEl.innerHTML = '';
      return;
    }

    const axisField = `<div class="idh-q-field"><label class="idh-q-label">${esc(L.axis)}</label><select class="idh-lab-select idh-q-axis">${['YEAR', 'MONTH', 'KNESSET', 'CITY'].map(ax => `<option value="${ax}"${st.axis === ax ? ' selected' : ''}>${esc(t.axes[ax])}</option>`).join('')}</select></div>`;

    if (st.sub === 'ts') {
      u.controlsEl.innerHTML = `${axisField}<div class="idh-q-field"><label class="idh-q-label">${esc(L.dataset)}</label><select class="idh-lab-select idh-q-ts-ds">${dsOptionsHTML(st, st.axis, st.ts.ds)}</select></div><div class="idh-q-field"><label class="idh-q-label">${esc(L.series)}</label><select class="idh-lab-select idh-q-ts-col">${colOptionsHTML(st, st.ts.ds, st.ts.col)}</select></div><div class="idh-q-field"><label class="idh-q-label">${esc(L.transform)}</label><select class="idh-lab-select idh-q-ts-tr">${Object.entries(t.transforms).map(([k, v]) => `<option value="${k}"${st.ts.tr === k ? ' selected' : ''}>${esc(v)}</option>`).join('')}</select></div>`;
      u.controlsEl.querySelector('.idh-q-axis').onchange = e => { st.axis = e.target.value; st.ts.ds = ''; renderAll(root); };
      u.controlsEl.querySelector('.idh-q-ts-ds').onchange = e => { st.ts.ds = e.target.value; const d = getDs(st, st.ts.ds); st.ts.col = d?.series?.[0]?.col ?? 1; renderAll(root); };
      u.controlsEl.querySelector('.idh-q-ts-col').onchange = e => { st.ts.col = Number(e.target.value); runCurrent(root); };
      u.controlsEl.querySelector('.idh-q-ts-tr').onchange = e => { st.ts.tr = e.target.value; runCurrent(root); };
      return;
    }

    if (st.sub === 'biv') {
      u.controlsEl.innerHTML = `${axisField}<div class="idh-q-field"><label class="idh-q-label">${esc(L.xDs)}</label><select class="idh-lab-select idh-q-bx-ds">${dsOptionsHTML(st, st.axis, st.biv.dsX)}</select></div><div class="idh-q-field"><label class="idh-q-label">${esc(L.xCol)}</label><select class="idh-lab-select idh-q-bx-col">${colOptionsHTML(st, st.biv.dsX, st.biv.colX)}</select></div><div class="idh-q-field"><label class="idh-q-label">${esc(L.yDs)}</label><select class="idh-lab-select idh-q-by-ds">${dsOptionsHTML(st, st.axis, st.biv.dsY)}</select></div><div class="idh-q-field"><label class="idh-q-label">${esc(L.yCol)}</label><select class="idh-lab-select idh-q-by-col">${colOptionsHTML(st, st.biv.dsY, st.biv.colY)}</select></div><div class="idh-q-field"><label class="idh-q-label">${esc(L.view)}</label><select class="idh-lab-select idh-q-b-view"><option value="scatter"${st.biv.view === 'scatter' ? ' selected' : ''}>${esc(t.views.scatter)}</option><option value="lag"${st.biv.view === 'lag' ? ' selected' : ''}>${esc(t.views.lag)}</option></select></div>`;
      u.controlsEl.querySelector('.idh-q-axis').onchange = e => { st.axis = e.target.value; st.biv.dsX = ''; st.biv.dsY = ''; renderAll(root); };
      u.controlsEl.querySelector('.idh-q-bx-ds').onchange = e => { st.biv.dsX = e.target.value; const d = getDs(st, st.biv.dsX); st.biv.colX = d?.series?.[0]?.col ?? 1; renderAll(root); };
      u.controlsEl.querySelector('.idh-q-bx-col').onchange = e => { st.biv.colX = Number(e.target.value); runCurrent(root); };
      u.controlsEl.querySelector('.idh-q-by-ds').onchange = e => { st.biv.dsY = e.target.value; const d = getDs(st, st.biv.dsY); st.biv.colY = d?.series?.[0]?.col ?? 1; renderAll(root); };
      u.controlsEl.querySelector('.idh-q-by-col').onchange = e => { st.biv.colY = Number(e.target.value); runCurrent(root); };
      u.controlsEl.querySelector('.idh-q-b-view').onchange = e => { st.biv.view = e.target.value; runCurrent(root); };
      return;
    }

    if (st.sub === 'ols') {
      u.controlsEl.innerHTML = `${axisField}<div class="idh-q-field"><label class="idh-q-label">${esc(L.depDs)}</label><select class="idh-lab-select idh-q-oy-ds">${dsOptionsHTML(st, st.axis, st.ols.dsY)}</select></div><div class="idh-q-field"><label class="idh-q-label">${esc(L.depCol)}</label><select class="idh-lab-select idh-q-oy-col">${colOptionsHTML(st, st.ols.dsY, st.ols.colY)}</select></div><div class="idh-q-field"><label class="idh-q-label">${esc(L.view)}</label><select class="idh-lab-select idh-q-o-view"><option value="fit"${st.ols.view === 'fit' ? ' selected' : ''}>${esc(t.views.fit)}</option><option value="coef"${st.ols.view === 'coef' ? ' selected' : ''}>${esc(t.views.coef)}</option><option value="resid"${st.ols.view === 'resid' ? ' selected' : ''}>${esc(t.views.resid)}</option></select></div>`;
      u.controlsEl.querySelector('.idh-q-axis').onchange = e => { st.axis = e.target.value; st.ols.dsY = ''; st.ols.xs = []; renderAll(root); };
      u.controlsEl.querySelector('.idh-q-oy-ds').onchange = e => { st.ols.dsY = e.target.value; const d = getDs(st, st.ols.dsY); st.ols.colY = d?.series?.[0]?.col ?? 1; renderAll(root); };
      u.controlsEl.querySelector('.idh-q-oy-col').onchange = e => { st.ols.colY = Number(e.target.value); runCurrent(root); };
      u.controlsEl.querySelector('.idh-q-o-view').onchange = e => { st.ols.view = e.target.value; runCurrent(root); };

      u.inlineBar.style.display = 'flex';
      u.inlineBar.innerHTML = `<span class="idh-lab-presets-label">${esc(L.predictors)}</span>`;
      st.ols.xs.forEach((x, idx) => {
        const chip = document.createElement('button');
        chip.type = 'button';
        chip.className = 'idh-q-chip';
        chip.innerHTML = `<span class="idh-lab-dot" style="background:${PALETTE[idx % PALETTE.length]}"></span><span>${esc(seriesLabel(st, x.ds, x.col))}</span><span>×</span>`;
        chip.onclick = () => { st.ols.xs.splice(idx, 1); renderAll(root); };
        u.inlineBar.appendChild(chip);
      });
      if (st.ols.xs.length < 5) {
        const addSel = document.createElement('select');
        addSel.className = 'idh-lab-select idh-exp-add-select';
        const isHe = st.lang === 'he';
        let opts = `<option value="">${esc(L.addX)}</option>`;
        getAxisDs(st, st.axis).forEach(d => {
          (d.series || []).forEach(s => {
            if (!st.ols.xs.some(x => x.ds === d.id && x.col === s.col)) {
              opts += `<option value="${esc(d.id)}:::${s.col}">${esc(isHe ? d.title_he : d.title_en)} — ${esc(isHe ? s.he : s.en)}</option>`;
            }
          });
        });
        addSel.innerHTML = opts;
        addSel.onchange = () => {
          if (!addSel.value) return;
          const [ds, col] = addSel.value.split(':::');
          st.ols.xs.push({ ds, col: Number(col) });
          renderAll(root);
        };
        u.inlineBar.appendChild(addSel);
      }
      return;
    }

    const isHe = st.lang === 'he';
    const expList = st.expCat?.datasets || [];
    const curDs = expList.find(d => d.id === st.cs.dsId) || null;
    const hasMetrics = curDs && Array.isArray(curDs.value_cols) && curDs.value_cols.length > 1 && st.cs.csv;
    u.controlsEl.innerHTML = `
      <div class="idh-q-field"><label class="idh-q-label">${esc(L.dataset)}</label><select class="idh-lab-select idh-q-cs-ds"><option value="">— ${esc(L.dataset)} —</option>${expList.map(d => `<option value="${esc(d.id)}"${d.id === st.cs.dsId ? ' selected' : ''}>${esc(isHe ? d.title_he : d.title_en)} (${esc(d.span)})</option>`).join('')}</select></div>
      <div class="idh-q-field" style="${st.cs.periods.length > 1 ? '' : 'display:none'}"><label class="idh-q-label">${esc(L.period)}</label><select class="idh-lab-select idh-q-cs-per">${st.cs.periods.map((p, i) => `<option value="${i}"${i === st.cs.timeIdx ? ' selected' : ''}>${esc(p)}</option>`).join('')}</select></div>
      <div class="idh-q-field" style="${st.cs.filters.length > 1 ? '' : 'display:none'}"><label class="idh-q-label">${esc(L.filter)}</label><select class="idh-lab-select idh-q-cs-flt">${st.cs.filters.map((f, i) => `<option value="${i}"${i === st.cs.filterIdx ? ' selected' : ''}>${esc(f)}</option>`).join('')}</select></div>
      <div class="idh-q-field" style="${hasMetrics ? '' : 'display:none'}"><label class="idh-q-label">${esc(L.metric)}</label><select class="idh-lab-select idh-q-cs-met">${hasMetrics ? curDs.value_cols.map((c, i) => `<option value="${i}"${i === st.cs.valIdx ? ' selected' : ''}>${esc(st.cs.csv.headers[c] || '')}</option>`).join('') : ''}</select></div>
      <div class="idh-q-field"><label class="idh-q-label">${esc(L.view)}</label><select class="idh-lab-select idh-q-cs-view"><option value="lorenz"${st.cs.view === 'lorenz' ? ' selected' : ''}>${esc(t.views.lorenz)}</option><option value="hist"${st.cs.view === 'hist' ? ' selected' : ''}>${esc(t.views.hist)}</option></select></div>
    `;
    u.controlsEl.querySelector('.idh-q-cs-ds').onchange = e => { st.cs.dsId = e.target.value; st.cs.timeIdx = 0; st.cs.filterIdx = 0; st.cs.valIdx = 0; st.cs.csv = null; runCurrent(root); };
    u.controlsEl.querySelector('.idh-q-cs-per').onchange = e => { st.cs.timeIdx = Number(e.target.value); runCurrent(root); };
    u.controlsEl.querySelector('.idh-q-cs-flt').onchange = e => { st.cs.filterIdx = Number(e.target.value); runCurrent(root); };
    u.controlsEl.querySelector('.idh-q-cs-met').onchange = e => { st.cs.valIdx = Number(e.target.value); runCurrent(root); };
    u.controlsEl.querySelector('.idh-q-cs-view').onchange = e => { st.cs.view = e.target.value; runCurrent(root); };
  }

  async function runTS(root) {
    const st = getState(root), M = window.IDHQuantMath, t = T[st.lang], u = uiParts(ensurePane(root));
    if (!st.ts.ds) return clearStage(root, t.msg.pick);
    clearStage(root, t.msg.loading);
    const raw = await loadSeriesRows(st, st.ts.ds, st.ts.col);
    const rows = M.transformSeries(raw, st.ts.tr, st.axis);
    const d = M.describe(rows);
    if (!d) return clearStage(root, t.msg.noOverlap);
    const ds = getDs(st, st.ts.ds), lbl = seriesLabel(st, st.ts.ds, st.ts.col);
    u.statusEl.style.display = 'none';
    u.srcEl.textContent = (st.lang === 'he' ? 'מקור: ' : 'Source: ') + (st.lang === 'he' ? ds.source_he : ds.source_en);
    const trSlope = d.trend && !d.trend.error ? `${d.trend.slope >= 0 ? '+' : ''}${fmt(d.trend.slope, 3)}/per (p=${fmtP(d.trend.pSlope)})` : '—';
    setKPIs(u, [
      { label: 'n', val: String(d.n), sub: `${d.first.label} → ${d.last.label}` },
      { label: st.lang === 'he' ? 'ממוצע / חציון' : 'Mean / Median', val: `${fmt(d.mean)} / ${fmt(d.median)}` },
      { label: st.lang === 'he' ? 'סטיית תקן / IQR' : 'SD / IQR', val: `${fmt(d.sd)} / ${fmt(d.iqr)}` },
      { label: st.lang === 'he' ? 'מינ׳ / מקס׳' : 'Min / Max', val: `${fmt(d.min)} / ${fmt(d.max)}`, sub: `${d.minLabel} | ${d.maxLabel}` },
      { label: st.lang === 'he' ? 'צידוד (Skew)' : 'Skewness', val: fmt(d.skewness, 2), sub: d.outliers.length ? `|Z|≥2: ${d.outliers.length}` : 'No |Z|≥2 outliers' },
      { label: st.lang === 'he' ? 'מגמה ליניארית' : 'Linear Trend', val: trSlope }
    ]);
    const th = getTheme(root), ch = ensureChart(root, u.chartEl);
    if (ch) {
      const trendLine = d.trend && !d.trend.error ? rows.map((_, i) => +(d.trend.intercept + d.trend.slope * i).toFixed(3)) : [];
      ch.setOption({
        backgroundColor: 'transparent', animationDuration: 260,
        tooltip: { trigger: 'axis', confine: true, backgroundColor: th.tipBg, borderColor: th.border, textStyle: { color: th.text, fontSize: 12.5 } },
        legend: { top: 0, textStyle: { color: th.text, fontSize: 12 } },
        grid: { top: 36, left: 16, right: 24, bottom: 32, containLabel: true },
        xAxis: { type: 'category', data: rows.map(r => r.label), axisLabel: { color: th.muted, fontSize: 10.5, rotate: rows.length > 14 ? 35 : 0 } },
        yAxis: { type: 'value', scale: true, axisLabel: { color: th.muted, fontSize: 11 }, splitLine: { lineStyle: { color: th.grid } } },
        series: [
          { name: `${lbl} (${t.transforms[st.ts.tr]})`, type: 'line', showSymbol: rows.length <= 24, lineStyle: { width: 2.4, color: COLOR_A }, itemStyle: { color: COLOR_A }, markLine: { silent: true, symbol: 'none', lineStyle: { type: 'dotted', color: COLOR_C }, label: { position: 'insideEndTop', color: COLOR_C, fontSize: 11, formatter: () => (st.lang === 'he' ? 'ממוצע: ' : 'Mean: ') + fmt(d.mean, 2) }, data: [{ yAxis: d.mean, name: 'Mean' }] }, data: rows.map(r => +r.val.toFixed(4)) },
          ...(trendLine.length ? [{ name: st.lang === 'he' ? 'מגמה (OLS)' : 'OLS Trend', type: 'line', showSymbol: false, lineStyle: { width: 2, type: 'dashed', color: COLOR_B }, data: trendLine }] : [])
        ]
      }, true);
      resizeChart(root);
    }
    setTable(st, u, `${lbl} — ${t.transforms[st.ts.tr]}`, [st.lang === 'he' ? 'תקופה' : 'Period', st.lang === 'he' ? 'ערך' : 'Value', 'Z-Score'], rows.map(r => [esc(r.label), fmt(r.val, 3), d.sd > 0 ? fmt((r.val - d.mean) / d.sd, 2) : '0.00']));
  }

  async function runBiv(root) {
    const st = getState(root), M = window.IDHQuantMath, t = T[st.lang], u = uiParts(ensurePane(root));
    if (!st.biv.dsX || !st.biv.dsY) return clearStage(root, t.msg.pickPair);
    clearStage(root, t.msg.loading);
    const [rx, ry] = await Promise.all([loadSeriesRows(st, st.biv.dsX, st.biv.colX), loadSeriesRows(st, st.biv.dsY, st.biv.colY)]);
    const mapY = new Map(ry.map(r => [r.key, r.val]));
    const pairs = rx.filter(r => mapY.has(r.key)).map(r => ({ label: r.label, x: r.val, y: mapY.get(r.key) }));
    const res = M.bivariateOLS(pairs);
    if (res.error) return clearStage(root, t.msg.noOverlap);
    const dsX = getDs(st, st.biv.dsX), dsY = getDs(st, st.biv.dsY);
    const lblX = seriesLabel(st, st.biv.dsX, st.biv.colX), lblY = seriesLabel(st, st.biv.dsY, st.biv.colY);
    u.statusEl.style.display = 'none';
    u.eqEl.style.display = 'block';
    const srcs = [...new Set([st.lang === 'he' ? dsX?.source_he : dsX?.source_en, st.lang === 'he' ? dsY?.source_he : dsY?.source_en].filter(Boolean))];
    u.srcEl.textContent = (st.lang === 'he' ? 'מקור: ' : 'Sources: ') + srcs.join(' · ');
    u.eqEl.innerHTML = `<strong>OLS:</strong> Y = ${fmt(res.intercept, 3)} ${res.slope >= 0 ? '+' : '−'} ${fmt(Math.abs(res.slope), 4)}·X &nbsp;|&nbsp; 95% CI: [${fmt(res.ciLo, 4)}, ${fmt(res.ciHi, 4)}] &nbsp;|&nbsp; <strong>t</strong> = ${fmt(res.tSlope, 2)}, <strong>p</strong> = ${fmtP(res.pSlope)} <span class="idh-q-sig">${M.sigStars(res.pSlope)}</span>`;
    setKPIs(u, [
      { label: 'n (df)', val: `${res.n} (${res.df})` },
      { label: 'Pearson r', val: `${res.r >= 0 ? '+' : ''}${fmt(res.r, 3)}`, sub: `p = ${fmtP(res.pSlope)} ${M.sigStars(res.pSlope)}` },
      { label: 'Spearman ρ', val: `${res.spearmanRho >= 0 ? '+' : ''}${fmt(res.spearmanRho, 3)}`, sub: `p = ${fmtP(res.pSpear)}` },
      { label: 'R² / Adj R²', val: `${fmt(res.r2, 3)} / ${fmt(res.adjR2, 3)}` },
      { label: 'RMSE', val: fmt(res.rmse, 3) },
      { label: 'Durbin-Watson', val: fmt(res.durbinWatson, 2) }
    ]);
    const th = getTheme(root), ch = ensureChart(root, u.chartEl);
    if (ch) {
      if (st.biv.view === 'lag') {
        const maxLag = Math.min(6, Math.floor(pairs.length / 3));
        const ccf = M.crossCorrelation(pairs, Math.max(2, maxLag));
        ch.setOption({ backgroundColor: 'transparent', animationDuration: 260, tooltip: { trigger: 'axis', confine: true, backgroundColor: th.tipBg, borderColor: th.border, textStyle: { color: th.text } }, grid: { top: 24, left: 16, right: 20, bottom: 34, containLabel: true }, xAxis: { type: 'category', data: ccf.map(c => `Lag ${c.lag >= 0 ? '+' : ''}${c.lag}`), axisLabel: { color: th.muted } }, yAxis: { type: 'value', min: -1, max: 1, axisLabel: { color: th.muted }, splitLine: { lineStyle: { color: th.grid } } }, series: [{ type: 'bar', barMaxWidth: 30, data: ccf.map(c => ({ value: c.r !== null ? +c.r.toFixed(3) : 0, itemStyle: { color: (c.p !== null && c.p < 0.05) ? COLOR_B : COLOR_A } })) }] }, true);
      } else {
        ch.setOption({ backgroundColor: 'transparent', animationDuration: 260, tooltip: { trigger: 'item', confine: true, backgroundColor: th.tipBg, borderColor: th.border, textStyle: { color: th.text } }, grid: { top: 24, left: 16, right: 24, bottom: 42, containLabel: true }, xAxis: { type: 'value', scale: true, name: lblX, nameLocation: 'middle', nameGap: 28, nameTextStyle: { color: COLOR_A, fontSize: 11.5 }, axisLabel: { color: th.muted }, splitLine: { lineStyle: { color: th.grid } } }, yAxis: { type: 'value', scale: true, name: lblY, nameTextStyle: { color: COLOR_B, fontSize: 11.5 }, axisLabel: { color: th.muted }, splitLine: { lineStyle: { color: th.grid } } }, series: [{ name: 'Observed', type: 'scatter', symbolSize: pairs.length <= 28 ? 10 : 7, itemStyle: { color: COLOR_A, opacity: 0.85 }, data: pairs.map(p => ({ value: [p.x, p.y], name: p.label })) }, { name: 'OLS Fit', type: 'line', showSymbol: false, silent: true, lineStyle: { color: COLOR_B, width: 2.2 }, data: res.band.map(b => [b.x, +b.yhat.toFixed(4)]) }, { name: '95% CI Upper', type: 'line', showSymbol: false, silent: true, lineStyle: { color: COLOR_B, width: 1, type: 'dashed', opacity: 0.55 }, data: res.band.map(b => [b.x, +b.hi.toFixed(4)]) }, { name: '95% CI Lower', type: 'line', showSymbol: false, silent: true, lineStyle: { color: COLOR_B, width: 1, type: 'dashed', opacity: 0.55 }, data: res.band.map(b => [b.x, +b.lo.toFixed(4)]) }] }, true);
      }
      resizeChart(root);
    }
    setTable(st, u, `OLS: ${lblY} ~ ${lblX}`, ['Term', 'Coef (β)', 'Std. Err', 't-stat', 'p-value', '95% CI'], [['Intercept', fmt(res.intercept, 4), fmt(res.seIntercept, 4), '—', '—', '—'], [esc(lblX), fmt(res.slope, 4), fmt(res.seSlope, 4), fmt(res.tSlope, 2), `${fmtP(res.pSlope)} ${M.sigStars(res.pSlope)}`, `[${fmt(res.ciLo, 3)}, ${fmt(res.ciHi, 3)}]`]]);
  }

  async function runOLS(root) {
    const st = getState(root), M = window.IDHQuantMath, t = T[st.lang], u = uiParts(ensurePane(root));
    if (!st.ols.dsY || !st.ols.xs.length) return clearStage(root, t.msg.pickOls);
    clearStage(root, t.msg.loading);
    const allData = await Promise.all([loadSeriesRows(st, st.ols.dsY, st.ols.colY), ...st.ols.xs.map(x => loadSeriesRows(st, x.ds, x.col))]);
    const yRows = allData[0], xMaps = allData.slice(1).map(arr => new Map(arr.map(r => [r.key, r.val])));
    const xKeys = st.ols.xs.map((_, i) => `x${i}`);
    const joined = [];
    for (const r of yRows) {
      if (!xMaps.every(m => m.has(r.key))) continue;
      const row = { label: r.label, y: r.val };
      xKeys.forEach((xk, i) => { row[xk] = xMaps[i].get(r.key); });
      joined.push(row);
    }
    const res = M.multipleOLS(joined, 'y', xKeys);
    if (res.error === 'collinear') return clearStage(root, t.msg.collinear);
    if (res.error) return clearStage(root, t.msg.noOverlap);
    u.statusEl.style.display = 'none';
    u.eqEl.style.display = 'none';
    const allIds = [st.ols.dsY, ...st.ols.xs.map(x => x.ds)];
    const srcs = [...new Set(allIds.map(id => { const d = getDs(st, id); return st.lang === 'he' ? d?.source_he : d?.source_en; }).filter(Boolean))];
    u.srcEl.textContent = (st.lang === 'he' ? 'מקור: ' : 'Sources: ') + srcs.join(' · ');
    setKPIs(u, [
      { label: 'n / k', val: `${res.n} / ${res.k}`, sub: `df = ${res.dfResid}` },
      { label: 'R² / Adj R²', val: `${fmt(res.r2, 3)} / ${fmt(res.adjR2, 3)}` },
      { label: 'F-statistic', val: fmt(res.fStat, 2), sub: `p = ${fmtP(res.fP)} ${M.sigStars(res.fP)}` },
      { label: 'AIC / BIC', val: `${fmt(res.aic, 1)} / ${fmt(res.bic, 1)}` },
      { label: 'Durbin-Watson', val: fmt(res.durbinWatson, 2) }
    ]);
    const xLabels = st.ols.xs.map(x => seriesLabel(st, x.ds, x.col));
    const th = getTheme(root), ch = ensureChart(root, u.chartEl);
    if (ch) {
      if (st.ols.view === 'coef') {
        const preds = res.coefs.slice(1);
        ch.setOption({ backgroundColor: 'transparent', animationDuration: 260, tooltip: { trigger: 'axis', confine: true, backgroundColor: th.tipBg, borderColor: th.border, textStyle: { color: th.text } }, grid: { top: 20, left: 160, right: 32, bottom: 28, containLabel: false }, xAxis: { type: 'value', name: 'Std. β', axisLabel: { color: th.muted }, splitLine: { lineStyle: { color: th.grid } } }, yAxis: { type: 'category', data: xLabels, axisLabel: { color: th.text, width: 145, overflow: 'truncate' } }, series: [{ type: 'bar', barMaxWidth: 24, data: preds.map(c => ({ value: +(c.stdBeta || 0).toFixed(3), itemStyle: { color: (c.stdBeta || 0) >= 0 ? COLOR_A : COLOR_B } })) }] }, true);
      } else if (st.ols.view === 'resid') {
        const resids = res.fitted.map(f => ({ label: f.label, yhat: f.yhat, e: f.y - f.yhat }));
        const rss = resids.reduce((acc, r) => acc + r.e * r.e, 0);
        const rmse = Math.sqrt(rss / Math.max(1, res.dfResid || resids.length));
        const band2 = +(2 * rmse).toFixed(4);
        ch.setOption({
          backgroundColor: 'transparent', animationDuration: 260,
          tooltip: {
            trigger: 'item', confine: true, backgroundColor: th.tipBg, borderColor: th.border, textStyle: { color: th.text, fontSize: 12.5 },
            formatter: p => `<strong>${esc(p.data.name)}</strong><br/>Fitted (Ŷ): ${fmt(p.data.value[0], 3)}<br/>Residual (Y − Ŷ): ${fmt(p.data.value[1], 3)}`
          },
          grid: { top: 28, left: 16, right: 24, bottom: 42, containLabel: true },
          xAxis: { type: 'value', scale: true, name: 'Fitted (Ŷ)', nameLocation: 'middle', nameGap: 28, nameTextStyle: { color: COLOR_A, fontSize: 11.5 }, axisLabel: { color: th.muted }, splitLine: { lineStyle: { color: th.grid } } },
          yAxis: { type: 'value', scale: true, name: 'Residual (Y − Ŷ)', nameTextStyle: { color: COLOR_B, fontSize: 11.5 }, axisLabel: { color: th.muted }, splitLine: { lineStyle: { color: th.grid } } },
          series: [{
            name: 'Residuals', type: 'scatter', symbolSize: resids.length <= 28 ? 10 : 7,
            itemStyle: { color: COLOR_A, opacity: 0.85 },
            data: resids.map(r => ({ name: r.label, value: [+r.yhat.toFixed(4), +r.e.toFixed(4)] })),
            markLine: {
              silent: true, symbol: 'none',
              data: [
                { yAxis: 0, lineStyle: { color: COLOR_B, width: 1.8, type: 'dashed' }, label: { position: 'insideEndTop', color: COLOR_B, fontSize: 11, formatter: '0' } },
                { yAxis: band2, lineStyle: { color: th.muted, width: 1, type: 'dotted' }, label: { position: 'insideEndTop', color: th.muted, fontSize: 10.5, formatter: '+2σ' } },
                { yAxis: -band2, lineStyle: { color: th.muted, width: 1, type: 'dotted' }, label: { position: 'insideEndBottom', color: th.muted, fontSize: 10.5, formatter: '−2σ' } }
              ]
            }
          }]
        }, true);
      } else {
        ch.setOption({ backgroundColor: 'transparent', animationDuration: 260, tooltip: { trigger: 'axis', confine: true, backgroundColor: th.tipBg, borderColor: th.border, textStyle: { color: th.text } }, legend: { top: 0, textStyle: { color: th.text } }, grid: { top: 36, left: 16, right: 20, bottom: 32, containLabel: true }, xAxis: { type: 'category', data: res.fitted.map(f => f.label), axisLabel: { color: th.muted, rotate: res.fitted.length > 14 ? 35 : 0 } }, yAxis: { type: 'value', scale: true, axisLabel: { color: th.muted }, splitLine: { lineStyle: { color: th.grid } } }, series: [{ name: 'Actual Y', type: 'line', lineStyle: { width: 2.4, color: COLOR_A }, itemStyle: { color: COLOR_A }, data: res.fitted.map(f => +f.y.toFixed(3)) }, { name: 'Fitted Ŷ', type: 'line', lineStyle: { width: 2.2, type: 'dashed', color: COLOR_B }, itemStyle: { color: COLOR_B }, data: res.fitted.map(f => +f.yhat.toFixed(3)) }] }, true);
      }
      resizeChart(root);
    }
    setTable(st, u, `Multiple OLS: ${seriesLabel(st, st.ols.dsY, st.ols.colY)}`, ['Variable', 'Coef (β)', 'Std. Err', 'Std. β', 't-stat', 'p-value', 'VIF'], res.coefs.map((c, idx) => {
      const name = idx === 0 ? 'Intercept' : esc(xLabels[idx - 1]);
      const vifTxt = c.vif === null ? '—' : (c.vif > 5 ? `<span class="idh-q-warn">${fmt(c.vif, 2)}</span>` : fmt(c.vif, 2));
      return [name, fmt(c.beta, 4), fmt(c.se, 4), fmt(c.stdBeta, 3), fmt(c.t, 2), `${fmtP(c.p)} <span class="idh-q-sig">${M.sigStars(c.p)}</span>`, vifTxt];
    }));
  }

  async function runCS(root) {
    const st = getState(root), M = window.IDHQuantMath, t = T[st.lang], u = uiParts(ensurePane(root));
    const ds = (st.expCat?.datasets || []).find(d => d.id === st.cs.dsId);
    if (!ds) return clearStage(root, t.msg.pickCs);
    if (!st.cs.csv || st.cs.csvLang !== st.lang) {
      clearStage(root, t.msg.loading);
      st.cs.csv = await fetchCSV(st.lang === 'he' ? ds.he_url : ds.en_url);
      st.cs.csvLang = st.lang;
      const pSet = new Set(), fSet = new Set();
      st.cs.periods = []; st.cs.filters = [];
      const hasTime = ds.time_col !== null && ds.time_col !== undefined;
      const hasFilter = ds.filter_col !== null && ds.filter_col !== undefined;
      for (const r of st.cs.csv.rows) {
        if (hasTime) { const p = r[ds.time_col]?.trim(); if (p && !pSet.has(p)) { pSet.add(p); st.cs.periods.push(p); } }
        if (hasFilter) { const f = r[ds.filter_col]?.trim(); if (f && !fSet.has(f)) { fSet.add(f); st.cs.filters.push(f); } }
      }
      renderControls(root);
    }
    if (st.cs.periods.length && st.cs.timeIdx >= st.cs.periods.length) st.cs.timeIdx = 0;
    if (st.cs.filters.length && st.cs.filterIdx >= st.cs.filters.length) st.cs.filterIdx = 0;
    if (ds.value_cols.length && st.cs.valIdx >= ds.value_cols.length) st.cs.valIdx = 0;
    const activeP = st.cs.periods[st.cs.timeIdx], activeF = st.cs.filters[st.cs.filterIdx], vCol = ds.value_cols[st.cs.valIdx];
    const items = [];
    for (const r of st.cs.csv.rows) {
      if (activeP && r[ds.time_col]?.trim() !== activeP) continue;
      if (ds.filter_col !== null && ds.filter_col !== undefined && activeF && r[ds.filter_col]?.trim() !== activeF) continue;
      const name = r[ds.category_col]?.trim(), val = toNum(r[vCol]);
      if (name && val !== null) items.push({ name, val });
    }
    const cs = M.analyzeCrossSection(items);
    if (!cs) return clearStage(root, t.msg.noOverlap);
    u.statusEl.style.display = 'none';
    u.eqEl.style.display = 'none';
    u.srcEl.textContent = (st.lang === 'he' ? 'מקור: ' : 'Source: ') + (st.lang === 'he' ? ds.source_he : ds.source_en);
    setKPIs(u, [
      { label: 'n', val: String(cs.n) },
      { label: 'Mean / Median', val: `${fmt(cs.desc.mean)} / ${fmt(cs.desc.median)}` },
      { label: 'Gini', val: fmt(cs.gini, 3) },
      { label: 'HHI (0–10,000)', val: fmt(cs.hhi10k, 0), sub: cs.effectiveN ? `Eff. N = ${fmt(cs.effectiveN, 2)}` : '' },
      { label: 'Top-3 / Top-5', val: cs.cr3 !== null ? `${fmt(cs.cr3, 1)}% / ${fmt(cs.cr5, 1)}%` : '—' },
      { label: '80% Share Count', val: cs.pareto80 !== null ? `${cs.pareto80} of ${cs.n}` : '—' }
    ]);
    const th = getTheme(root), ch = ensureChart(root, u.chartEl);
    if (ch) {
      if (st.cs.view === 'hist' || !cs.lorenz.length) {
        ch.setOption({ backgroundColor: 'transparent', animationDuration: 260, tooltip: { trigger: 'axis', confine: true, backgroundColor: th.tipBg, borderColor: th.border, textStyle: { color: th.text } }, grid: { top: 24, left: 16, right: 20, bottom: 42, containLabel: true }, xAxis: { type: 'category', data: cs.histogram.map(b => `${fmt(b.lo, 1)}–${fmt(b.hi, 1)}`), axisLabel: { color: th.muted, fontSize: 10, rotate: 30 } }, yAxis: { type: 'value', axisLabel: { color: th.muted }, splitLine: { lineStyle: { color: th.grid } } }, series: [{ name: 'Count', type: 'bar', itemStyle: { color: COLOR_A, borderRadius: [3, 3, 0, 0] }, data: cs.histogram.map(b => b.count) }] }, true);
      } else {
        ch.setOption({ backgroundColor: 'transparent', animationDuration: 260, tooltip: { trigger: 'axis', confine: true, backgroundColor: th.tipBg, borderColor: th.border, textStyle: { color: th.text } }, legend: { top: 0, textStyle: { color: th.text } }, grid: { top: 36, left: 16, right: 24, bottom: 38, containLabel: true }, xAxis: { type: 'value', min: 0, max: 100, name: 'Cumulative Entities (%)', nameLocation: 'middle', nameGap: 24, axisLabel: { color: th.muted }, splitLine: { lineStyle: { color: th.grid } } }, yAxis: { type: 'value', min: 0, max: 100, name: 'Cumulative Share (%)', axisLabel: { color: th.muted }, splitLine: { lineStyle: { color: th.grid } } }, series: [{ name: 'Equality Line', type: 'line', showSymbol: false, lineStyle: { type: 'dashed', color: th.muted, width: 1.5 }, data: [[0, 0], [100, 100]] }, { name: `Lorenz (Gini = ${fmt(cs.gini, 3)})`, type: 'line', showSymbol: false, lineStyle: { color: COLOR_B, width: 2.5 }, areaStyle: { color: 'rgba(122,28,46,0.12)' }, data: cs.lorenz.map(p => [+p.popPct.toFixed(2), +p.valPct.toFixed(2)]) }] }, true);
      }
      resizeChart(root);
    }
    setTable(st, u, `${st.lang === 'he' ? ds.title_he : ds.title_en}${activeP ? ' (' + activeP + ')' : ''}`, ['#', st.cs.csv.headers[ds.category_col] || 'Entity', st.cs.csv.headers[vCol] || 'Value', 'Share %', 'Cum %', 'Z-Score'], cs.ranked.slice(0, 50).map(r => [r.rank, esc(r.name), fmt(r.val, 2), r.sharePct !== null ? fmt(r.sharePct, 2) + '%' : '—', r.cumPct !== null ? fmt(r.cumPct, 1) + '%' : '—', fmt(r.z, 2)]));
  }

  async function runCurrent(root) {
    const st = getState(root);
    if (st.active) syncUrl(st);
    const t = T[st.lang];
    if (!window.IDHQuantMath) {
      clearStage(root, t.msg.mathMissing);
      setTimeout(() => { if (st.active && window.IDHQuantMath) runCurrent(root); }, 350);
      return;
    }
    if (!st.cmpCat && !st.expCat) {
      clearStage(root, t.msg.catLoading);
      await loadCatalogs(root);
      renderControls(root);
    }
    try {
      if (st.sub === 'ts') await runTS(root);
      else if (st.sub === 'biv') await runBiv(root);
      else if (st.sub === 'ols') await runOLS(root);
      else await runCS(root);
    } catch (e) {
      console.error('[QuantStudio]', e);
      clearStage(root, 'Unable to load dataset for quantitative analysis.');
    }
  }

  function renderAll(root) {
    renderSubtabs(root);
    renderControls(root);
    runCurrent(root);
  }

  async function openStudio(root, sub) {
    const st = getState(root);
    st.lang = isRtl(root) ? 'he' : 'en';
    st.active = true;
    if (sub) st.sub = sub;

    const pane = ensurePane(root);
    root.querySelectorAll('.idh-pane-chooser, .idh-pane-compare, .idh-pane-explore').forEach(el => {
      el.classList.add('idh-pane-hidden');
    });
    pane.classList.remove('idh-pane-hidden');

    renderSubtabs(root);
    if (!st.cmpCat) {
      clearStage(root, T[st.lang].msg.catLoading);
      await loadCatalogs(root);
      renderPresets(root);
    }
    renderControls(root);
    await runCurrent(root);
    requestAnimationFrame(() => resizeChart(root));
  }

  function closeStudio(root) {
    const st = getState(root);
    st.active = false;
    syncUrl(st);
    root.querySelector('.idh-pane-quant')?.classList.add('idh-pane-hidden');
    root.querySelector('.idh-pane-chooser')?.classList.remove('idh-pane-hidden');
  }

  document.addEventListener('click', (e) => {
    const card = e.target.closest('.idh-choice-card.is-quant');
    if (card) {
      const root = card.closest('.idh-lab');
      if (root) { e.preventDefault(); e.stopPropagation(); openStudio(root); }
      return;
    }
    const presetBtn = e.target.closest('.idh-pane-quant [data-qpreset]');
    if (presetBtn) {
      const root = presetBtn.closest('.idh-lab');
      if (root) {
        e.preventDefault();
        const st = getState(root);
        const pr = st.presets?.[Number(presetBtn.dataset.qpreset)];
        if (pr) { pr.apply(); openStudio(root, st.sub); }
      }
      return;
    }
    const subBtn = e.target.closest('.idh-pane-quant [data-qsub]');
    if (subBtn) {
      const root = subBtn.closest('.idh-lab');
      if (root) { e.preventDefault(); openStudio(root, subBtn.dataset.qsub); }
      return;
    }
    const backBtn = e.target.closest('.idh-q-back-pill');
    if (backBtn) {
      const root = backBtn.closest('.idh-lab');
      if (root) { e.preventDefault(); closeStudio(root); }
      return;
    }
    const modeBtn = e.target.closest('.idh-lab-mode-tabs .idh-lab-mode-btn');
    if (modeBtn) {
      const root = modeBtn.closest('.idh-lab');
      if (root) {
        const st = getState(root);
        st.active = false;
        root.querySelector('.idh-pane-quant')?.classList.add('idh-pane-hidden');
      }
      return;
    }
    const pane = e.target.closest('.idh-pane-quant');
    if (!pane) return;
    const root = pane.closest('.idh-lab');
    if (!root) return;
    const st = getState(root);
    const strip = s => String(s).replace(/<[^>]+>/g, '');

    if (e.target.closest('.idh-q-cite') && st.lastTable.rows.length) {
      syncUrl(st);
      openCiteModal(root, st);
    } else if (e.target.closest('.idh-q-link')) {
      syncUrl(st);
      copyText(window.location.href, e.target.closest('.idh-q-link'), st.lang, 'link');
    } else if (e.target.closest('.idh-q-png')) {
      exportPngMobileSafe(st.chart, `israel-data-quant-${st.sub}-${st.lang}.png`, root, st.lang);
    } else if (e.target.closest('.idh-q-csv') && st.lastTable.rows.length) {
      downloadCSV(st.lastTable.headers, st.lastTable.rows.map(r => r.map(strip)), `israel-data-quant-${st.sub}-${st.lang}.csv`);
    } else if (e.target.closest('.idh-q-md') && st.lastTable.rows.length) {
      copyText(toMarkdownTable(st.lastTable.headers, st.lastTable.rows.map(r => r.map(strip))), e.target.closest('.idh-q-md'), st.lang, 'md');
    } else if (e.target.closest('.idh-q-tex') && st.lastTable.rows.length) {
      copyText(toLatexTable(st.lastTable.headers, st.lastTable.rows.map(r => r.map(strip)), st.lastTable.title), e.target.closest('.idh-q-tex'), st.lang, 'tex');
    }
  }, true);

  function watchRoot(root) {
    if (root.dataset.quantV2Watched) return;
    root.dataset.quantV2Watched = '1';
    ensureCard(root);
    loadCatalogs(root).then(() => {
      const st = getState(root);
      if (applyUrlParams(st)) openStudio(root, st.sub);
    });

    let raf = 0;
    const mo = new MutationObserver(() => {
      if (raf) return;
      raf = requestAnimationFrame(() => {
        raf = 0;
        ensureCard(root);
        const st = getState(root);
        const nextLang = isRtl(root) ? 'he' : 'en';
        const langChanged = nextLang !== st.lang;
        if (langChanged) st.lang = nextLang;
        if (st.active) {
          const hadPane = !!root.querySelector('.idh-pane-quant');
          if (!hadPane || langChanged) {
            openStudio(root);
          }
        }
      });
    });
    mo.observe(root, { attributes: true, attributeFilter: ['dir'], childList: true });

    if (window.ResizeObserver) {
      new ResizeObserver(() => {
        if (getState(root).active) resizeChart(root);
      }).observe(root);
    }


  }

  function boot() {
    injectScopedStyles();
    document.querySelectorAll('.idh-lab').forEach(watchRoot);
  }

  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', boot);
  else boot();
  setTimeout(boot, 500);
  setTimeout(boot, 1600);
})();
