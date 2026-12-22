/* Israel Data Hub: Quantitative Studio Companion UI (v1.0)
 * Attaches seamlessly to any .idh-lab container with zero edits to Card 06.
 * Requires: window.echarts (loaded by Card 06) and window.IDHQuantMath.
 */
(function () {
  'use strict';

  const COLOR_A = '#1F3A52';
  const COLOR_B = '#7A1C2E';
  const COLOR_C = '#2A7B6F';
  const PALETTE = ['#1F3A52', '#7A1C2E', '#2A7B6F', '#B87333', '#2E6F95', '#8C6D46'];
  const csvCache = {};

  const T = {
    en: {
      tab: 'Quant Studio',
      badge: 'Econometrics & Statistics',
      cardTitle: 'Quantitative Analysis Studio',
      cardDesc: 'Run descriptive diagnostics, series transforms, bivariate & lag OLS, multiple regression with VIF, and cross-sectional Gini/HHI concentration across every hub dataset.',
      cardTags: ['OLS & VIF', 'Lag CCF', 'Gini & HHI', 'LaTeX / CSV'],
      cardCta: 'Open Quant Studio →',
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
        fit: 'Actual vs. Fitted', coef: 'Std. Beta Plot',
        lorenz: 'Lorenz Curve', hist: 'Frequency Histogram'
      },
      btn: { png: 'PNG', csv: 'Download CSV', md: 'Copy Markdown', tex: 'Copy LaTeX', copied: 'Copied!', close: 'Close', pngHint: 'Long-press or tap image to save on iOS/mobile' },
      msg: {
        pick: 'Select a dataset and indicator above to run quantitative diagnostics.',
        pickPair: 'Select both X and Y indicators to compute OLS regression and lag correlation.',
        pickOls: 'Select Dependent Y and add at least 1 Predictor X (up to 5) on the same axis.',
        pickCs: 'Select any Explore dataset above to compute Gini, HHI, percentiles, and concentration.',
        noOverlap: 'Not enough overlapping observations (minimum n = 4 required).',
        collinear: 'Model matrix is singular (perfect collinearity among predictors). Remove a redundant X.',
        loading: 'Computing quantitative analysis…'
      }
    },
    he: {
      tab: 'מעבדה כמותית',
      badge: 'אקונומטריקה וסטטיסטיקה',
      cardTitle: 'סטודיו לניתוח כמותי',
      cardDesc: 'הריצו סטטיסטיקה תיאורית, טרנספורמציות, רגרסיית OLS דו-משתנית ורב-משתנית עם VIF, מתאמי פיגור ומדדי ריכוזיות (ג׳יני ו-HHI) על כל מערכי הנתונים.',
      cardTags: ['OLS ו-VIF', 'מתאם פיגור', 'ג׳יני ו-HHI', 'LaTeX / CSV'],
      cardCta: '← כניסה למעבדה הכמותית',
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
        fit: 'בפועל מול חזוי', coef: 'מקדמי בטא מתוקננים',
        lorenz: 'עקומת לורנץ', hist: 'היסטוגרמת שכיחויות'
      },
      btn: { png: 'PNG', csv: 'הורדת CSV', md: 'העתק Markdown', tex: 'העתק LaTeX', copied: 'הועתק!', close: 'סגור', pngHint: 'לחיצה ארוכה על התמונה לשמירה בנייד' },
      msg: {
        pick: 'בחרו מערך נתונים ומדד למעלה להצגת ניתוח כמותי.',
        pickPair: 'בחרו משתנה X ומשתנה Y לחישוב רגרסיית OLS ומתאם פיגור.',
        pickOls: 'בחרו משתנה תלוי Y והוסיפו לפחות משתנה מסביר X אחד (עד 5).',
        pickCs: 'בחרו מערך נתונים לחישוב מדד ג׳יני, HHI, אחוזונים וריכוזיות.',
        noOverlap: 'אין מספיק תצפיות חופפות (נדרש לפחות n = 4).',
        collinear: 'מולטיקולינאריות מושלמת בין המשתנים המסבירים. הסירו משתנה חופף.',
        loading: 'מחשב ניתוח כמותי…'
      }
    }
  };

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
    modal.innerHTML = `
      <div class="idh-png-modal-card">
        <div class="idh-png-modal-head">
          <span>${esc(T[lang].btn.pngHint)}</span>
          <button type="button" class="idh-lab-btn idh-png-close">${esc(T[lang].btn.close)}</button>
        </div>
        <img src="${url}" alt="${esc(filename)}" />
      </div>
    `;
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
    return [
      '\\begin{table}[htbp]', '\\centering',
      `\\caption{${escTex(caption || 'Quantitative Summary')}}`,
      `\\begin{tabular}{${cols}}`, '\\hline',
      headers.map(escTex).join(' & ') + ' \\\\', '\\hline',
      ...rows.map(r => r.map(escTex).join(' & ') + ' \\\\'),
      '\\hline', '\\end{tabular}', '\\end{table}'
    ].join('\n');
  }

  function attachQuant(root) {
    if (root.dataset.quantAttached) return;
    root.dataset.quantAttached = '1';

    const catalogUrl = root.dataset.catalog;
    if (!catalogUrl || !window.IDHQuantMath) return;
    const exploreUrl = root.dataset.explore || catalogUrl.replace(/catalog\.json(\?.*)?$/, 'explore_catalog.json$1');
    const M = window.IDHQuantMath;

    const st = {
      active: false,
      lang: root.getAttribute('dir') === 'rtl' ? 'he' : 'en',
      sub: 'ts',
      axis: 'YEAR',
      cmpCat: null,
      expCat: null,
      ts: { ds: '', col: 1, tr: 'raw' },
      biv: { dsX: '', colX: 1, dsY: '', colY: 1, tr: 'raw', view: 'scatter' },
      ols: { dsY: '', colY: 1, xs: [], view: 'fit' }, // xs: [{ ds, col }]
      cs: { dsId: '', timeIdx: 0, filterIdx: 0, valIdx: 0, view: 'lorenz', csv: null, periods: [], filters: [] },
      lastTable: { headers: [], rows: [], title: 'quant-export' }
    };

    const pane = document.createElement('div');
    pane.className = 'idh-pane-quant idh-pane-hidden';
    pane.innerHTML = `
      <div class="idh-q-subtabs"></div>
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
      <div class="idh-lab-footer">
        <span class="idh-q-sources"></span>
        <div class="idh-lab-group">
          <button type="button" class="idh-lab-btn idh-q-md"></button>
          <button type="button" class="idh-lab-btn idh-q-tex"></button>
          <button type="button" class="idh-lab-btn idh-q-png"></button>
          <button type="button" class="idh-lab-btn idh-q-csv"></button>
        </div>
      </div>
    `;
    root.appendChild(pane);

    const subtabsEl = pane.querySelector('.idh-q-subtabs');
    const controlsEl = pane.querySelector('.idh-q-controls');
    const inlineBar = pane.querySelector('.idh-q-inline-bar');
    const kpiEl = pane.querySelector('.idh-q-kpi-grid');
    const eqEl = pane.querySelector('.idh-q-equation');
    const statusEl = pane.querySelector('.idh-q-status');
    const chartEl = pane.querySelector('.idh-q-chart');
    const tblBlock = pane.querySelector('.idh-q-table-block');
    const tblTitle = pane.querySelector('.idh-q-table-title');
    const tblHead = pane.querySelector('.idh-q-table thead');
    const tblBody = pane.querySelector('.idh-q-table tbody');
    const srcEl = pane.querySelector('.idh-q-sources');
    const mdBtn = pane.querySelector('.idh-q-md');
    const texBtn = pane.querySelector('.idh-q-tex');
    const pngBtn = pane.querySelector('.idh-q-png');
    const csvBtn = pane.querySelector('.idh-q-csv');

    let qChart = null;
    function ensureChart() {
      if (!window.echarts) return null;
      const w = chartEl.clientWidth;
      if (w < 40) return null;
      if (!qChart) qChart = window.echarts.init(chartEl, null, { width: w, height: chartEl.clientHeight || 390 });
      return qChart;
    }
    function resizeChart() {
      if (qChart && chartEl.clientWidth > 40) {
        try { qChart.resize({ width: chartEl.clientWidth, height: chartEl.clientHeight }); } catch (e) {}
      }
    }

    function openQuant(initialSub) {
      st.active = true;
      if (initialSub) st.sub = initialSub;
      root.querySelectorAll('.idh-pane-chooser, .idh-pane-compare, .idh-pane-explore').forEach(el => el.classList.add('idh-pane-hidden'));
      pane.classList.remove('idh-pane-hidden');
      injectHeaderTab();
      root.querySelectorAll('.idh-lab-mode-tabs .idh-lab-mode-btn').forEach(b => {
        b.classList.toggle('is-active', b.classList.contains('idh-q-mode-btn'));
      });
      renderAll();
      requestAnimationFrame(() => { resizeChart(); setTimeout(resizeChart, 180); });
    }

    function closeQuant() {
      if (!st.active) return;
      st.active = false;
      pane.classList.add('idh-pane-hidden');
      const qb = root.querySelector('.idh-q-mode-btn');
      if (qb) qb.classList.remove('is-active');
    }

    function injectChooserCard() {
      const grid = root.querySelector('.idh-chooser-grid');
      if (!grid || grid.querySelector('.is-quant')) return;
      const t = T[st.lang];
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
      card.addEventListener('click', () => openQuant());
      grid.appendChild(card);
    }

    function injectHeaderTab() {
      const tabs = root.querySelector('.idh-lab-mode-tabs');
      if (!tabs) return;
      // Only show mode tab when not on chooser (or when quant is active)
      const hasOtherTabs = tabs.querySelectorAll('.idh-lab-mode-btn:not(.idh-q-mode-btn)').length > 0;
      if (!hasOtherTabs && !st.active) return;

      if (!hasOtherTabs && st.active) {
        // User entered Quant directly from Chooser: provide a Back button
        if (!tabs.querySelector('.idh-q-back-btn')) {
          tabs.innerHTML = '';
          const back = document.createElement('button');
          back.type = 'button';
          back.className = 'idh-lab-btn idh-q-back-btn';
          back.textContent = st.lang === 'he' ? 'החלפת מצב →' : '← Switch Mode';
          back.onclick = () => {
            closeQuant();
            const ch = root.querySelector('.idh-pane-chooser');
            if (ch) ch.classList.remove('idh-pane-hidden');
            tabs.innerHTML = `<span class="idh-lab-chooser-heading">${st.lang === 'he' ? 'בחירת סביבת עבודה' : 'Select a Lab Workspace'}</span>`;
          };
          tabs.appendChild(back);
        }
      }

      let btn = tabs.querySelector('.idh-q-mode-btn');
      if (!btn) {
        btn = document.createElement('button');
        btn.type = 'button';
        btn.className = 'idh-lab-mode-btn idh-q-mode-btn';
        btn.addEventListener('click', () => openQuant());
        tabs.appendChild(btn);
      }
      btn.textContent = T[st.lang].tab;
      btn.classList.toggle('is-active', st.active);
    }

    // Listen for clicks on existing Card 06 mode tabs to hide Quant pane
    root.addEventListener('click', e => {
      const btn = e.target.closest('.idh-lab-mode-tabs button');
      if (btn && !btn.classList.contains('idh-q-mode-btn') && !btn.classList.contains('idh-q-back-btn')) {
        closeQuant();
      }
    });

    // Observe language (dir) and Card 06 re-renders of chooser/tabs
    const mo = new MutationObserver(() => {
      const nextLang = root.getAttribute('dir') === 'rtl' ? 'he' : 'en';
      if (nextLang !== st.lang) {
        st.lang = nextLang;
        if (st.active) renderAll();
      }
      injectChooserCard();
      injectHeaderTab();
    });
    mo.observe(root, { attributes: true, attributeFilter: ['dir'], childList: true, subtree: true });

    function getAxisDs(axis) { return (st.cmpCat?.datasets || []).filter(d => d.axis === axis); }
    function getDs(id) { return (st.cmpCat?.datasets || []).find(d => d.id === id) || null; }
    function dsOptionsHTML(axis, selId) {
      const isHe = st.lang === 'he', list = getAxisDs(axis);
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
    function colOptionsHTML(dsId, selCol) {
      const ds = getDs(dsId), isHe = st.lang === 'he';
      if (!ds) return `<option value="">—</option>`;
      return ds.series.map(s => `<option value="${s.col}"${s.col === selCol ? ' selected' : ''}>${esc(isHe ? s.he : s.en)}</option>`).join('');
    }
    function seriesLabel(dsId, col) {
      const ds = getDs(dsId), isHe = st.lang === 'he';
      if (!ds) return '';
      const s = ds.series.find(x => x.col === col);
      return `${isHe ? ds.title_he : ds.title_en}${s ? ' — ' + (isHe ? s.he : s.en) : ''}`;
    }

    async function loadSeriesRows(dsId, col) {
      const ds = getDs(dsId); if (!ds) return [];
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

    function setKPIs(items) {
      kpiEl.innerHTML = items.map(it => `
        <div class="idh-q-kpi">
          <div class="idh-q-kpi-label">${esc(it.label)}</div>
          <div class="idh-q-kpi-val">${esc(it.val)}</div>
          ${it.sub ? `<div class="idh-q-kpi-sub">${esc(it.sub)}</div>` : ''}
        </div>
      `).join('');
    }

    function setTable(title, headers, rows) {
      st.lastTable = { title, headers, rows };
      if (!rows.length) { tblBlock.style.display = 'none'; return; }
      tblBlock.style.display = 'block';
      tblTitle.textContent = title;
      tblHead.innerHTML = `<tr>${headers.map(h => `<th>${esc(h)}</th>`).join('')}</tr>`;
      tblBody.innerHTML = rows.map(r => `<tr>${r.map(c => `<td>${c}</td>`).join('')}</tr>`).join('');
    }

    function clearStage(msg) {
      kpiEl.innerHTML = '';
      eqEl.style.display = 'none';
      chartEl.style.display = 'none';
      tblBlock.style.display = 'none';
      statusEl.textContent = msg;
      statusEl.style.display = 'block';
      srcEl.textContent = '';
    }

    function renderFooterButtons() {
      const b = T[st.lang].btn;
      mdBtn.textContent = b.md; texBtn.textContent = b.tex;
      pngBtn.textContent = b.png; csvBtn.textContent = b.csv;
    }

    function renderSubtabs() {
      const t = T[st.lang];
      subtabsEl.innerHTML = ['ts', 'biv', 'ols', 'cs'].map(k =>
        `<button type="button" class="idh-lab-btn${st.sub === k ? ' is-active' : ''}" data-sub="${k}">${esc(t.subtabs[k])}</button>`
      ).join('');
      subtabsEl.querySelectorAll('button').forEach(b => {
        b.onclick = () => { if (st.sub !== b.dataset.sub) { st.sub = b.dataset.sub; renderAll(); } };
      });
    }

    function renderControls() {
      const t = T[st.lang], L = t.lbl;
      inlineBar.style.display = 'none';
      inlineBar.innerHTML = '';

      const axisField = `
        <div class="idh-q-field">
          <label class="idh-q-label">${esc(L.axis)}</label>
          <select class="idh-lab-select idh-q-axis">
            ${['YEAR', 'MONTH', 'KNESSET', 'CITY'].map(ax => `<option value="${ax}"${st.axis === ax ? ' selected' : ''}>${esc(t.axes[ax])}</option>`).join('')}
          </select>
        </div>
      `;

      if (st.sub === 'ts') {
        controlsEl.innerHTML = `
          ${axisField}
          <div class="idh-q-field"><label class="idh-q-label">${esc(L.dataset)}</label><select class="idh-lab-select idh-q-ts-ds">${dsOptionsHTML(st.axis, st.ts.ds)}</select></div>
          <div class="idh-q-field"><label class="idh-q-label">${esc(L.series)}</label><select class="idh-lab-select idh-q-ts-col">${colOptionsHTML(st.ts.ds, st.ts.col)}</select></div>
          <div class="idh-q-field"><label class="idh-q-label">${esc(L.transform)}</label>
            <select class="idh-lab-select idh-q-ts-tr">${Object.entries(t.transforms).map(([k, v]) => `<option value="${k}"${st.ts.tr === k ? ' selected' : ''}>${esc(v)}</option>`).join('')}</select>
          </div>
        `;
        controlsEl.querySelector('.idh-q-axis').onchange = e => { st.axis = e.target.value; st.ts.ds = ''; renderAll(); };
        controlsEl.querySelector('.idh-q-ts-ds').onchange = e => { st.ts.ds = e.target.value; const d = getDs(st.ts.ds); st.ts.col = d ? d.series[0].col : 1; renderAll(); };
        controlsEl.querySelector('.idh-q-ts-col').onchange = e => { st.ts.col = Number(e.target.value); runCurrent(); };
        controlsEl.querySelector('.idh-q-ts-tr').onchange = e => { st.ts.tr = e.target.value; runCurrent(); };
        return;
      }

      if (st.sub === 'biv') {
        controlsEl.innerHTML = `
          ${axisField}
          <div class="idh-q-field"><label class="idh-q-label">${esc(L.xDs)}</label><select class="idh-lab-select idh-q-bx-ds">${dsOptionsHTML(st.axis, st.biv.dsX)}</select></div>
          <div class="idh-q-field"><label class="idh-q-label">${esc(L.xCol)}</label><select class="idh-lab-select idh-q-bx-col">${colOptionsHTML(st.biv.dsX, st.biv.colX)}</select></div>
          <div class="idh-q-field"><label class="idh-q-label">${esc(L.yDs)}</label><select class="idh-lab-select idh-q-by-ds">${dsOptionsHTML(st.axis, st.biv.dsY)}</select></div>
          <div class="idh-q-field"><label class="idh-q-label">${esc(L.yCol)}</label><select class="idh-lab-select idh-q-by-col">${colOptionsHTML(st.biv.dsY, st.biv.colY)}</select></div>
          <div class="idh-q-field"><label class="idh-q-label">${esc(L.view)}</label>
            <select class="idh-lab-select idh-q-b-view">
              <option value="scatter"${st.biv.view === 'scatter' ? ' selected' : ''}>${esc(t.views.scatter)}</option>
              <option value="lag"${st.biv.view === 'lag' ? ' selected' : ''}>${esc(t.views.lag)}</option>
            </select>
          </div>
        `;
        controlsEl.querySelector('.idh-q-axis').onchange = e => { st.axis = e.target.value; st.biv.dsX = ''; st.biv.dsY = ''; renderAll(); };
        controlsEl.querySelector('.idh-q-bx-ds').onchange = e => { st.biv.dsX = e.target.value; const d = getDs(st.biv.dsX); st.biv.colX = d ? d.series[0].col : 1; renderAll(); };
        controlsEl.querySelector('.idh-q-bx-col').onchange = e => { st.biv.colX = Number(e.target.value); runCurrent(); };
        controlsEl.querySelector('.idh-q-by-ds').onchange = e => { st.biv.dsY = e.target.value; const d = getDs(st.biv.dsY); st.biv.colY = d ? d.series[0].col : 1; renderAll(); };
        controlsEl.querySelector('.idh-q-by-col').onchange = e => { st.biv.colY = Number(e.target.value); runCurrent(); };
        controlsEl.querySelector('.idh-q-b-view').onchange = e => { st.biv.view = e.target.value; runCurrent(); };
        return;
      }

      if (st.sub === 'ols') {
        controlsEl.innerHTML = `
          ${axisField}
          <div class="idh-q-field"><label class="idh-q-label">${esc(L.depDs)}</label><select class="idh-lab-select idh-q-oy-ds">${dsOptionsHTML(st.axis, st.ols.dsY)}</select></div>
          <div class="idh-q-field"><label class="idh-q-label">${esc(L.depCol)}</label><select class="idh-lab-select idh-q-oy-col">${colOptionsHTML(st.ols.dsY, st.ols.colY)}</select></div>
          <div class="idh-q-field"><label class="idh-q-label">${esc(L.view)}</label>
            <select class="idh-lab-select idh-q-o-view">
              <option value="fit"${st.ols.view === 'fit' ? ' selected' : ''}>${esc(t.views.fit)}</option>
              <option value="coef"${st.ols.view === 'coef' ? ' selected' : ''}>${esc(t.views.coef)}</option>
            </select>
          </div>
        `;
        controlsEl.querySelector('.idh-q-axis').onchange = e => { st.axis = e.target.value; st.ols.dsY = ''; st.ols.xs = []; renderAll(); };
        controlsEl.querySelector('.idh-q-oy-ds').onchange = e => { st.ols.dsY = e.target.value; const d = getDs(st.ols.dsY); st.ols.colY = d ? d.series[0].col : 1; renderAll(); };
        controlsEl.querySelector('.idh-q-oy-col').onchange = e => { st.ols.colY = Number(e.target.value); runCurrent(); };
        controlsEl.querySelector('.idh-q-o-view').onchange = e => { st.ols.view = e.target.value; runCurrent(); };

        // Predictors X chip bar
        inlineBar.style.display = 'flex';
        inlineBar.innerHTML = `<span class="idh-lab-presets-label">${esc(L.predictors)}</span>`;
        st.ols.xs.forEach((x, idx) => {
          const chip = document.createElement('button');
          chip.type = 'button'; chip.className = 'idh-q-chip';
          chip.innerHTML = `<span class="idh-lab-dot" style="background:${PALETTE[idx % PALETTE.length]}"></span><span>${esc(seriesLabel(x.ds, x.col))}</span><span>×</span>`;
          chip.onclick = () => { st.ols.xs.splice(idx, 1); renderAll(); };
          inlineBar.appendChild(chip);
        });
        if (st.ols.xs.length < 5) {
          const addSel = document.createElement('select');
          addSel.className = 'idh-lab-select idh-exp-add-select';
          const isHe = st.lang === 'he';
          let opts = `<option value="">${esc(L.addX)}</option>`;
          getAxisDs(st.axis).forEach(d => {
            d.series.forEach(s => {
              const dup = st.ols.xs.some(x => x.ds === d.id && x.col === s.col);
              if (!dup) opts += `<option value="${esc(d.id)}:::${s.col}">${esc(isHe ? d.title_he : d.title_en)} — ${esc(isHe ? s.he : s.en)}</option>`;
            });
          });
          addSel.innerHTML = opts;
          addSel.onchange = () => {
            if (!addSel.value) return;
            const [ds, col] = addSel.value.split(':::');
            st.ols.xs.push({ ds, col: Number(col) });
            renderAll();
          };
          inlineBar.appendChild(addSel);
        }
        return;
      }

      // Cross-Section & Concentration (Explore datasets)
      const isHe = st.lang === 'he';
      const expList = st.expCat?.datasets || [];
      const curDs = expList.find(d => d.id === st.cs.dsId) || null;
      controlsEl.innerHTML = `
        <div class="idh-q-field"><label class="idh-q-label">${esc(L.dataset)}</label>
          <select class="idh-lab-select idh-q-cs-ds">
            <option value="">— ${esc(L.dataset)} —</option>
            ${expList.map(d => `<option value="${esc(d.id)}"${d.id === st.cs.dsId ? ' selected' : ''}>${esc(isHe ? d.title_he : d.title_en)} (${esc(d.span)})</option>`).join('')}
          </select>
        </div>
        <div class="idh-q-field" style="${st.cs.periods.length > 1 ? '' : 'display:none'}"><label class="idh-q-label">${esc(L.period)}</label>
          <select class="idh-lab-select idh-q-cs-per">${st.cs.periods.map((p, i) => `<option value="${i}"${i === st.cs.timeIdx ? ' selected' : ''}>${esc(p)}</option>`).join('')}</select>
        </div>
        <div class="idh-q-field" style="${st.cs.filters.length > 1 ? '' : 'display:none'}"><label class="idh-q-label">${esc(L.filter)}</label>
          <select class="idh-lab-select idh-q-cs-flt">${st.cs.filters.map((f, i) => `<option value="${i}"${i === st.cs.filterIdx ? ' selected' : ''}>${esc(f)}</option>`).join('')}</select>
        </div>
        <div class="idh-q-field" style="${curDs && curDs.value_cols.length > 1 && st.cs.csv ? '' : 'display:none'}"><label class="idh-q-label">${esc(L.metric)}</label>
          <select class="idh-lab-select idh-q-cs-met">${curDs && st.cs.csv ? curDs.value_cols.map((c, i) => `<option value="${i}"${i === st.cs.valIdx ? ' selected' : ''}>${esc(st.cs.csv.headers[c] || '')}</option>`).join('') : ''}</select>
        </div>
        <div class="idh-q-field"><label class="idh-q-label">${esc(L.view)}</label>
          <select class="idh-lab-select idh-q-cs-view">
            <option value="lorenz"${st.cs.view === 'lorenz' ? ' selected' : ''}>${esc(t.views.lorenz)}</option>
            <option value="hist"${st.cs.view === 'hist' ? ' selected' : ''}>${esc(t.views.hist)}</option>
          </select>
        </div>
      `;
      controlsEl.querySelector('.idh-q-cs-ds').onchange = async e => {
        st.cs.dsId = e.target.value; st.cs.timeIdx = 0; st.cs.filterIdx = 0; st.cs.valIdx = 0; st.cs.csv = null;
        await runCurrent();
      };
      controlsEl.querySelector('.idh-q-cs-per').onchange = e => { st.cs.timeIdx = Number(e.target.value); runCurrent(); };
      controlsEl.querySelector('.idh-q-cs-flt').onchange = e => { st.cs.filterIdx = Number(e.target.value); runCurrent(); };
      controlsEl.querySelector('.idh-q-cs-met').onchange = e => { st.cs.valIdx = Number(e.target.value); runCurrent(); };
      controlsEl.querySelector('.idh-q-cs-view').onchange = e => { st.cs.view = e.target.value; runCurrent(); };
    }

    async function runTS() {
      const t = T[st.lang];
      if (!st.ts.ds) return clearStage(t.msg.pick);
      clearStage(t.msg.loading);
      const raw = await loadSeriesRows(st.ts.ds, st.ts.col);
      const rows = M.transformSeries(raw, st.ts.tr, st.axis);
      const d = M.describe(rows);
      if (!d) return clearStage(t.msg.noOverlap);

      const ds = getDs(st.ts.ds);
      const lbl = seriesLabel(st.ts.ds, st.ts.col);
      statusEl.style.display = 'none';
      chartEl.style.display = 'block';
      srcEl.textContent = (st.lang === 'he' ? 'מקור: ' : 'Source: ') + (st.lang === 'he' ? ds.source_he : ds.source_en);

      const trSlope = d.trend && !d.trend.error ? `${d.trend.slope >= 0 ? '+' : ''}${fmt(d.trend.slope, 3)}/per (p=${fmtP(d.trend.pSlope)})` : '—';
      setKPIs([
        { label: 'n', val: String(d.n), sub: `${d.first.label} → ${d.last.label}` },
        { label: st.lang === 'he' ? 'ממוצע / חציון' : 'Mean / Median', val: `${fmt(d.mean)} / ${fmt(d.median)}` },
        { label: st.lang === 'he' ? 'סטיית תקן / IQR' : 'SD / IQR', val: `${fmt(d.sd)} / ${fmt(d.iqr)}` },
        { label: st.lang === 'he' ? 'מינ׳ / מקס׳' : 'Min / Max', val: `${fmt(d.min)} / ${fmt(d.max)}`, sub: `${d.minLabel} | ${d.maxLabel}` },
        { label: st.lang === 'he' ? 'צידוד (Skew)' : 'Skewness', val: fmt(d.skewness, 2), sub: d.outliers.length ? `|Z|≥2: ${d.outliers.length}` : 'No |Z|≥2 outliers' },
        { label: st.lang === 'he' ? 'מגמה ליניארית' : 'Linear Trend', val: trSlope }
      ]);

      const th = getTheme(root), ch = ensureChart();
      if (ch) {
        const trendLine = d.trend && !d.trend.error ? rows.map((_, i) => +(d.trend.intercept + d.trend.slope * i).toFixed(3)) : [];
        ch.setOption({
          backgroundColor: 'transparent', animationDuration: 260,
          tooltip: { trigger: 'axis', confine: true, backgroundColor: th.tipBg, borderColor: th.border, textStyle: { color: th.text, fontSize: 12.5 } },
          legend: { top: 0, textStyle: { color: th.text, fontSize: 12 } },
          grid: { top: 36, left: 16, right: 20, bottom: 32, containLabel: true },
          xAxis: { type: 'category', data: rows.map(r => r.label), axisLabel: { color: th.muted, fontSize: 10.5, rotate: rows.length > 14 ? 35 : 0 } },
          yAxis: { type: 'value', scale: true, axisLabel: { color: th.muted, fontSize: 11 }, splitLine: { lineStyle: { color: th.grid } } },
          series: [
            { name: `${lbl} (${t.transforms[st.ts.tr]})`, type: 'line', showSymbol: rows.length <= 24, lineStyle: { width: 2.4, color: COLOR_A }, itemStyle: { color: COLOR_A }, markLine: { silent: true, symbol: 'none', lineStyle: { type: 'dotted', color: COLOR_C }, data: [{ yAxis: d.mean, name: 'Mean' }] }, data: rows.map(r => +r.val.toFixed(4)) },
            ...(trendLine.length ? [{ name: st.lang === 'he' ? 'מגמה (OLS)' : 'OLS Trend', type: 'line', showSymbol: false, lineStyle: { width: 2, type: 'dashed', color: COLOR_B }, data: trendLine }] : [])
          ]
        }, true);
        resizeChart();
      }

      setTable(
        `${lbl} — ${t.transforms[st.ts.tr]}`,
        [st.lang === 'he' ? 'תקופה' : 'Period', st.lang === 'he' ? 'ערך' : 'Value', 'Z-Score'],
        rows.map(r => [esc(r.label), fmt(r.val, 3), d.sd > 0 ? fmt((r.val - d.mean) / d.sd, 2) : '0.00'])
      );
    }

    async function runBiv() {
      const t = T[st.lang];
      if (!st.biv.dsX || !st.biv.dsY) return clearStage(t.msg.pickPair);
      clearStage(t.msg.loading);
      const [rx, ry] = await Promise.all([loadSeriesRows(st.biv.dsX, st.biv.colX), loadSeriesRows(st.biv.dsY, st.biv.colY)]);
      const mapY = new Map(ry.map(r => [r.key, r.val]));
      const pairs = rx.filter(r => mapY.has(r.key)).map(r => ({ label: r.label, x: r.val, y: mapY.get(r.key) }));
      const res = M.bivariateOLS(pairs);
      if (res.error) return clearStage(t.msg.noOverlap);

      const lblX = seriesLabel(st.biv.dsX, st.biv.colX), lblY = seriesLabel(st.biv.dsY, st.biv.colY);
      statusEl.style.display = 'none'; chartEl.style.display = 'block';
      eqEl.style.display = 'block';
      eqEl.innerHTML = `<strong>OLS:</strong> Y = ${fmt(res.intercept, 3)} ${res.slope >= 0 ? '+' : '−'} ${fmt(Math.abs(res.slope), 4)}·X &nbsp;|&nbsp; 95% CI: [${fmt(res.ciLo, 4)}, ${fmt(res.ciHi, 4)}] &nbsp;|&nbsp; <strong>t</strong> = ${fmt(res.tSlope, 2)}, <strong>p</strong> = ${fmtP(res.pSlope)} <span class="idh-q-sig">${M.sigStars(res.pSlope)}</span>`;

      setKPIs([
        { label: 'n (df)', val: `${res.n} (${res.df})` },
        { label: 'Pearson r', val: `${res.r >= 0 ? '+' : ''}${fmt(res.r, 3)}`, sub: `p = ${fmtP(res.pSlope)} ${M.sigStars(res.pSlope)}` },
        { label: 'Spearman ρ', val: `${res.spearmanRho >= 0 ? '+' : ''}${fmt(res.spearmanRho, 3)}`, sub: `p = ${fmtP(res.pSpear)}` },
        { label: 'R² / Adj R²', val: `${fmt(res.r2, 3)} / ${fmt(res.adjR2, 3)}` },
        { label: 'RMSE', val: fmt(res.rmse, 3) },
        { label: 'Durbin-Watson', val: fmt(res.durbinWatson, 2) }
      ]);

      const th = getTheme(root), ch = ensureChart();
      if (ch) {
        if (st.biv.view === 'lag') {
          const maxLag = Math.min(6, Math.floor(pairs.length / 3));
          const ccf = M.crossCorrelation(pairs, Math.max(2, maxLag));
          ch.setOption({
            backgroundColor: 'transparent', animationDuration: 260,
            tooltip: { trigger: 'axis', confine: true, backgroundColor: th.tipBg, borderColor: th.border, textStyle: { color: th.text } },
            grid: { top: 24, left: 16, right: 20, bottom: 34, containLabel: true },
            xAxis: { type: 'category', data: ccf.map(c => `Lag ${c.lag >= 0 ? '+' : ''}${c.lag}`), axisLabel: { color: th.muted } },
            yAxis: { type: 'value', min: -1, max: 1, axisLabel: { color: th.muted }, splitLine: { lineStyle: { color: th.grid } } },
            series: [{
              type: 'bar', barMaxWidth: 30,
              data: ccf.map(c => ({ value: c.r !== null ? +c.r.toFixed(3) : 0, itemStyle: { color: (c.p !== null && c.p < 0.05) ? COLOR_B : COLOR_A } }))
            }]
          }, true);
        } else {
          ch.setOption({
            backgroundColor: 'transparent', animationDuration: 260,
            tooltip: { trigger: 'item', confine: true, backgroundColor: th.tipBg, borderColor: th.border, textStyle: { color: th.text } },
            grid: { top: 24, left: 16, right: 24, bottom: 42, containLabel: true },
            xAxis: { type: 'value', scale: true, name: lblX, nameLocation: 'middle', nameGap: 28, nameTextStyle: { color: COLOR_A, fontSize: 11.5 }, axisLabel: { color: th.muted }, splitLine: { lineStyle: { color: th.grid } } },
            yAxis: { type: 'value', scale: true, name: lblY, nameTextStyle: { color: COLOR_B, fontSize: 11.5 }, axisLabel: { color: th.muted }, splitLine: { lineStyle: { color: th.grid } } },
            series: [
              { name: 'Observed', type: 'scatter', symbolSize: pairs.length <= 28 ? 10 : 7, itemStyle: { color: COLOR_A, opacity: 0.85 }, data: pairs.map(p => ({ value: [p.x, p.y], name: p.label })) },
              { name: 'OLS Fit', type: 'line', showSymbol: false, silent: true, lineStyle: { color: COLOR_B, width: 2.2 }, data: res.band.map(b => [b.x, +b.yhat.toFixed(4)]) },
              { name: '95% CI Upper', type: 'line', showSymbol: false, silent: true, lineStyle: { color: COLOR_B, width: 1, type: 'dashed', opacity: 0.55 }, data: res.band.map(b => [b.x, +b.hi.toFixed(4)]) },
              { name: '95% CI Lower', type: 'line', showSymbol: false, silent: true, lineStyle: { color: COLOR_B, width: 1, type: 'dashed', opacity: 0.55 }, data: res.band.map(b => [b.x, +b.lo.toFixed(4)]) }
            ]
          }, true);
        }
        resizeChart();
      }

      setTable(
        `OLS: ${lblY} ~ ${lblX}`,
        ['Term', 'Coef (β)', 'Std. Err', 't-stat', 'p-value', '95% CI'],
        [
          ['Intercept', fmt(res.intercept, 4), fmt(res.seIntercept, 4), '—', '—', '—'],
          [esc(lblX), fmt(res.slope, 4), fmt(res.seSlope, 4), fmt(res.tSlope, 2), `${fmtP(res.pSlope)} ${M.sigStars(res.pSlope)}`, `[${fmt(res.ciLo, 3)}, ${fmt(res.ciHi, 3)}]`]
        ]
      );
    }

    async function runOLS() {
      const t = T[st.lang];
      if (!st.ols.dsY || !st.ols.xs.length) return clearStage(t.msg.pickOls);
      clearStage(t.msg.loading);

      const allReq = [loadSeriesRows(st.ols.dsY, st.ols.colY), ...st.ols.xs.map(x => loadSeriesRows(x.ds, x.col))];
      const allData = await Promise.all(allReq);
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
      if (res.error === 'collinear') return clearStage(t.msg.collinear);
      if (res.error) return clearStage(t.msg.noOverlap);

      statusEl.style.display = 'none'; chartEl.style.display = 'block'; eqEl.style.display = 'none';
      setKPIs([
        { label: 'n / k', val: `${res.n} / ${res.k}`, sub: `df = ${res.dfResid}` },
        { label: 'R² / Adj R²', val: `${fmt(res.r2, 3)} / ${fmt(res.adjR2, 3)}` },
        { label: 'F-statistic', val: fmt(res.fStat, 2), sub: `p = ${fmtP(res.fP)} ${M.sigStars(res.fP)}` },
        { label: 'AIC / BIC', val: `${fmt(res.aic, 1)} / ${fmt(res.bic, 1)}` },
        { label: 'Durbin-Watson', val: fmt(res.durbinWatson, 2) }
      ]);

      const xLabels = st.ols.xs.map(x => seriesLabel(x.ds, x.col));
      const th = getTheme(root), ch = ensureChart();
      if (ch) {
        if (st.ols.view === 'coef') {
          const preds = res.coefs.slice(1);
          ch.setOption({
            backgroundColor: 'transparent', animationDuration: 260,
            tooltip: { trigger: 'axis', confine: true, backgroundColor: th.tipBg, borderColor: th.border, textStyle: { color: th.text } },
            grid: { top: 20, left: 160, right: 32, bottom: 28, containLabel: false },
            xAxis: { type: 'value', name: 'Std. β', axisLabel: { color: th.muted }, splitLine: { lineStyle: { color: th.grid } } },
            yAxis: { type: 'category', data: xLabels, axisLabel: { color: th.text, width: 145, overflow: 'truncate' } },
            series: [{ type: 'bar', barMaxWidth: 24, data: preds.map(c => ({ value: +(c.stdBeta || 0).toFixed(3), itemStyle: { color: (c.stdBeta || 0) >= 0 ? COLOR_A : COLOR_B } })) }]
          }, true);
        } else {
          ch.setOption({
            backgroundColor: 'transparent', animationDuration: 260,
            tooltip: { trigger: 'axis', confine: true, backgroundColor: th.tipBg, borderColor: th.border, textStyle: { color: th.text } },
            legend: { top: 0, textStyle: { color: th.text } },
            grid: { top: 36, left: 16, right: 20, bottom: 32, containLabel: true },
            xAxis: { type: 'category', data: res.fitted.map(f => f.label), axisLabel: { color: th.muted, rotate: res.fitted.length > 14 ? 35 : 0 } },
            yAxis: { type: 'value', scale: true, axisLabel: { color: th.muted }, splitLine: { lineStyle: { color: th.grid } } },
            series: [
              { name: 'Actual Y', type: 'line', lineStyle: { width: 2.4, color: COLOR_A }, itemStyle: { color: COLOR_A }, data: res.fitted.map(f => +f.y.toFixed(3)) },
              { name: 'Fitted Ŷ', type: 'line', lineStyle: { width: 2.2, type: 'dashed', color: COLOR_B }, itemStyle: { color: COLOR_B }, data: res.fitted.map(f => +f.yhat.toFixed(3)) }
            ]
          }, true);
        }
        resizeChart();
      }

      setTable(
        `Multiple OLS: ${seriesLabel(st.ols.dsY, st.ols.colY)}`,
        ['Variable', 'Coef (β)', 'Std. Err', 'Std. β', 't-stat', 'p-value', 'VIF'],
        res.coefs.map((c, idx) => {
          const name = idx === 0 ? 'Intercept' : esc(xLabels[idx - 1]);
          const vifTxt = c.vif === null ? '—' : (c.vif > 5 ? `<span class="idh-q-warn">${fmt(c.vif, 2)}</span>` : fmt(c.vif, 2));
          return [name, fmt(c.beta, 4), fmt(c.se, 4), fmt(c.stdBeta, 3), fmt(c.t, 2), `${fmtP(c.p)} <span class="idh-q-sig">${M.sigStars(c.p)}</span>`, vifTxt];
        })
      );
    }

    async function runCS() {
      const t = T[st.lang];
      const ds = (st.expCat?.datasets || []).find(d => d.id === st.cs.dsId);
      if (!ds) return clearStage(t.msg.pickCs);

      if (!st.cs.csv) {
        clearStage(t.msg.loading);
        st.cs.csv = await fetchCSV(st.lang === 'he' ? ds.he_url : ds.en_url);
        const pSet = new Set(), fSet = new Set();
        st.cs.periods = []; st.cs.filters = [];
        for (const r of st.cs.csv.rows) {
          const p = r[ds.time_col]?.trim(); if (p && !pSet.has(p)) { pSet.add(p); st.cs.periods.push(p); }
          if (ds.filter_col !== null && ds.filter_col !== undefined) {
            const f = r[ds.filter_col]?.trim(); if (f && !fSet.has(f)) { fSet.add(f); st.cs.filters.push(f); }
          }
        }
        renderControls();
      }

      const activeP = st.cs.periods[st.cs.timeIdx], activeF = st.cs.filters[st.cs.filterIdx];
      const vCol = ds.value_cols[st.cs.valIdx];
      const items = [];
      for (const r of st.cs.csv.rows) {
        if (activeP && r[ds.time_col]?.trim() !== activeP) continue;
        if (ds.filter_col !== null && ds.filter_col !== undefined && activeF && r[ds.filter_col]?.trim() !== activeF) continue;
        const name = r[ds.category_col]?.trim(), val = toNum(r[vCol]);
        if (name && val !== null) items.push({ name, val });
      }
      const cs = M.analyzeCrossSection(items);
      if (!cs) return clearStage(t.msg.noOverlap);

      statusEl.style.display = 'none'; chartEl.style.display = 'block'; eqEl.style.display = 'none';
      srcEl.textContent = (st.lang === 'he' ? 'מקור: ' : 'Source: ') + (st.lang === 'he' ? ds.source_he : ds.source_en);

      setKPIs([
        { label: 'n', val: String(cs.n) },
        { label: 'Mean / Median', val: `${fmt(cs.desc.mean)} / ${fmt(cs.desc.median)}` },
        { label: 'Gini', val: fmt(cs.gini, 3) },
        { label: 'HHI (0–10,000)', val: fmt(cs.hhi10k, 0), sub: cs.effectiveN ? `Eff. N = ${fmt(cs.effectiveN, 2)}` : '' },
        { label: 'Top-3 / Top-5', val: cs.cr3 !== null ? `${fmt(cs.cr3, 1)}% / ${fmt(cs.cr5, 1)}%` : '—' },
        { label: '80% Share Count', val: cs.pareto80 !== null ? `${cs.pareto80} of ${cs.n}` : '—' }
      ]);

      const th = getTheme(root), ch = ensureChart();
      if (ch) {
        if (st.cs.view === 'hist' || !cs.lorenz.length) {
          ch.setOption({
            backgroundColor: 'transparent', animationDuration: 260,
            tooltip: { trigger: 'axis', confine: true, backgroundColor: th.tipBg, borderColor: th.border, textStyle: { color: th.text } },
            grid: { top: 24, left: 16, right: 20, bottom: 42, containLabel: true },
            xAxis: { type: 'category', data: cs.histogram.map(b => `${fmt(b.lo, 1)}–${fmt(b.hi, 1)}`), axisLabel: { color: th.muted, fontSize: 10, rotate: 30 } },
            yAxis: { type: 'value', axisLabel: { color: th.muted }, splitLine: { lineStyle: { color: th.grid } } },
            series: [{ name: 'Count', type: 'bar', itemStyle: { color: COLOR_A, borderRadius: [3, 3, 0, 0] }, data: cs.histogram.map(b => b.count) }]
          }, true);
        } else {
          ch.setOption({
            backgroundColor: 'transparent', animationDuration: 260,
            tooltip: { trigger: 'axis', confine: true, backgroundColor: th.tipBg, borderColor: th.border, textStyle: { color: th.text } },
            legend: { top: 0, textStyle: { color: th.text } },
            grid: { top: 36, left: 16, right: 24, bottom: 38, containLabel: true },
            xAxis: { type: 'value', min: 0, max: 100, name: 'Cumulative Entities (%)', nameLocation: 'middle', nameGap: 24, axisLabel: { color: th.muted }, splitLine: { lineStyle: { color: th.grid } } },
            yAxis: { type: 'value', min: 0, max: 100, name: 'Cumulative Share (%)', axisLabel: { color: th.muted }, splitLine: { lineStyle: { color: th.grid } } },
            series: [
              { name: 'Equality Line', type: 'line', showSymbol: false, lineStyle: { type: 'dashed', color: th.muted, width: 1.5 }, data: [[0, 0], [100, 100]] },
              { name: `Lorenz (Gini = ${fmt(cs.gini, 3)})`, type: 'line', showSymbol: false, lineStyle: { color: COLOR_B, width: 2.5 }, areaStyle: { color: 'rgba(122,28,46,0.12)' }, data: cs.lorenz.map(p => [+p.popPct.toFixed(2), +p.valPct.toFixed(2)]) }
            ]
          }, true);
        }
        resizeChart();
      }

      setTable(
        `${st.lang === 'he' ? ds.title_he : ds.title_en} (${activeP || ''})`,
        ['#', st.cs.csv.headers[ds.category_col] || 'Entity', st.cs.csv.headers[vCol] || 'Value', 'Share %', 'Cum %', 'Z-Score'],
        cs.ranked.slice(0, 50).map(r => [r.rank, esc(r.name), fmt(r.val, 2), r.sharePct !== null ? fmt(r.sharePct, 2) + '%' : '—', r.cumPct !== null ? fmt(r.cumPct, 1) + '%' : '—', fmt(r.z, 2)])
      );
    }

    async function runCurrent() {
      try {
        if (st.sub === 'ts') await runTS();
        else if (st.sub === 'biv') await runBiv();
        else if (st.sub === 'ols') await runOLS();
        else await runCS();
      } catch (e) { clearStage('Unable to load dataset for quantitative analysis.'); }
    }

    function renderAll() {
      renderSubtabs();
      renderControls();
      renderFooterButtons();
      runCurrent();
    }

    // Export handlers
    pngBtn.onclick = () => exportPngMobileSafe(qChart, `israel-data-quant-${st.sub}-${st.lang}.png`, root, st.lang);
    csvBtn.onclick = () => {
      if (!st.lastTable.rows.length) return;
      const strip = s => String(s).replace(/<[^>]+>/g, '');
      downloadCSV(st.lastTable.headers, st.lastTable.rows.map(r => r.map(strip)), `israel-data-quant-${st.sub}-${st.lang}.csv`);
    };
    mdBtn.onclick = () => {
      if (!st.lastTable.rows.length) return;
      const strip = s => String(s).replace(/<[^>]+>/g, '');
      navigator.clipboard?.writeText(toMarkdownTable(st.lastTable.headers, st.lastTable.rows.map(r => r.map(strip)))).then(() => {
        mdBtn.textContent = T[st.lang].btn.copied;
        setTimeout(() => { mdBtn.textContent = T[st.lang].btn.md; }, 1500);
      });
    };
    texBtn.onclick = () => {
      if (!st.lastTable.rows.length) return;
      const strip = s => String(s).replace(/<[^>]+>/g, '');
      navigator.clipboard?.writeText(toLatexTable(st.lastTable.headers, st.lastTable.rows.map(r => r.map(strip)), st.lastTable.title)).then(() => {
        texBtn.textContent = T[st.lang].btn.copied;
        setTimeout(() => { texBtn.textContent = T[st.lang].btn.tex; }, 1500);
      });
    };

    if (window.ResizeObserver) new ResizeObserver(() => { if (st.active) resizeChart(); }).observe(root);

    Promise.all([
      fetch(catalogUrl).then(r => r.json()),
      fetch(exploreUrl).then(r => r.ok ? r.json() : null).catch(() => null)
    ]).then(([cCat, eCat]) => {
      st.cmpCat = cCat;
      st.expCat = eCat;
      injectChooserCard();
      injectHeaderTab();
      const qp = new URLSearchParams(window.location.search).get('quant');
      if (qp && ['ts', 'biv', 'ols', 'cs'].includes(qp)) openQuant(qp);
    });
  }

  function boot() {
    document.querySelectorAll('.idh-lab').forEach(attachQuant);
  }
  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', boot);
  else boot();
})();
