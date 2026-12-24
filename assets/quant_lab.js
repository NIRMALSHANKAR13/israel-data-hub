/* Israel Data Hub: Quantitative Studio Companion UI (v2.5.0 — 2-Step Guided Starter Dropdowns + Cross-Module Nav, Reset, Cascading Selectors & Standard KPIs) */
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
      back: '← Switch Mode',
      reset: 'Reset',
      navCompare: 'Compare Indicators',
      navExplore: 'Explore & Slice',
      navQuant: 'Quantitative Studio',
      guide: '? Guide & Glossary',
      guideTitle: 'Quantitative Studio Guide & Metric Dictionary',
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
        axis: 'Axis', topic: 'Topic', dataset: 'Dataset', series: 'Indicator', transform: 'Transform',
        xGroup: 'Predictor Variable (X)', yGroup: 'Outcome Variable (Y)', depGroup: 'Dependent Variable (Y)',
        xDs: 'X Dataset', xCol: 'X Indicator', yDs: 'Y Dataset', yCol: 'Y Indicator',
        depDs: 'Y Dataset', depCol: 'Y Indicator', addX: 'Add Predictor X (max 5):',
        pickTopic: '— Select Topic —', pickDs: '— Select Dataset —', pickInd: '— Select Indicator —',
        predictors: 'Predictors (X):', view: 'Chart View', period: 'Period', filter: 'Category / Flow', metric: 'Metric'
      },
      views: {
        scatter: 'Scatter + 95% CI', lag: 'Lag Correlation (CCF)',
        fit: 'Actual vs. Fitted', coef: 'Std. Beta Plot', resid: 'Residuals vs. Fitted',
        lorenz: 'Lorenz Curve', hist: 'Frequency Histogram'
      },
      presetsLabel: 'Not sure where to start?',
      guidedPickTheme: '— 1. Choose a Theme —',
      guidedPickItem: n => `— 2. Pick an Analysis (${n}) —`,
      guidedFeatured: '★ Featured Analyses',
      guidedConcentration: 'Concentration & Inequality (Gini & HHI)',
      guidedSpatial: 'Major Cities & Knesset Econometrics',
      btn: { cite: 'Cite', link: 'Copy Link', copy: 'Copy', png: 'PNG', csv: 'Download CSV', md: 'Copy Markdown', tex: 'Copy LaTeX', copied: 'Copied!', close: 'Close', pngHint: 'Long-press or tap image to save on mobile', citeTitle: 'Cite This Analysis' },
      msg: {
        pick: 'Select a dataset and indicator above—or pick a Theme under "Not sure where to start?"—to run quantitative diagnostics.',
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
      back: 'החלפת מצב →',
      reset: 'איפוס',
      navCompare: 'השוואת מדדים',
      navExplore: 'חקירה ופילוח',
      navQuant: 'ניתוח כמותי',
      guide: '? מדריך ומילון מונחים',
      guideTitle: 'מדריך הסטודיו הכמותי ומילון מדדים',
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
        axis: 'ציר', topic: 'נושא', dataset: 'מערך נתונים', series: 'מדד', transform: 'טרנספורמציה',
        xGroup: 'משתנה מסביר (X)', yGroup: 'משתנה מוסבר (Y)', depGroup: 'משתנה תלוי (Y)',
        xDs: 'מערך X', xCol: 'מדד X', yDs: 'מערך Y', yCol: 'מדד Y',
        depDs: 'מערך Y', depCol: 'מדד Y', addX: 'הוספת משתנה מסביר X (עד 5):',
        pickTopic: '— בחרו נושא —', pickDs: '— בחרו מערך נתונים —', pickInd: '— בחרו מדד —',
        predictors: 'משתנים מסבירים (X):', view: 'תצוגת גרף', period: 'תקופה', filter: 'קטגוריה / זרם', metric: 'מדד'
      },
      views: {
        scatter: 'פיזור + רווח סמך 95%', lag: 'מתאם פיגור (CCF)',
        fit: 'בפועל מול חזוי', coef: 'מקדמי בטא מתוקננים', resid: 'שאריות מול חזוי',
        lorenz: 'עקומת לורנץ', hist: 'היסטוגרמת שכיחויות'
      },
      presetsLabel: 'לא יודעים מאיפה להתחיל?',
      guidedPickTheme: '— 1. בחרו נושא —',
      guidedPickItem: n => `— 2. בחרו ניתוח (${n}) —`,
      guidedFeatured: '★ ניתוחים מובילים',
      guidedConcentration: 'ריכוזיות ואי-שוויון (ג׳יני ו-HHI)',
      guidedSpatial: 'אקונומטריקה של ערים וכנסות',
      btn: { cite: 'ציטוט', link: 'העתק קישור', copy: 'העתק', png: 'PNG', csv: 'הורדת CSV', md: 'העתק Markdown', tex: 'העתק LaTeX', copied: 'הועתק!', close: 'סגור', pngHint: 'לחיצה ארוכה על התמונה לשמירה בנייד', citeTitle: 'ציטוט הניתוח' },
      msg: {
        pick: 'בחרו מערך נתונים ומדד למעלה — או בחרו נושא תחת "לא יודעים מאיפה להתחיל?" — להצגת ניתוח כמותי.',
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
      .idh-pane-quant .idh-q-modebar { display: flex; flex-wrap: wrap; align-items: center; gap: 8px; padding-bottom: 14px; margin-bottom: 16px; border-bottom: 1px solid var(--idh-border, rgba(128,128,128,0.22)); }
      .idh-pane-quant .idh-q-modebar .idh-q-mode-pill.is-active { background: var(--idh-accent, #7A1C2E) !important; color: #fff !important; border-color: var(--idh-accent, #7A1C2E) !important; }
      .idh-pane-quant .idh-q-subtabs { display: flex; flex-wrap: wrap; align-items: center; gap: 8px; padding-bottom: 14px; margin-bottom: 16px; }
      .idh-pane-quant .idh-q-presets { display: flex; flex-wrap: wrap; align-items: center; gap: 8px 10px; padding: 10px 14px; margin-bottom: 16px; border: 1px solid var(--idh-border, rgba(128,128,128,0.25)); border-inline-start: 3px solid var(--idh-accent, #7A1C2E); border-radius: 8px; background: var(--idh-surface-alt, rgba(127,127,127,0.06)); }
      .idh-pane-quant .idh-q-preset-label { flex: 0 0 auto; white-space: nowrap; font-size: 12.5px; font-weight: 700; color: var(--idh-text, inherit); margin-inline-end: 2px; }
      .idh-pane-quant .idh-q-guided-arrow { flex: 0 0 auto; font-size: 13px; font-weight: 700; color: var(--idh-muted, #64748b); }
      .idh-pane-quant .idh-q-guided-sel { width: auto !important; min-width: 195px; flex: 1 1 215px; max-width: 320px; }
      .idh-pane-quant .idh-q-guided-sel.is-combo { flex: 1.45 1 255px; max-width: 480px; }
      .idh-pane-quant .idh-q-actions-end { margin-inline-start: auto; display: flex; flex-wrap: wrap; gap: 8px; align-items: center; }
      .idh-pane-quant .idh-q-back-pill, .idh-pane-quant .idh-q-guide-btn, .idh-pane-quant .idh-q-reset-btn { white-space: nowrap; }
      .idh-pane-quant .idh-q-controls { display: flex !important; flex-direction: column; gap: 14px; padding: 18px 20px !important; margin-bottom: 18px !important; border-radius: 10px; }
      .idh-pane-quant .idh-q-row { display: grid; grid-template-columns: repeat(auto-fit, minmax(200px, 1fr)); gap: 14px; }
      .idh-pane-quant .idh-q-group { padding: 13px 15px; border-radius: 8px; border: 1px solid var(--idh-border, rgba(128,128,128,0.22)); border-inline-start: 3px solid var(--idh-navy, #1F3A52); background: var(--idh-surface, transparent); }
      .idh-pane-quant .idh-q-group.is-y { border-inline-start-color: var(--idh-accent, #7A1C2E); }
      .idh-pane-quant .idh-q-group-title { font-size: 11px; font-weight: 700; text-transform: uppercase; letter-spacing: 0.04em; color: var(--idh-muted, #64748b); margin-bottom: 10px; }
      .idh-pane-quant .idh-q-inline-bar { flex-direction: column; align-items: stretch !important; gap: 12px !important; padding: 14px 16px !important; margin-bottom: 18px !important; border-radius: 10px; }
      .idh-pane-quant .idh-q-chips-row { display: flex; flex-wrap: wrap; align-items: center; gap: 8px; }
      .idh-pane-quant .idh-q-add-row { display: grid; grid-template-columns: repeat(auto-fit, minmax(190px, 1fr)); gap: 12px; align-items: end; padding-top: 10px; border-top: 1px dashed var(--idh-border, rgba(128,128,128,0.25)); }
      .idh-pane-quant .idh-q-kpi-grid { gap: 12px !important; margin-bottom: 20px !important; grid-template-columns: repeat(auto-fit, minmax(150px, 1fr)) !important; }
      .idh-pane-quant .idh-q-kpi { overflow: visible; padding: 13px 15px !important; border-radius: 9px !important; }
      .idh-pane-quant .idh-q-kpi-label { text-transform: none !important; letter-spacing: 0.01em; white-space: normal !important; overflow: visible !important; line-height: 1.3; display: flex; align-items: flex-start; justify-content: space-between; gap: 6px; margin-bottom: 6px !important; }
      .idh-pane-quant .idh-q-kpi-val { font-size: 17px !important; }
      .idh-pane-quant .idh-q-kpi-sub { margin-top: 4px !important; }
      .idh-pane-quant .idh-q-kpi-label > span:first-child { min-width: 0; }
      .idh-pane-quant .idh-q-kpi-tip { display: inline-flex; align-items: center; justify-content: center; width: 15px; height: 15px; border-radius: 50%; border: 1px solid currentColor; font-size: 10px; line-height: 1; opacity: 0.55; cursor: help; flex-shrink: 0; }
      .idh-pane-quant .idh-q-kpi-tip { padding: 0; background: transparent !important; color: inherit !important; transition: opacity 0.12s ease, border-color 0.12s ease, background-color 0.12s ease; }
      .idh-pane-quant .idh-q-kpi-tip:hover, .idh-pane-quant .idh-q-kpi-tip:focus-visible { opacity: 1; border-color: var(--idh-accent, #7A1C2E); background: rgba(122, 28, 46, 0.08) !important; outline: none; }
      .idh-q-tooltip { position: fixed; z-index: 100000; max-width: 270px; padding: 8px 11px; border-radius: 7px; background: #1e293b; color: #f8fafc; font-size: 12px; line-height: 1.45; font-weight: 400; box-shadow: 0 10px 26px rgba(15, 23, 42, 0.28); border: 1px solid rgba(255, 255, 255, 0.12); pointer-events: none; opacity: 0; transform: translateY(3px); transition: opacity 0.08s ease, transform 0.08s ease; }
      .idh-q-tooltip.is-visible { opacity: 1; transform: translateY(0); }
      .idh-pane-quant .idh-q-equation { padding: 13px 16px !important; margin-bottom: 20px !important; border-radius: 8px !important; }
      .idh-q-guide-card { max-width: 760px; max-height: 84vh; overflow-y: auto; }
      .idh-q-guide-sec { margin-bottom: 16px; }
      .idh-q-guide-sec h4 { margin: 0 0 8px 0; font-size: 13px; text-transform: uppercase; letter-spacing: 0.04em; opacity: 0.78; }
      .idh-q-guide-tool { padding: 11px 13px; border-radius: 8px; border: 1px solid rgba(128,128,128,0.24); margin-bottom: 8px; font-size: 13px; line-height: 1.5; }
      .idh-q-guide-tool.is-current { border-inline-start: 3px solid #7A1C2E; }
      .idh-q-guide-tool strong { display: block; margin-bottom: 3px; font-size: 13.5px; }
      .idh-q-guide-grid { display: grid; grid-template-columns: repeat(auto-fit, minmax(290px, 1fr)); gap: 9px; }
      .idh-q-gloss-item { padding: 9px 11px; border-radius: 7px; border: 1px solid rgba(128,128,128,0.2); font-size: 12.5px; line-height: 1.46; }
      .idh-q-gloss-item b { display: block; margin-bottom: 2px; font-size: 12.8px; }
      .idh-q-gloss-rule { display: block; margin-top: 4px; opacity: 0.82; font-size: 11.8px; }
      .idh-pane-quant .idh-q-chart { width: 100%; height: 410px; margin: 6px 0 22px; display: none; }
      .idh-pane-quant .idh-q-chart.is-ready { display: block; }
      .idh-pane-quant .idh-q-table-block { margin: 18px 0 20px !important; }
      .idh-pane-quant .idh-q-table-title { margin-bottom: 10px !important; }
      .idh-pane-quant .idh-lab-footer { margin-top: 16px; padding-top: 14px; gap: 10px; }
      .idh-pane-quant .idh-lab-footer.is-empty { display: none; }
      .idh-q-cite-modal { position: fixed; inset: 0; z-index: 99999; background: rgba(15,23,32,0.55); display: flex; align-items: center; justify-content: center; padding: 16px; }
      .idh-q-cite-card { width: 100%; max-width: 640px; border-radius: 10px; padding: 18px 20px; box-shadow: 0 18px 48px rgba(0,0,0,0.28); border: 1px solid rgba(128,128,128,0.25); }
      .idh-q-cite-head { display: flex; align-items: center; justify-content: space-between; gap: 12px; margin-bottom: 14px; font-weight: 600; font-size: 15px; }
      .idh-q-cite-item { margin-bottom: 12px; }
      .idh-q-cite-item:last-child { margin-bottom: 0; }
      .idh-q-cite-bar { display: flex; align-items: center; justify-content: space-between; margin-bottom: 5px; font-size: 12px; font-weight: 600; opacity: 0.82; }
      .idh-q-cite-pre { margin: 0; padding: 10px 12px; border-radius: 6px; font-size: 12.5px; line-height: 1.48; white-space: pre-wrap; word-break: break-word; border: 1px solid rgba(128,128,128,0.22); font-family: ui-monospace, SFMono-Regular, Menlo, monospace; }
      @media (max-width: 780px) {
        .idh-pane-quant .idh-q-presets { flex-direction: column; align-items: stretch; gap: 7px; padding: 10px 12px; }
        .idh-pane-quant .idh-q-guided-arrow { display: none; }
        .idh-pane-quant .idh-q-guided-sel, .idh-pane-quant .idh-q-guided-sel.is-combo { width: 100% !important; min-width: 0; max-width: 100%; flex: 1 1 100%; }
        .idh-pane-quant .idh-q-controls { padding: 14px !important; }
        .idh-pane-quant .idh-q-row, .idh-pane-quant .idh-q-add-row { grid-template-columns: minmax(0, 1fr) !important; }
        .idh-pane-quant .idh-q-kpi-grid { grid-template-columns: repeat(2, minmax(0, 1fr)) !important; }
        .idh-pane-quant .idh-q-actions-end { margin-inline-start: 0; }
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
    const year = 2026; // year of the current release (CITATION.cff), not the year of the visit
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

  function buildGuidedThemes(st) {
    const t = T[st.lang], isHe = st.lang === 'he';
    const themes = [];
    const yr = (st.cmpCat?.datasets || []).filter(d => d.axis === 'YEAR' && d.series && d.series.length);
    const findYr = (re, excludeIds = []) => yr.find(d => !excludeIds.includes(d.id) && re.test(`${d.id} ${d.title_en || ''}`));
    const firstCol = (d, re) => {
      if (!d?.series?.length) return 1;
      if (re) {
        const hit = d.series.find(s => re.test(`${s.en || ''} ${s.he || ''}`));
        if (hit) return hit.col;
      }
      return d.series[0].col;
    };
    const dsTitle = d => (isHe ? (d.title_he || d.title_en) : (d.title_en || d.title_he));
    const serLabel = (d, col) => {
      const s = (d.series || []).find(x => x.col === col) || d.series?.[0];
      return s ? (isHe ? (s.he || s.en) : (s.en || s.he)) : '';
    };

    // 1. Featured Analyses (smart defaults + curated catalog presets as OLS)
    const featured = [];
    const aliyah = findYr(/aliyah|immigra/i);
    const fiscal = findYr(/fiscal|deficit|budget|debt/i, aliyah ? [aliyah.id] : []);
    const inflation = findYr(/inflation|cpi|consumer price/i, [aliyah?.id, fiscal?.id].filter(Boolean));
    const gdp = findYr(/gdp|growth|product/i, [aliyah?.id, fiscal?.id, inflation?.id].filter(Boolean));
    const labor = findYr(/unemploy|labor|labour|wage|housing/i, [aliyah?.id, fiscal?.id, inflation?.id, gdp?.id].filter(Boolean));

    if (aliyah) {
      featured.push({
        id: 'feat_aliyah_ts',
        label: isHe ? '[סדרה עתית] מגמת עלייה ואבחון חריגים' : '[Time-Series] Aliyah Trend & Diagnostics',
        apply: () => { st.sub = 'ts'; st.axis = 'YEAR'; st.ts = { dom: aliyah.domain || '', ds: aliyah.id, col: firstCol(aliyah), tr: 'raw' }; }
      });
    }
    if (fiscal && (inflation || gdp)) {
      const yDs = inflation || gdp;
      featured.push({
        id: 'feat_fiscal_biv',
        label: isHe
          ? (inflation ? '[רגרסיית OLS] מאזן פיסקלי מול אינפלציה' : '[רגרסיית OLS] מאזן פיסקלי מול תמ״ג')
          : (inflation ? '[Bivariate OLS] Fiscal Balance vs. Inflation' : '[Bivariate OLS] Fiscal Balance vs. GDP'),
        apply: () => { st.sub = 'biv'; st.axis = 'YEAR'; st.biv = { domX: fiscal.domain || '', dsX: fiscal.id, colX: firstCol(fiscal, /balance|deficit/i), domY: yDs.domain || '', dsY: yDs.id, colY: firstCol(yDs), view: 'scatter' }; }
      });
    }
    if (aliyah && (labor || gdp || inflation)) {
      const yDs = labor || gdp || inflation;
      featured.push({
        id: 'feat_aliyah_ccf',
        label: isHe ? '[מתאם פיגור CCF] השפעת עלייה בפיגור זמן' : '[Lag CCF] Aliyah Lead/Lag Cross-Correlation',
        apply: () => { st.sub = 'biv'; st.axis = 'YEAR'; st.biv = { domX: aliyah.domain || '', dsX: aliyah.id, colX: firstCol(aliyah), domY: yDs.domain || '', dsY: yDs.id, colY: firstCol(yDs), view: 'lag' }; }
      });
    }
    const olsPool = [gdp, fiscal, inflation, labor, aliyah].filter(Boolean);
    if (olsPool.length >= 3) {
      const dep = olsPool[0], preds = olsPool.slice(1, 4);
      featured.push({
        id: 'feat_macro_ols',
        label: isHe ? '[רגרסיה מרובה VIF] מודל מאקרו-כלכלי משולב' : '[Multiple OLS & VIF] Multi-Factor Macro Regression',
        apply: () => { st.sub = 'ols'; st.axis = 'YEAR'; st.ols = { domY: dep.domain || '', dsY: dep.id, colY: firstCol(dep), addDom: '', addDs: '', xs: preds.map(d => ({ ds: d.id, col: firstCol(d) })), view: 'fit' }; }
      });
    }
    const expList = st.expCat?.datasets || [];
    const csDs = expList.find(d => /localit|municipal|cit|trade|knesset|election|sector/i.test(`${d.id} ${d.title_en || ''}`)) || expList[0];
    if (csDs) {
      featured.push({
        id: 'feat_cs_gini',
        label: isHe ? '[ריכוזיות ג׳יני ו-HHI] עקומת לורנץ ונתח מובילים' : '[Gini & HHI] Cross-Sectional Concentration & Lorenz Curve',
        apply: () => { st.sub = 'cs'; st.cs = { dsId: csDs.id, timeIdx: 0, filterIdx: 0, valIdx: 0, view: 'lorenz', csv: null, csvLang: null, periods: [], filters: [] }; }
      });
    }
    // Add curated catalog presets as Bivariate OLS tests
    const catPresets = (st.cmpCat?.presets || []).filter(p => getDs(st, p.dsA) && getDs(st, p.dsB));
    catPresets.forEach((p, idx) => {
      if (featured.length >= 12) return;
      featured.push({
        id: `feat_cat_${idx}`,
        label: `${isHe ? '[OLS] ' + p.he : '[OLS] ' + p.en} (${t.axes[p.axis] || p.axis})`,
        apply: () => {
          const dA = getDs(st, p.dsA), dB = getDs(st, p.dsB);
          st.sub = 'biv'; st.axis = p.axis;
          st.biv = { domX: dA?.domain || '', dsX: p.dsA, colX: p.colA, domY: dB?.domain || '', dsY: p.dsB, colY: p.colB, view: 'scatter' };
        }
      });
    });
    if (featured.length) themes.push({ id: '__featured__', label: t.guidedFeatured, items: featured });

    // 2. One broad theme per catalog domain (Time-Series + Bivariate OLS + Multiple OLS)
    const domMap = st.cmpCat?.domains || {};
    Object.keys(domMap).forEach(domKey => {
      const domLabel = isHe ? (domMap[domKey].he || domKey) : (domMap[domKey].en || domKey);
      const domDs = (st.cmpCat?.datasets || []).filter(d => d.domain === domKey && d.series?.length);
      if (!domDs.length) return;
      const items = [];
      const seenPairs = new Set();

      // A. Top Time-Series Diagnostics (up to 3 datasets in this domain)
      domDs.slice(0, 3).forEach((d, idx) => {
        const col = firstCol(d);
        items.push({
          id: `dom_${domKey}_ts_${idx}`,
          label: `${isHe ? '[סדרה עתית] ' : '[Time-Series] '}${dsTitle(d)} (${t.axes[d.axis] || d.axis})`,
          apply: () => { st.sub = 'ts'; st.axis = d.axis; st.ts = { dom: domKey, ds: d.id, col, tr: 'raw' }; }
        });
      });

      // B. Curated presets linked to this domain -> Bivariate OLS
      catPresets.forEach((p, idx) => {
        const dA = getDs(st, p.dsA), dB = getDs(st, p.dsB);
        if (dA?.domain === domKey || dB?.domain === domKey) {
          const pk = `${p.axis}|${p.dsA}:${p.colA}|${p.dsB}:${p.colB}`;
          if (!seenPairs.has(pk) && items.length < 10) {
            seenPairs.add(pk);
            items.push({
              id: `dom_${domKey}_p_${idx}`,
              label: `★ ${isHe ? '[OLS] ' + p.he : '[OLS] ' + p.en}`,
              apply: () => {
                st.sub = 'biv'; st.axis = p.axis;
                st.biv = { domX: dA?.domain || '', dsX: p.dsA, colX: p.colA, domY: dB?.domain || '', dsY: p.dsB, colY: p.colB, view: 'scatter' };
              }
            });
          }
        }
      });

      // C. Auto-paired same-axis Bivariate OLS + Multiple OLS inside this domain
      const byAxis = {};
      domDs.forEach(d => { (byAxis[d.axis] = byAxis[d.axis] || []).push(d); });
      ['YEAR', 'MONTH', 'CITY', 'KNESSET'].forEach(ax => {
        const list = byAxis[ax] || [];
        for (let i = 0; i < list.length && items.length < 10; i++) {
          for (let j = i + 1; j < list.length && items.length < 10; j++) {
            const dA = list[i], dB = list[j], cA = firstCol(dA), cB = firstCol(dB);
            const pk = `${ax}|${dA.id}:${cA}|${dB.id}:${cB}`;
            if (seenPairs.has(pk)) continue;
            seenPairs.add(pk);
            items.push({
              id: `dom_${domKey}_biv_${ax}_${i}_${j}`,
              label: `${isHe ? '[OLS] ' : '[OLS] '}${dsTitle(dA)} vs. ${dsTitle(dB)} (${t.axes[ax] || ax})`,
              apply: () => {
                st.sub = 'biv'; st.axis = ax;
                st.biv = { domX: domKey, dsX: dA.id, colX: cA, domY: domKey, dsY: dB.id, colY: cB, view: 'scatter' };
              }
            });
          }
        }
        // Multiple OLS (VIF) if >= 3 datasets share this axis
        if (list.length >= 3 && items.length < 12) {
          const dep = list[0], preds = list.slice(1, 4);
          items.push({
            id: `dom_${domKey}_mols_${ax}`,
            label: `${isHe ? '[רגרסיה מרובה VIF] ' : '[Multiple OLS] '}${dsTitle(dep)} ~ ${preds.length} ${isHe ? 'מסבירים' : 'predictors'} (${t.axes[ax] || ax})`,
            apply: () => {
              st.sub = 'ols'; st.axis = ax;
              st.ols = { domY: domKey, dsY: dep.id, colY: firstCol(dep), addDom: '', addDs: '', xs: preds.map(d => ({ ds: d.id, col: firstCol(d) })), view: 'coef' };
            }
          });
        }
        // Single dataset with >= 2 series -> internal indicator Bivariate OLS
        if (list.length === 1 && list[0].series.length >= 2 && items.length < 10) {
          const dA = list[0], cA = dA.series[0].col, cB = dA.series[1].col;
          items.push({
            id: `dom_${domKey}_self_${ax}`,
            label: `${isHe ? '[OLS] ' : '[OLS] '}${dsTitle(dA)}: ${serLabel(dA, cA)} vs. ${serLabel(dA, cB)}`,
            apply: () => {
              st.sub = 'biv'; st.axis = ax;
              st.biv = { domX: domKey, dsX: dA.id, colX: cA, domY: domKey, dsY: dA.id, colY: cB, view: 'scatter' };
            }
          });
        }
      });

      if (items.length) themes.push({ id: `dom_${domKey}`, label: domLabel, items });
    });

    // 3. Concentration & Inequality (every Explore dataset for Gini / HHI / Lorenz)
    if (expList.length) {
      const csItems = expList.map(d => ({
        id: `cs_${d.id}`,
        label: `${isHe ? '[ג׳יני / לורנץ] ' : '[Gini & Lorenz] '}${dsTitle(d)} (${d.span})`,
        apply: () => {
          st.sub = 'cs';
          st.cs = { dsId: d.id, timeIdx: 0, filterIdx: 0, valIdx: 0, view: 'lorenz', csv: null, csvLang: null, periods: [], filters: [] };
        }
      }));
      themes.push({ id: '__concentration__', label: t.guidedConcentration, items: csItems });
    }

    // 4. Cross-Domain Major Cities & Knesset Econometrics
    const spatialItems = [];
    ['CITY', 'KNESSET'].forEach(ax => {
      const list = getAxisDs(st, ax).filter(d => d.series?.length);
      if (list.length >= 2) {
        for (let i = 0; i < list.length && spatialItems.length < 8; i++) {
          for (let j = i + 1; j < list.length && spatialItems.length < 8; j++) {
            const dA = list[i], dB = list[j];
            spatialItems.push({
              id: `sp_${ax}_${i}_${j}`,
              label: `[${t.axes[ax] || ax} OLS] ${dsTitle(dA)} vs. ${dsTitle(dB)}`,
              apply: () => {
                st.sub = 'biv'; st.axis = ax;
                st.biv = { domX: dA.domain || '', dsX: dA.id, colX: firstCol(dA), domY: dB.domain || '', dsY: dB.id, colY: firstCol(dB), view: 'scatter' };
              }
            });
          }
        }
      }
      if (list.length >= 3 && spatialItems.length < 10) {
        const dep = list[0], preds = list.slice(1, 4);
        spatialItems.push({
          id: `sp_mols_${ax}`,
          label: `[${t.axes[ax] || ax} Multiple OLS] ${dsTitle(dep)} ~ ${preds.length} ${isHe ? 'מסבירים' : 'predictors'}`,
          apply: () => {
            st.sub = 'ols'; st.axis = ax;
            st.ols = { domY: dep.domain || '', dsY: dep.id, colY: firstCol(dep), addDom: '', addDs: '', xs: preds.map(d => ({ ds: d.id, col: firstCol(d) })), view: 'coef' };
          }
        });
      }
    });
    if (spatialItems.length) themes.push({ id: '__spatial__', label: t.guidedSpatial, items: spatialItems });

    return themes;
  }

  function renderPresets(root) {
    const st = getState(root);
    const t = T[st.lang], isHe = st.lang === 'he';
    const u = uiParts(ensurePane(root));
    const themes = buildGuidedThemes(st);
    st.guidedThemes = themes;
    if (!themes.length) {
      u.presetsEl.style.display = 'none';
      return;
    }
    if (!st.guided) st.guided = { theme: '', item: '' };
    if (st.guided.theme && !themes.some(th => th.id === st.guided.theme)) {
      st.guided.theme = '';
      st.guided.item = '';
    }
    const activeTheme = themes.find(th => th.id === st.guided.theme) || null;
    const arrow = isHe ? '←' : '→';

    u.presetsEl.style.display = 'flex';
    u.presetsEl.innerHTML = `
      <span class="idh-q-preset-label">${esc(t.presetsLabel)}</span>
      <select class="idh-lab-select idh-q-guided-sel idh-q-g-theme" aria-label="${esc(t.guidedPickTheme)}">
        <option value="">${esc(t.guidedPickTheme)}</option>
        ${themes.map(th => `<option value="${esc(th.id)}"${th.id === st.guided.theme ? ' selected' : ''}>${esc(th.label)} (${th.items.length})</option>`).join('')}
      </select>
      ${activeTheme ? `
        <span class="idh-q-guided-arrow" aria-hidden="true">${arrow}</span>
        <select class="idh-lab-select idh-q-guided-sel is-combo idh-q-g-item" aria-label="${esc(t.guidedPickItem(activeTheme.items.length))}">
          <option value="">${esc(t.guidedPickItem(activeTheme.items.length))}</option>
          ${activeTheme.items.map(it => `<option value="${esc(it.id)}"${it.id === st.guided.item ? ' selected' : ''}>${esc(it.label)}</option>`).join('')}
        </select>
      ` : ''}
    `;

    u.presetsEl.querySelector('.idh-q-g-theme').onchange = e => {
      st.guided.theme = e.target.value;
      st.guided.item = '';
      renderPresets(root);
    };

    const itemSel = u.presetsEl.querySelector('.idh-q-g-item');
    if (itemSel) {
      itemSel.onchange = e => {
        const pickedId = e.target.value;
        st.guided.item = pickedId;
        const found = activeTheme?.items.find(it => it.id === pickedId);
        if (found) {
          found.apply();
          st.ts.dom = ''; st.biv.domX = ''; st.biv.domY = ''; st.ols.domY = ''; st.ols.addDom = ''; st.ols.addDs = '';
          syncDomainsFromSelection(st);
          openStudio(root, st.sub);
        }
      };
    }
  }

  const GUIDE = {
    en: {
      toolsHeading: 'What Each Workspace Tool Does',
      glossHeading: 'Metric Dictionary & Reading Rules',
      activeTag: 'Active Tab',
      tools: [
        { k: 'ts', title: '1. Time-Series Diagnostics', body: 'Inspect a single indicator over time: compute summary statistics, apply transforms (YoY %, moving averages, Z-scores, base-100 index, natural log), flag extreme outliers (|Z| ≥ 2), and fit a linear OLS time trend.' },
        { k: 'biv', title: '2. Bivariate & Lag OLS', body: 'Test whether two series on the same axis move together. Estimates a straight-line OLS regression with a 95% confidence band, plus a Lag Cross-Correlation (CCF) bar chart to see whether X leads or lags Y.' },
        { k: 'ols', title: '3. Multiple OLS (VIF)', body: 'Model one outcome (Y) using up to 5 predictors (X) simultaneously to isolate partial effects. Reports standardized betas (comparing effect sizes on different scales), VIF multicollinearity checks, and a Residuals vs. Fitted diagnostic plot.' },
        { k: 'cs', title: '4. Cross-Section & Concentration', body: 'Measure how evenly or unevenly a quantity is distributed across entities (localities, sectors, trade partners, or Knesset lists) in a single snapshot using Gini, HHI, Top-3/Top-5 shares, Lorenz curves, and histograms.' }
      ],
      gloss: [
        { term: 'Observations (n / df)', def: 'Number of complete data points analyzed (n) and degrees of freedom (df) left after estimating parameters.', rule: 'Rule: Very small samples (n < 15) have wide confidence intervals.' },
        { term: 'Pearson r', def: 'Linear correlation measuring the strength and direction of a straight-line relationship between −1 and +1.', rule: 'Rule: |r| < 0.3 weak, 0.3–0.6 moderate, > 0.6 strong. Always check p-value.' },
        { term: 'Spearman ρ', def: 'Rank-order correlation. Captures monotonic relationships even if curved or skewed by extreme outliers.', rule: 'Rule: If Pearson r and Spearman ρ diverge sharply, a few extreme observations are driving r.' },
        { term: 'R² / Adj. R²', def: 'Coefficient of determination: share of Y’s variation explained by the model (0 to 1). Adjusted R² penalizes weak predictors.', rule: 'Rule: Use Adjusted R² when comparing Multiple OLS models with different predictor counts.' },
        { term: 'p-value & Stars (*, **, ***)', def: 'Probability of seeing an effect this large by chance if the true effect were zero.', rule: 'Rule: * p < 0.05, ** p < 0.01, *** p < 0.001. In time series, p-values use Newey–West errors and stars are hidden when Durbin–Watson is below 1.5. Statistical significance ≠ causation.' },
        { term: 'RMSE', def: 'Root Mean Squared Error—typical size of the model’s prediction error in the original units of Y.', rule: 'Rule: Lower RMSE means tighter predictions; compare across models of the same Y.' },
        { term: 'Durbin–Watson (DW)', def: 'Tests whether consecutive regression residuals correlate over time (0 to 4 scale). Marked N/A on unordered cross-sections such as cities.', rule: 'Rule: ≈ 2.0 is ideal; < 1.5 suggests positive serial correlation (try First Difference or YoY %).' },
        { term: 'F-statistic', def: 'Joint significance test checking whether all predictors in Multiple OLS together explain Y better than a flat mean.', rule: 'Rule: A significant F-statistic (p < 0.05) indicates joint explanatory power.' },
        { term: 'AIC / BIC', def: 'Akaike and Bayesian Information Criteria balancing goodness-of-fit against parameter count.', rule: 'Rule: Lower is better when comparing competing models estimated on the exact same n.' },
        { term: 'VIF (Multicollinearity)', def: 'Variance Inflation Factor measuring how strongly a predictor X is already explained by the other X variables.', rule: 'Rule: VIF = 1 none; 1–5 acceptable; > 5 (highlighted) signals overlapping predictors.' },
        { term: 'Gini Coefficient (0–1)', def: 'Summary of the Lorenz curve showing how unequally a total is shared across entities.', rule: 'Rule: 0 = perfect equality across all entities; 1 = one entity holds 100%.' },
        { term: 'HHI (0–10,000)', def: 'Herfindahl–Hirschman Index: sum of squared percentage shares, plus Effective N (1 / HHI share).', rule: 'Rule (2010 US merger guidelines): < 1,500 unconcentrated; 1,500–2,500 moderate; > 2,500 highly concentrated. The 2023 guidelines use 1,000 and 1,800.' }
      ]
    },
    he: {
      toolsHeading: 'מה עושה כל כלי בסטודיו',
      glossHeading: 'מילון מדדים וכללי אצבע לקריאה',
      activeTag: 'לשונית פעילה',
      tools: [
        { k: 'ts', title: '1. אבחון סדרות עתיות', body: 'ניתוח מדד בודד לאורך זמן: סטטיסטיקה תיאורית, טרנספורמציות (שינוי שנתי, ממוצע נע, ציון תקן Z, בסיס 100, לוגריתם), זיהוי חריגים (|Z| ≥ 2) וקו מגמה ליניארי.' },
        { k: 'biv', title: '2. רגרסיה ומתאם פיגור', body: 'בדיקת קשר בין שני מדדים על אותו ציר. מחשב רגרסיית OLS עם רווח סמך 95% וגרף מתאם פיגור (CCF) לבדיקה האם X מקדים או מפגר אחרי Y.' },
        { k: 'ols', title: '3. רגרסיה מרובה (VIF)', body: 'מידול משתנה תלוי (Y) באמצעות עד 5 משתנים מסבירים (X) בו-זמנית. מציג מקדמי בטא מתוקננים, בדיקת מולטיקולינאריות (VIF) וגרף שאריות מול חזוי.' },
        { k: 'cs', title: '4. חתך רוחב וריכוזיות', body: 'מדידת פיזור ואי-שוויון בין ישויות (יישובים, ענפים, שותפות סחר או רשימות לכנסת) בנקודת זמן אחת באמצעות ג׳יני, HHI, נתח שלושת/חמשת המובילים ועקומת לורנץ.' }
      ],
      gloss: [
        { term: 'תצפיות (n / df)', def: 'מספר התצפיות המלאות בניתוח (n) ודרגות החופש (df) שנותרו לאחר אמידת הפרמטרים.', rule: 'כלל אצבע: במדגמים קטנים (n < 15) רווחי הסמך רחבים.' },
        { term: 'מתאם ליניארי (Pearson r)', def: 'מודד עוצמה וכיוון של קשר קווי בין שני משתנים בטווח ‎−1 עד ‎+1.', rule: 'כלל אצבע: |r| מתחת ל-0.3 חלש, 0.3–0.6 בינוני, מעל 0.6 חזק.' },
        { term: 'מתאם דרגות (Spearman ρ)', def: 'מתאם המבוסס על דירוג הערכים. עמיד יותר לתצפיות קיצון ולקשרים לא-ליניאריים.', rule: 'כלל אצבע: פער חד בין r ל-ρ מרמז שחריגים מושכים את המתאם.' },
        { term: 'שונות מוסברת (R² / Adj. R²)', def: 'שיעור השונות ב-Y שמוסבר על ידי המודל (0 עד 1). R² מתואם מקזז תוספת משתנים לא תורמים.', rule: 'כלל אצבע: השוו בין מודלים מרובי משתנים לפי R² מתואם.' },
        { term: 'מובהקות (p-value וכוכביות)', def: 'ההסתברות לקבל אפקט בעוצמה כזו במקרה אם האפקט האמיתי היה אפס.', rule: 'כלל אצבע: * p < 0.05, ** p < 0.01, *** p < 0.001. מתאם אינו סיבתיות.' },
        { term: 'שגיאת חיזוי ממוצעת (RMSE)', def: 'שורש ממוצע ריבועי השגיאות—גודל הטעות האופיינית ביחידות המקוריות של Y.', rule: 'כלל אצבע: ערך נמוך יותר מעיד על דיוק חיזוי טוב יותר.' },
        { term: 'מתאם עצמי (Durbin-Watson)', def: 'בודק אם שאריות עוקבות בזמן מתואמות זו עם זו (סולם 0 עד 4).', rule: 'כלל אצבע: סביב 2.0 תקין; מתחת ל-1.5 מצביע על מתאם עצמי חיובי.' },
        { term: 'מבחן מודל כולל (F-stat)', def: 'בודק האם כל המשתנים המסבירים יחד מסבירים את Y טוב יותר מממוצע קבוע.', rule: 'כלל אצבע: ערך p < 0.05 מעיד שלמודל הכולל יש כוח הסבר.' },
        { term: 'קריטריוני מידע (AIC / BIC)', def: 'מדדים המאזנים בין טיב ההתאמה למורכבות המודל.', rule: 'כלל אצבע: נמוך יותר = טוב יותר (בהשוואה על אותו מדגם n).' },
        { term: 'מולטיקולינאריות (VIF)', def: 'מודד עד כמה משתנה מסביר חופף למשתנים המסבירים האחרים במודל.', rule: 'כלל אצבע: עד 5 תקין; מעל 5 (מסומן) מעיד על חפיפה גבוהה.' },
        { term: 'אי-שוויון (Gini, 0–1)', def: 'סיכום עקומת לורנץ למדידת אי-שוויון בחלוקת סך כלשהו בין ישויות.', rule: 'כלל אצבע: 0 = שוויון מלא; 1 = ריכוז מלא אצל ישות אחת.' },
        { term: 'ריכוזיות (HHI, 0–10,000)', def: 'מדד הרפינדל-הירשמן (סכום ריבועי הנתחים באחוזים) ומספר ישויות אפקטיבי.', rule: 'כלל אצבע: מתחת ל-1,500 מבוזר; 1,500–2,500 בינוני; מעל 2,500 ריכוזי מאוד.' }
      ]
    }
  };

  function openGuideModal(root, st) {
    document.querySelectorAll('.idh-q-cite-modal').forEach(m => m.remove());
    const th = getTheme(root);
    const g = GUIDE[st.lang] || GUIDE.en;
    const t = T[st.lang];
    const cardBg = th.isDark ? '#1a2027' : '#ffffff';
    const boxBg = th.isDark ? '#11161c' : '#f7f8fa';
    const sortedTools = [...g.tools].sort((a, b) => (a.k === st.sub ? -1 : b.k === st.sub ? 1 : 0));

    const modal = document.createElement('div');
    modal.className = 'idh-q-cite-modal';
    modal.innerHTML = `
      <div class="idh-q-cite-card idh-q-guide-card" dir="${isRtl(root) ? 'rtl' : 'ltr'}" style="background:${cardBg};color:${th.text}">
        <div class="idh-q-cite-head">
          <span>${esc(t.guideTitle)}</span>
          <button type="button" class="idh-lab-btn idh-q-cite-close">${esc(t.btn.close)}</button>
        </div>
        <div class="idh-q-guide-sec">
          <h4>${esc(g.toolsHeading)}</h4>
          ${sortedTools.map(item => `
            <div class="idh-q-guide-tool${item.k === st.sub ? ' is-current' : ''}" style="background:${boxBg}">
              <strong>${esc(item.title)}${item.k === st.sub ? ` <span style="font-size:11px;font-weight:600;color:#7A1C2E;margin-inline-start:6px;">(${esc(g.activeTag)})</span>` : ''}</strong>
              <span>${esc(item.body)}</span>
            </div>
          `).join('')}
        </div>
        <div class="idh-q-guide-sec">
          <h4>${esc(g.glossHeading)}</h4>
          <div class="idh-q-guide-grid">
            ${g.gloss.map(item => `
              <div class="idh-q-gloss-item" style="background:${boxBg}">
                <b>${esc(item.term)}</b>
                <span>${esc(item.def)}</span>
                <span class="idh-q-gloss-rule">${esc(item.rule)}</span>
              </div>
            `).join('')}
          </div>
        </div>
      </div>
    `;
    modal.addEventListener('click', e => {
      if (e.target === modal || e.target.closest('.idh-q-cite-close')) modal.remove();
    });
    document.body.appendChild(modal);
  }

  function freshModelState() {
    return {
      sub: 'ts',
      axis: 'YEAR',
      guided: { theme: '', item: '' },
      ts: { dom: '', ds: '', col: 1, tr: 'raw' },
      biv: { domX: '', dsX: '', colX: 1, domY: '', dsY: '', colY: 1, view: 'scatter' },
      ols: { domY: '', dsY: '', colY: 1, addDom: '', addDs: '', xs: [], view: 'fit' },
      cs: { dsId: '', timeIdx: 0, filterIdx: 0, valIdx: 0, view: 'lorenz', csv: null, csvLang: null, periods: [], filters: [] },
      lastTable: { headers: [], rows: [], title: 'quant-export' }
    };
  }

  function getState(root) {
    let st = stateByRoot.get(root);
    if (!st) {
      st = Object.assign({
        active: false,
        lang: isRtl(root) ? 'he' : 'en',
        cmpCat: null,
        expCat: null,
        catPromise: null,
        chart: null
      }, freshModelState());
      stateByRoot.set(root, st);
    }
    return st;
  }

  function resetState(root) {
    const st = getState(root);
    Object.assign(st, freshModelState());
  }

  function syncDomainsFromSelection(st) {
    if (st.ts.ds && !st.ts.dom) st.ts.dom = getDs(st, st.ts.ds)?.domain || '';
    if (st.biv.dsX && !st.biv.domX) st.biv.domX = getDs(st, st.biv.dsX)?.domain || '';
    if (st.biv.dsY && !st.biv.domY) st.biv.domY = getDs(st, st.biv.dsY)?.domain || '';
    if (st.ols.dsY && !st.ols.domY) st.ols.domY = getDs(st, st.ols.dsY)?.domain || '';
  }

  function hostBarHasOwnButtons(bar) {
    if (!bar || bar.closest('.idh-pane-quant')) return false;
    return Array.from(bar.querySelectorAll('button:not(.is-quant-tab)'))
      .filter(btn => btn.offsetParent !== null).length >= 2;
  }

  function ensureModeTab(root) {
    const lang = isRtl(root) ? 'he' : 'en';
    const label = T[lang].navQuant;
    root.querySelectorAll('.idh-lab-mode-tabs').forEach(bar => {
      if (bar.closest('.idh-pane-quant')) return;
      let btn = bar.querySelector('.idh-lab-mode-btn.is-quant-tab');
      if (!btn) {
        btn = document.createElement('button');
        btn.type = 'button';
        btn.className = 'idh-lab-mode-btn is-quant-tab';
        btn.dataset.qmode = 'quant';
        bar.appendChild(btn);
      }
      if (btn.textContent !== label) btn.textContent = label;
      const nextDisp = hostBarHasOwnButtons(bar) ? '' : 'none';
      if (btn.style.display !== nextDisp) btn.style.display = nextDisp;
    });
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
        <div class="idh-q-modebar"></div>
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

  function getAxisDomains(st, axis) {
    const list = getAxisDs(st, axis);
    const counts = {};
    list.forEach(d => { counts[d.domain] = (counts[d.domain] || 0) + 1; });
    const domMap = st.cmpCat?.domains || {};
    const ordered = Object.keys(domMap).filter(dk => counts[dk]);
    Object.keys(counts).forEach(dk => { if (!ordered.includes(dk)) ordered.push(dk); });
    return ordered.map(dk => ({
      key: dk,
      count: counts[dk],
      label: st.lang === 'he' ? (domMap[dk]?.he || dk) : (domMap[dk]?.en || dk)
    }));
  }

  function domOptionsHTML(st, axis, selDom) {
    const L = T[st.lang].lbl;
    const doms = getAxisDomains(st, axis);
    let html = `<option value="">${esc(L.pickTopic)}</option>`;
    doms.forEach(d => {
      html += `<option value="${esc(d.key)}"${d.key === selDom ? ' selected' : ''}>${esc(d.label)} (${d.count})</option>`;
    });
    return html;
  }

  function dsOptionsHTML(st, axis, dom, selId) {
    const isHe = st.lang === 'he', L = T[st.lang].lbl;
    const list = getAxisDs(st, axis).filter(d => !dom || d.domain === dom);
    let html = `<option value="">${esc(L.pickDs)}</option>`;
    list.forEach(d => {
      html += `<option value="${esc(d.id)}"${d.id === selId ? ' selected' : ''}>${esc(isHe ? d.title_he : d.title_en)} (${esc(d.span)})</option>`;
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
      modebarEl: pane.querySelector('.idh-q-modebar'),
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

  let _tipEl = null;
  let _tipAnchor = null;

  function getTipEl() {
    if (!_tipEl) {
      _tipEl = document.createElement('div');
      _tipEl.className = 'idh-q-tooltip';
      _tipEl.setAttribute('role', 'tooltip');
      document.body.appendChild(_tipEl);
    }
    return _tipEl;
  }

  function showTip(anchor) {
    const txt = anchor?.getAttribute('data-tip');
    if (!txt) return;
    const el = getTipEl();
    _tipAnchor = anchor;
    el.textContent = txt;
    el.setAttribute('dir', anchor.closest('[dir="rtl"]') ? 'rtl' : 'ltr');
    el.style.left = '-9999px';
    el.style.top = '-9999px';
    el.classList.add('is-visible');
    const r = anchor.getBoundingClientRect();
    const tw = el.offsetWidth;
    const th = el.offsetHeight;
    const pad = 10;
    let left = r.left + r.width / 2 - tw / 2;
    left = Math.max(pad, Math.min(window.innerWidth - tw - pad, left));
    let top = r.top - th - 8;
    if (top < pad) top = r.bottom + 8;
    el.style.left = `${Math.round(left)}px`;
    el.style.top = `${Math.round(top)}px`;
  }

  function hideTip() {
    _tipAnchor = null;
    if (_tipEl) _tipEl.classList.remove('is-visible');
  }

  document.addEventListener('mouseover', (e) => {
    const btn = e.target.closest('.idh-q-kpi-tip[data-tip]');
    if (btn) showTip(btn);
  });
  document.addEventListener('mouseout', (e) => {
    const btn = e.target.closest('.idh-q-kpi-tip[data-tip]');
    if (btn && (!e.relatedTarget || !btn.contains(e.relatedTarget))) hideTip();
  });
  document.addEventListener('focusin', (e) => {
    const btn = e.target.closest('.idh-q-kpi-tip[data-tip]');
    if (btn) showTip(btn);
  });
  document.addEventListener('focusout', (e) => {
    if (e.target.closest('.idh-q-kpi-tip[data-tip]')) hideTip();
  });
  document.addEventListener('click', (e) => {
    const btn = e.target.closest('.idh-q-kpi-tip[data-tip]');
    if (btn) {
      e.preventDefault();
      if (_tipAnchor === btn && _tipEl?.classList.contains('is-visible')) hideTip();
      else showTip(btn);
    } else if (_tipAnchor) {
      hideTip();
    }
  });
  window.addEventListener('scroll', hideTip, true);

  function setKPIs(u, items) {
    hideTip();
    u.kpiEl.innerHTML = items.map(it => `<div class="idh-q-kpi"><div class="idh-q-kpi-label"><span>${esc(it.label)}</span>${it.tip ? `<button type="button" class="idh-q-kpi-tip" data-tip="${esc(it.tip)}" aria-label="${esc(it.tip)}">?</button>` : ''}</div><div class="idh-q-kpi-val">${esc(it.val)}</div>${it.sub ? `<div class="idh-q-kpi-sub">${esc(it.sub)}</div>` : ''}</div>`).join('');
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

  function syncHeaderTabs(root) {
    const st = getState(root);
    const t = T[st.lang];
    const pane = ensurePane(root);
    const u = uiParts(pane);
    ensureModeTab(root);

    const hostBars = Array.from(root.querySelectorAll('.idh-lab-mode-tabs'))
      .filter(el => !el.closest('.idh-pane-quant'));
    const hasVisibleHostBar = hostBars.some(hostBarHasOwnButtons);

    hostBars.forEach(bar => {
      const ownVis = hostBarHasOwnButtons(bar);
      const qTab = bar.querySelector('.idh-lab-mode-btn.is-quant-tab');
      const nextDisp = ownVis ? '' : 'none';
      if (qTab && qTab.style.display !== nextDisp) qTab.style.display = nextDisp;
      if (st.active && ownVis) {
        bar.querySelectorAll('button').forEach(btn => {
          btn.classList.toggle('is-active', btn.classList.contains('is-quant-tab'));
        });
      } else if (qTab) {
        qTab.classList.remove('is-active');
      }
    });

    if (u.modebarEl) {
      if (hasVisibleHostBar) {
        u.modebarEl.style.display = 'none';
      } else {
        u.modebarEl.style.display = 'flex';
        u.modebarEl.innerHTML = `
          <button type="button" class="idh-lab-btn idh-q-back-pill">${esc(t.back)}</button>
          <button type="button" class="idh-lab-btn idh-q-mode-pill" data-qnav="compare">${esc(t.navCompare)}</button>
          <button type="button" class="idh-lab-btn idh-q-mode-pill" data-qnav="explore">${esc(t.navExplore)}</button>
          <button type="button" class="idh-lab-btn idh-q-mode-pill is-active" data-qnav="quant">${esc(t.navQuant)}</button>
        `;
      }
    }
  }

  function renderSubtabs(root) {
    const st = getState(root);
    const t = T[st.lang];
    const u = uiParts(ensurePane(root));
    syncHeaderTabs(root);
    u.subtabsEl.innerHTML =
      ['ts', 'biv', 'ols', 'cs'].map(k => `<button type="button" class="idh-lab-btn${st.sub === k ? ' is-active' : ''}" data-qsub="${k}">${esc(t.subtabs[k])}</button>`).join('') +
      `<span class="idh-q-actions-end"><button type="button" class="idh-lab-btn idh-q-reset-btn">${esc(t.reset)}</button><button type="button" class="idh-lab-btn idh-q-guide-btn">${esc(t.guide)}</button></span>`;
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

    syncDomainsFromSelection(st);
    const axisField = `<div class="idh-q-field"><label class="idh-q-label">${esc(L.axis)}</label><select class="idh-lab-select idh-q-axis">${['YEAR', 'MONTH', 'KNESSET', 'CITY'].map(ax => `<option value="${ax}"${st.axis === ax ? ' selected' : ''}>${esc(t.axes[ax])}</option>`).join('')}</select></div>`;

    if (st.sub === 'ts') {
      const hasDom = !!st.ts.dom;
      const hasDs = !!st.ts.ds;
      u.controlsEl.innerHTML = `
        <div class="idh-q-row">
          ${axisField}
          <div class="idh-q-field"><label class="idh-q-label">${esc(L.topic)}</label><select class="idh-lab-select idh-q-ts-dom">${domOptionsHTML(st, st.axis, st.ts.dom)}</select></div>
          ${hasDom ? `<div class="idh-q-field"><label class="idh-q-label">${esc(L.dataset)}</label><select class="idh-lab-select idh-q-ts-ds">${dsOptionsHTML(st, st.axis, st.ts.dom, st.ts.ds)}</select></div>` : ''}
        </div>
        ${hasDs ? `<div class="idh-q-row">
          <div class="idh-q-field"><label class="idh-q-label">${esc(L.series)}</label><select class="idh-lab-select idh-q-ts-col">${colOptionsHTML(st, st.ts.ds, st.ts.col)}</select></div>
          <div class="idh-q-field"><label class="idh-q-label">${esc(L.transform)}</label><select class="idh-lab-select idh-q-ts-tr">${Object.entries(t.transforms).map(([k, v]) => `<option value="${k}"${st.ts.tr === k ? ' selected' : ''}>${esc(v)}</option>`).join('')}</select></div>
        </div>` : ''}
      `;
      u.controlsEl.querySelector('.idh-q-axis').onchange = e => { st.axis = e.target.value; st.ts.dom = ''; st.ts.ds = ''; renderAll(root); };
      u.controlsEl.querySelector('.idh-q-ts-dom').onchange = e => { st.ts.dom = e.target.value; st.ts.ds = ''; renderAll(root); };
      const dsEl = u.controlsEl.querySelector('.idh-q-ts-ds');
      if (dsEl) dsEl.onchange = e => { st.ts.ds = e.target.value; const d = getDs(st, st.ts.ds); st.ts.col = d?.series?.[0]?.col ?? 1; renderAll(root); };
      const colEl = u.controlsEl.querySelector('.idh-q-ts-col');
      if (colEl) colEl.onchange = e => { st.ts.col = Number(e.target.value); runCurrent(root); };
      const trEl = u.controlsEl.querySelector('.idh-q-ts-tr');
      if (trEl) trEl.onchange = e => { st.ts.tr = e.target.value; runCurrent(root); };
      return;
    }

    if (st.sub === 'biv') {
      u.controlsEl.innerHTML = `
        <div class="idh-q-row">
          ${axisField}
          <div class="idh-q-field"><label class="idh-q-label">${esc(L.view)}</label><select class="idh-lab-select idh-q-b-view"><option value="scatter"${st.biv.view === 'scatter' ? ' selected' : ''}>${esc(t.views.scatter)}</option><option value="lag"${st.biv.view === 'lag' ? ' selected' : ''}>${esc(t.views.lag)}</option></select></div>
        </div>
        <div class="idh-q-group">
          <div class="idh-q-group-title">${esc(L.xGroup)}</div>
          <div class="idh-q-row">
            <div class="idh-q-field"><label class="idh-q-label">${esc(L.topic)}</label><select class="idh-lab-select idh-q-bx-dom">${domOptionsHTML(st, st.axis, st.biv.domX)}</select></div>
            ${st.biv.domX ? `<div class="idh-q-field"><label class="idh-q-label">${esc(L.xDs)}</label><select class="idh-lab-select idh-q-bx-ds">${dsOptionsHTML(st, st.axis, st.biv.domX, st.biv.dsX)}</select></div>` : ''}
            ${st.biv.dsX ? `<div class="idh-q-field"><label class="idh-q-label">${esc(L.xCol)}</label><select class="idh-lab-select idh-q-bx-col">${colOptionsHTML(st, st.biv.dsX, st.biv.colX)}</select></div>` : ''}
          </div>
        </div>
        <div class="idh-q-group is-y">
          <div class="idh-q-group-title">${esc(L.yGroup)}</div>
          <div class="idh-q-row">
            <div class="idh-q-field"><label class="idh-q-label">${esc(L.topic)}</label><select class="idh-lab-select idh-q-by-dom">${domOptionsHTML(st, st.axis, st.biv.domY)}</select></div>
            ${st.biv.domY ? `<div class="idh-q-field"><label class="idh-q-label">${esc(L.yDs)}</label><select class="idh-lab-select idh-q-by-ds">${dsOptionsHTML(st, st.axis, st.biv.domY, st.biv.dsY)}</select></div>` : ''}
            ${st.biv.dsY ? `<div class="idh-q-field"><label class="idh-q-label">${esc(L.yCol)}</label><select class="idh-lab-select idh-q-by-col">${colOptionsHTML(st, st.biv.dsY, st.biv.colY)}</select></div>` : ''}
          </div>
        </div>
      `;
      u.controlsEl.querySelector('.idh-q-axis').onchange = e => { st.axis = e.target.value; st.biv.domX = ''; st.biv.dsX = ''; st.biv.domY = ''; st.biv.dsY = ''; renderAll(root); };
      u.controlsEl.querySelector('.idh-q-b-view').onchange = e => { st.biv.view = e.target.value; runCurrent(root); };
      u.controlsEl.querySelector('.idh-q-bx-dom').onchange = e => { st.biv.domX = e.target.value; st.biv.dsX = ''; renderAll(root); };
      const bxDs = u.controlsEl.querySelector('.idh-q-bx-ds');
      if (bxDs) bxDs.onchange = e => { st.biv.dsX = e.target.value; const d = getDs(st, st.biv.dsX); st.biv.colX = d?.series?.[0]?.col ?? 1; renderAll(root); };
      const bxCol = u.controlsEl.querySelector('.idh-q-bx-col');
      if (bxCol) bxCol.onchange = e => { st.biv.colX = Number(e.target.value); runCurrent(root); };
      u.controlsEl.querySelector('.idh-q-by-dom').onchange = e => { st.biv.domY = e.target.value; st.biv.dsY = ''; renderAll(root); };
      const byDs = u.controlsEl.querySelector('.idh-q-by-ds');
      if (byDs) byDs.onchange = e => { st.biv.dsY = e.target.value; const d = getDs(st, st.biv.dsY); st.biv.colY = d?.series?.[0]?.col ?? 1; renderAll(root); };
      const byCol = u.controlsEl.querySelector('.idh-q-by-col');
      if (byCol) byCol.onchange = e => { st.biv.colY = Number(e.target.value); runCurrent(root); };
      return;
    }

    if (st.sub === 'ols') {
      u.controlsEl.innerHTML = `
        <div class="idh-q-row">
          ${axisField}
          <div class="idh-q-field"><label class="idh-q-label">${esc(L.view)}</label><select class="idh-lab-select idh-q-o-view"><option value="fit"${st.ols.view === 'fit' ? ' selected' : ''}>${esc(t.views.fit)}</option><option value="coef"${st.ols.view === 'coef' ? ' selected' : ''}>${esc(t.views.coef)}</option><option value="resid"${st.ols.view === 'resid' ? ' selected' : ''}>${esc(t.views.resid)}</option></select></div>
        </div>
        <div class="idh-q-group is-y">
          <div class="idh-q-group-title">${esc(L.depGroup)}</div>
          <div class="idh-q-row">
            <div class="idh-q-field"><label class="idh-q-label">${esc(L.topic)}</label><select class="idh-lab-select idh-q-oy-dom">${domOptionsHTML(st, st.axis, st.ols.domY)}</select></div>
            ${st.ols.domY ? `<div class="idh-q-field"><label class="idh-q-label">${esc(L.depDs)}</label><select class="idh-lab-select idh-q-oy-ds">${dsOptionsHTML(st, st.axis, st.ols.domY, st.ols.dsY)}</select></div>` : ''}
            ${st.ols.dsY ? `<div class="idh-q-field"><label class="idh-q-label">${esc(L.depCol)}</label><select class="idh-lab-select idh-q-oy-col">${colOptionsHTML(st, st.ols.dsY, st.ols.colY)}</select></div>` : ''}
          </div>
        </div>
      `;
      u.controlsEl.querySelector('.idh-q-axis').onchange = e => { st.axis = e.target.value; st.ols.domY = ''; st.ols.dsY = ''; st.ols.addDom = ''; st.ols.addDs = ''; st.ols.xs = []; renderAll(root); };
      u.controlsEl.querySelector('.idh-q-o-view').onchange = e => { st.ols.view = e.target.value; runCurrent(root); };
      u.controlsEl.querySelector('.idh-q-oy-dom').onchange = e => { st.ols.domY = e.target.value; st.ols.dsY = ''; renderAll(root); };
      const oyDs = u.controlsEl.querySelector('.idh-q-oy-ds');
      if (oyDs) oyDs.onchange = e => { st.ols.dsY = e.target.value; const d = getDs(st, st.ols.dsY); st.ols.colY = d?.series?.[0]?.col ?? 1; renderAll(root); };
      const oyCol = u.controlsEl.querySelector('.idh-q-oy-col');
      if (oyCol) oyCol.onchange = e => { st.ols.colY = Number(e.target.value); runCurrent(root); };

      u.inlineBar.style.display = 'flex';
      const chipsRow = document.createElement('div');
      chipsRow.className = 'idh-q-chips-row';
      chipsRow.innerHTML = `<span class="idh-lab-presets-label">${esc(L.predictors)}</span>`;
      st.ols.xs.forEach((x, idx) => {
        const chip = document.createElement('button');
        chip.type = 'button';
        chip.className = 'idh-q-chip';
        chip.innerHTML = `<span class="idh-lab-dot" style="background:${PALETTE[idx % PALETTE.length]}"></span><span>${esc(seriesLabel(st, x.ds, x.col))}</span><span>×</span>`;
        chip.onclick = () => { st.ols.xs.splice(idx, 1); renderAll(root); };
        chipsRow.appendChild(chip);
      });
      u.inlineBar.appendChild(chipsRow);

      if (st.ols.xs.length < 5) {
        const addRow = document.createElement('div');
        addRow.className = 'idh-q-add-row';
        const isHe = st.lang === 'he';
        const addDsObj = st.ols.addDs ? getDs(st, st.ols.addDs) : null;
        const availInds = (addDsObj?.series || []).filter(s => !st.ols.xs.some(x => x.ds === addDsObj.id && x.col === s.col));
        addRow.innerHTML = `
          <div class="idh-q-field"><label class="idh-q-label">${esc(L.addX)} ${esc(L.topic)}</label><select class="idh-lab-select idh-q-ox-dom">${domOptionsHTML(st, st.axis, st.ols.addDom)}</select></div>
          ${st.ols.addDom ? `<div class="idh-q-field"><label class="idh-q-label">${esc(L.dataset)}</label><select class="idh-lab-select idh-q-ox-ds">${dsOptionsHTML(st, st.axis, st.ols.addDom, st.ols.addDs)}</select></div>` : ''}
          ${st.ols.addDs ? `<div class="idh-q-field"><label class="idh-q-label">${esc(L.series)}</label><select class="idh-lab-select idh-q-ox-col"><option value="">${esc(L.pickInd)}</option>${availInds.map(s => `<option value="${s.col}">${esc(isHe ? s.he : s.en)}</option>`).join('')}</select></div>` : ''}
        `;
        addRow.querySelector('.idh-q-ox-dom').onchange = e => { st.ols.addDom = e.target.value; st.ols.addDs = ''; renderControls(root); };
        const oxDs = addRow.querySelector('.idh-q-ox-ds');
        if (oxDs) oxDs.onchange = e => { st.ols.addDs = e.target.value; renderControls(root); };
        const oxCol = addRow.querySelector('.idh-q-ox-col');
        if (oxCol) oxCol.onchange = e => {
          if (!e.target.value) return;
          st.ols.xs.push({ ds: st.ols.addDs, col: Number(e.target.value) });
          st.ols.addDs = '';
          renderAll(root);
        };
        u.inlineBar.appendChild(addRow);
      }
      return;
    }

    const isHe = st.lang === 'he';
    const expList = st.expCat?.datasets || [];
    const curDs = expList.find(d => d.id === st.cs.dsId) || null;
    const hasMetrics = curDs && Array.isArray(curDs.value_cols) && curDs.value_cols.length > 1 && st.cs.csv;
    u.controlsEl.innerHTML = `<div class="idh-q-row">
      <div class="idh-q-field"><label class="idh-q-label">${esc(L.dataset)}</label><select class="idh-lab-select idh-q-cs-ds"><option value="">${esc(L.pickDs)}</option>${expList.map(d => `<option value="${esc(d.id)}"${d.id === st.cs.dsId ? ' selected' : ''}>${esc(isHe ? d.title_he : d.title_en)} (${esc(d.span)})</option>`).join('')}</select></div>
      <div class="idh-q-field" style="${st.cs.periods.length > 1 ? '' : 'display:none'}"><label class="idh-q-label">${esc(L.period)}</label><select class="idh-lab-select idh-q-cs-per">${st.cs.periods.map((p, i) => `<option value="${i}"${i === st.cs.timeIdx ? ' selected' : ''}>${esc(p)}</option>`).join('')}</select></div>
      <div class="idh-q-field" style="${st.cs.filters.length > 1 ? '' : 'display:none'}"><label class="idh-q-label">${esc(L.filter)}</label><select class="idh-lab-select idh-q-cs-flt">${st.cs.filters.map((f, i) => `<option value="${i}"${i === st.cs.filterIdx ? ' selected' : ''}>${esc(f)}</option>`).join('')}</select></div>
      <div class="idh-q-field" style="${hasMetrics ? '' : 'display:none'}"><label class="idh-q-label">${esc(L.metric)}</label><select class="idh-lab-select idh-q-cs-met">${hasMetrics ? curDs.value_cols.map((c, i) => `<option value="${i}"${i === st.cs.valIdx ? ' selected' : ''}>${esc(st.cs.csv.headers[c] || '')}</option>`).join('') : ''}</select></div>
      <div class="idh-q-field"><label class="idh-q-label">${esc(L.view)}</label><select class="idh-lab-select idh-q-cs-view"><option value="lorenz"${st.cs.view === 'lorenz' ? ' selected' : ''}>${esc(t.views.lorenz)}</option><option value="hist"${st.cs.view === 'hist' ? ' selected' : ''}>${esc(t.views.hist)}</option></select></div>
    </div>`;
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
    const trSlope = d.trend && !d.trend.error ? `${d.trend.slope >= 0 ? '+' : ''}${fmt(d.trend.slope, 3)}/per (p=${fmtP(d.trend.pSlopeHac)})` : '—';
    const isHe = st.lang === 'he';
    setKPIs(u, [
      { label: isHe ? 'תצפיות (n)' : 'Observations (n)', val: String(d.n), sub: `${d.first.label} → ${d.last.label}`, tip: isHe ? 'מספר התקופות המלאות בטווח' : 'Total non-missing observations in the series' },
      { label: isHe ? 'ממוצע / חציון' : 'Mean / Median', val: `${fmt(d.mean)} / ${fmt(d.median)}`, tip: isHe ? 'ממוצע אריתמטי לעומת הערך האמצעי' : 'Arithmetic average vs. middle value (50th percentile)' },
      { label: isHe ? 'סטיית תקן / IQR' : 'SD / IQR', val: `${fmt(d.sd)} / ${fmt(d.iqr)}`, tip: isHe ? 'סטיית תקן וטווח בין-רבעוני' : 'Standard deviation and interquartile range (Q3 − Q1)' },
      { label: isHe ? 'מינימום / מקסימום' : 'Min / Max', val: `${fmt(d.min)} / ${fmt(d.max)}`, sub: `${d.minLabel} | ${d.maxLabel}`, tip: isHe ? 'הערכים הנמוך והגבוה ביותר והתקופות שלהם' : 'Lowest and highest observed values with their periods' },
      { label: isHe ? 'צידוד (Skewness)' : 'Skewness', val: fmt(d.skewness, 2), sub: d.outliers.length ? `|Z|≥2: ${d.outliers.length}` : (isHe ? 'ללא חריגי |Z|≥2' : 'No |Z|≥2 outliers'), tip: isHe ? '0 = סימטרי; חיובי = זנב ימני ארוך' : '0 = symmetric; positive = right tail; negative = left tail' },
      { label: isHe ? 'מגמת OLS' : 'OLS Trend', val: trSlope, tip: isHe ? 'שינוי ממוצע לתקופה לפי מגמה ליניארית. ערך p מבוסס על טעויות תקן ניואי–וסט' : 'Average change per period from a linear trend. The p-value uses Newey–West errors, which allow for correlation over time' }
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
    const pairs = rx.filter(r => mapY.has(r.key)).map(r => ({ key: r.key, label: r.label, x: r.val, y: mapY.get(r.key) }));
    const res = M.bivariateOLS(pairs);
    if (res.error) return clearStage(root, t.msg.noOverlap);
    // Time series: robust errors, no stars when residuals are correlated, and a check on changes.
    const isTime = st.axis !== 'CITY';
    const serial = isTime && res.durbinWatson !== null && res.durbinWatson < 1.5;
    const pUse = isTime ? res.pSlopeHac : res.pSlope, seUse = isTime ? res.seSlopeHac : res.seSlope;
    const tUse = isTime ? res.tSlopeHac : res.tSlope;
    const loUse = isTime ? res.ciLoHac : res.ciLo, hiUse = isTime ? res.ciHiHac : res.ciHi;
    const stars = serial ? '' : M.sigStars(pUse);
    const chg = isTime ? M.changesOLS(pairs) : null;
    const dsX = getDs(st, st.biv.dsX), dsY = getDs(st, st.biv.dsY);
    const lblX = seriesLabel(st, st.biv.dsX, st.biv.colX), lblY = seriesLabel(st, st.biv.dsY, st.biv.colY);
    u.statusEl.style.display = 'none';
    u.eqEl.style.display = 'block';
    const srcs = [...new Set([st.lang === 'he' ? dsX?.source_he : dsX?.source_en, st.lang === 'he' ? dsY?.source_he : dsY?.source_en].filter(Boolean))];
    u.srcEl.textContent = (st.lang === 'he' ? 'מקור: ' : 'Sources: ') + srcs.join(' · ');
    u.eqEl.innerHTML = `<strong>OLS:</strong> Y = ${fmt(res.intercept, 3)} ${res.slope >= 0 ? '+' : '−'} ${fmt(Math.abs(res.slope), 4)}·X &nbsp;|&nbsp; 95% CI: [${fmt(loUse, 4)}, ${fmt(hiUse, 4)}] &nbsp;|&nbsp; <strong>t</strong> = ${fmt(tUse, 2)}, <strong>p</strong> = ${fmtP(pUse)} <span class="idh-q-sig">${stars}</span>`;
    const isHe = st.lang === 'he';
    if (serial) u.eqEl.innerHTML += `<div class="idh-q-warn">${isHe ? 'אזהרה: השאריות מתואמות לאורך זמן (דרבין–ווטסון נמוך מ-1.5). ייתכן ששתי הסדרות רק עולות או יורדות יחד. בדקו את המתאם בין השינויים.' : 'Warning: residuals are correlated over time (Durbin–Watson below 1.5). The two series may only be trending together. Check the correlation of changes.'}</div>`;
    const isCross = st.axis === 'CITY';
    setKPIs(u, [
      { label: isHe ? 'תצפיות (n / df)' : 'Observations (n / df)', val: `${res.n} (${res.df})`, tip: isHe ? 'מספר התצפיות החופפות ודרגות החופש' : 'Overlapping observations (n) and residual degrees of freedom (df)' },
      { label: isHe ? 'מתאם פירסון (r)' : 'Pearson r', val: `${res.r >= 0 ? '+' : ''}${fmt(res.r, 3)}`, sub: `p = ${fmtP(pUse)} ${stars}`, tip: isHe ? 'מתאם ליניארי (−1 עד +1) ומובהקות p' : 'Linear correlation (−1 to +1): strength and direction of a linear relationship' },
      ...(isTime ? [{ label: isHe ? 'מתאם בין השינויים (Δ)' : 'r of changes (Δ)', val: chg && !chg.error ? `${chg.r >= 0 ? '+' : ''}${fmt(chg.r, 3)}` : '—', sub: chg && !chg.error ? `p = ${fmtP(chg.pSlopeHac)}, n = ${chg.n}` : '', tip: isHe ? 'המתאם בין השינוי מתקופה לתקופה בשתי הסדרות. אם הוא קרוב ל-0, המתאם ברמות נובע ככל הנראה ממגמה משותפת' : 'Correlation of period-to-period changes. If it is near 0, the correlation in levels probably reflects a shared trend' }] : []),
      { label: isHe ? 'מתאם ספירמן (ρ)' : 'Spearman ρ', val: `${res.spearmanRho >= 0 ? '+' : ''}${fmt(res.spearmanRho, 3)}`, sub: `p = ${fmtP(res.pSpear)}`, tip: isHe ? 'מתאם דרגות — עמיד לחריגים' : 'Rank-order correlation robust to outliers and non-linear curves' },
      { label: isHe ? 'R² / R² מתואם' : 'R² / Adj. R²', val: `${fmt(res.r2, 3)} / ${fmt(res.adjR2, 3)}`, tip: isHe ? 'שיעור השונות ב-Y שמוסבר על ידי X (0 עד 1)' : 'Share of Y variance explained by X (0 to 1); Adjusted R² penalizes complexity' },
      { label: 'RMSE', val: fmt(res.rmse, 3), tip: isHe ? 'שורש ממוצע ריבועי השגיאות ביחידות Y' : 'Root Mean Squared Error: typical prediction error in units of Y' },
      { label: isHe ? 'דרבין–ווטסון (DW)' : 'Durbin–Watson (DW)', val: isCross ? 'N/A' : fmt(res.durbinWatson, 2), sub: isCross ? (isHe ? 'חתך רוחב' : 'Cross-section') : '', tip: isCross ? (isHe ? 'אינו רלוונטי לנתוני חתך רוחב (ערים ללא סדר זמן)' : 'Not applicable to unordered cross-sectional data (cities)') : (isHe ? '≈2 תקין; <1.5 מצביע על מתאם עצמי בשאריות' : 'Tests residual serial correlation (0–4): ≈2 ideal, <1.5 positive autocorrelation') }
    ]);
    const th = getTheme(root), ch = ensureChart(root, u.chartEl);
    if (ch) {
      if (st.biv.view === 'lag') {
        const maxLag = Math.min(6, Math.floor(pairs.length / 3));
        const ccf = M.crossCorrelation(pairs, Math.max(2, maxLag));
        ch.setOption({ backgroundColor: 'transparent', animationDuration: 260, tooltip: { trigger: 'axis', confine: true, backgroundColor: th.tipBg, borderColor: th.border, textStyle: { color: th.text } }, grid: { top: 24, left: 16, right: 20, bottom: 34, containLabel: true }, xAxis: { type: 'category', data: ccf.map(c => `Lag ${c.lag >= 0 ? '+' : ''}${c.lag}`), axisLabel: { color: th.muted } }, yAxis: { type: 'value', min: -1, max: 1, axisLabel: { color: th.muted }, splitLine: { lineStyle: { color: th.grid } } }, series: [{ type: 'bar', barMaxWidth: 30, data: ccf.map(c => ({ value: c.r !== null ? +c.r.toFixed(3) : 0, itemStyle: { color: (c.p !== null && c.p < 0.05) ? COLOR_B : COLOR_A } })) }] }, true);
      } else {
        ch.setOption({ backgroundColor: 'transparent', animationDuration: 260, tooltip: { trigger: 'item', confine: true, backgroundColor: th.tipBg, borderColor: th.border, textStyle: { color: th.text } }, grid: { top: 40, left: 16, right: 24, bottom: 44, containLabel: true }, xAxis: { type: 'value', scale: true, name: lblX, nameLocation: 'middle', nameGap: 28, nameTextStyle: { color: COLOR_A, fontSize: 11.5 }, axisLabel: { color: th.muted }, splitLine: { lineStyle: { color: th.grid } } }, yAxis: { type: 'value', scale: true, name: lblY, nameGap: 14, nameTextStyle: { color: COLOR_B, fontSize: 11.5, align: 'left' }, axisLabel: { color: th.muted }, splitLine: { lineStyle: { color: th.grid } } }, series: [{ name: 'Observed', type: 'scatter', symbolSize: pairs.length <= 28 ? 10 : 7, itemStyle: { color: COLOR_A, opacity: 0.85 }, data: pairs.map(p => ({ value: [p.x, p.y], name: p.label })) }, { name: 'OLS Fit', type: 'line', showSymbol: false, silent: true, lineStyle: { color: COLOR_B, width: 2.2 }, data: res.band.map(b => [b.x, +b.yhat.toFixed(4)]) }, { name: '95% CI Upper', type: 'line', showSymbol: false, silent: true, lineStyle: { color: COLOR_B, width: 1, type: 'dashed', opacity: 0.55 }, data: res.band.map(b => [b.x, +b.hi.toFixed(4)]) }, { name: '95% CI Lower', type: 'line', showSymbol: false, silent: true, lineStyle: { color: COLOR_B, width: 1, type: 'dashed', opacity: 0.55 }, data: res.band.map(b => [b.x, +b.lo.toFixed(4)]) }] }, true);
      }
      resizeChart(root);
    }
    setTable(st, u, `OLS: ${lblY} ~ ${lblX}${isTime ? ` (Newey–West, ${res.hacLags} lags)` : ''}`, ['Term', 'Coef (β)', 'Std. Err', 't-stat', 'p-value', '95% CI'], [['Intercept', fmt(res.intercept, 4), fmt(res.seIntercept, 4), '—', '—', '—'], [esc(lblX), fmt(res.slope, 4), fmt(seUse, 4), fmt(tUse, 2), `${fmtP(pUse)} ${stars}`, `[${fmt(loUse, 3)}, ${fmt(hiUse, 3)}]`]]);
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
    const serial = st.axis !== 'CITY' && res.durbinWatson !== null && res.durbinWatson < 1.5;
    const stars = p => (serial ? '' : M.sigStars(p));
    u.eqEl.style.display = serial ? 'block' : 'none';
    if (serial) u.eqEl.innerHTML = `<div class="idh-q-warn">${st.lang === 'he' ? 'אזהרה: השאריות מתואמות לאורך זמן (דרבין–ווטסון נמוך מ-1.5). ערכי p, F ורווחי הסמך כאן אינם אמינים, ולכן סימוני המובהקות הוסרו.' : 'Warning: residuals are correlated over time (Durbin–Watson below 1.5). The p-values and F-test here are not reliable, so significance stars are not shown.'}</div>`;
    const allIds = [st.ols.dsY, ...st.ols.xs.map(x => x.ds)];
    const srcs = [...new Set(allIds.map(id => { const d = getDs(st, id); return st.lang === 'he' ? d?.source_he : d?.source_en; }).filter(Boolean))];
    u.srcEl.textContent = (st.lang === 'he' ? 'מקור: ' : 'Sources: ') + srcs.join(' · ');
    const isHe = st.lang === 'he';
    const isCross = st.axis === 'CITY';
    setKPIs(u, [
      { label: isHe ? 'תצפיות / מסבירים (n / k)' : 'Observations (n / k)', val: `${res.n} / ${res.k}`, sub: `df = ${res.dfResid}`, tip: isHe ? 'מספר תצפיות מלאות (n), משתנים מסבירים (k) ודרגות חופש' : 'Complete observations (n), number of predictors (k), and residual df' },
      { label: isHe ? 'R² / R² מתואם' : 'R² / Adj. R²', val: `${fmt(res.r2, 3)} / ${fmt(res.adjR2, 3)}`, tip: isHe ? 'שיעור השונות המוסברת; העדיפו R² מתואם להשוואת מודלים' : 'Share of Y variance explained; prefer Adjusted R² when comparing predictor counts' },
      { label: isHe ? 'מבחן F (F-statistic)' : 'F-statistic', val: fmt(res.fStat, 2), sub: `p = ${fmtP(res.fP)} ${stars(res.fP)}`, tip: isHe ? 'בודק אם כל המסבירים יחד מובהקים' : 'Joint significance test of whether all predictors together explain Y' },
      { label: 'AIC / BIC', val: `${fmt(res.aic, 1)} / ${fmt(res.bic, 1)}`, tip: isHe ? 'קריטריוני מידע — נמוך יותר עדיף בהשוואת מודלים על אותו מדגם' : 'Akaike & Bayesian Information Criteria; lower is better on the same n' },
      { label: isHe ? 'דרבין–ווטסון (DW)' : 'Durbin–Watson (DW)', val: isCross ? 'N/A' : fmt(res.durbinWatson, 2), sub: isCross ? (isHe ? 'חתך רוחב' : 'Cross-section') : '', tip: isCross ? (isHe ? 'אינו רלוונטי לנתוני חתך רוחב (ערים ללא סדר זמן)' : 'Not applicable to unordered cross-sectional data (cities)') : (isHe ? '≈2 תקין; <1.5 מצביע על מתאם עצמי בשאריות' : 'Checks residual serial correlation (0–4): ≈2 ideal, <1.5 positive autocorrelation') }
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
          grid: { top: 40, left: 16, right: 24, bottom: 44, containLabel: true },
          xAxis: { type: 'value', scale: true, name: 'Fitted (Ŷ)', nameLocation: 'middle', nameGap: 28, nameTextStyle: { color: COLOR_A, fontSize: 11.5 }, axisLabel: { color: th.muted }, splitLine: { lineStyle: { color: th.grid } } },
          yAxis: { type: 'value', scale: true, name: 'Residual (Y − Ŷ)', nameGap: 14, nameTextStyle: { color: COLOR_B, fontSize: 11.5, align: 'left' }, axisLabel: { color: th.muted }, splitLine: { lineStyle: { color: th.grid } } },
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
      return [name, fmt(c.beta, 4), fmt(c.se, 4), fmt(c.stdBeta, 3), fmt(c.t, 2), `${fmtP(c.p)} <span class="idh-q-sig">${stars(c.p)}</span>`, vifTxt];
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
    const isHe = st.lang === 'he';
    setKPIs(u, [
      { label: isHe ? 'ישויות (n)' : 'Entities (n)', val: String(cs.n), tip: isHe ? 'מספר הישויות בחתך הנוכחי' : 'Total entities included in this cross-sectional slice' },
      { label: isHe ? 'ממוצע / חציון' : 'Mean / Median', val: `${fmt(cs.desc.mean)} / ${fmt(cs.desc.median)}`, tip: isHe ? 'פער גדול ביניהם מעיד על פיזור מוטה' : 'Large gap between mean and median signals a skewed distribution' },
      { label: isHe ? 'מדד ג׳יני (Gini)' : 'Gini Coefficient', val: fmt(cs.gini, 3), tip: isHe ? '0 = שוויון מלא; 1 = ריכוז מלא בישות אחת' : '0 = perfect equality across entities; 1 = one entity holds 100%' },
      { label: isHe ? 'מדד HHI' : 'HHI (0–10,000)', val: fmt(cs.hhi10k, 0), sub: cs.effectiveN ? `Eff. N = ${fmt(cs.effectiveN, 2)}` : '', tip: isHe ? 'מתחת ל-1,500 מבוזר; מעל 2,500 ריכוזי מאוד' : 'Herfindahl–Hirschman Index (0–10,000): <1,500 low, >2,500 highly concentrated' },
      { label: isHe ? 'נתח Top-3 / Top-5' : 'Top-3 / Top-5 Share', val: cs.cr3 !== null ? `${fmt(cs.cr3, 1)}% / ${fmt(cs.cr5, 1)}%` : '—', tip: isHe ? 'הנתח המצטבר של 3 ו-5 הישויות הגדולות ביותר' : 'Combined percentage share held by the largest 3 and 5 entities' },
      { label: isHe ? 'כלל פארטו (80%)' : 'Pareto 80% Count', val: cs.pareto80 !== null ? `${cs.pareto80} of ${cs.n}` : '—', tip: isHe ? 'כמה ישויות מובילות מרכיבות יחד 80% מהסך' : 'How many top-ranked entities account for 80% of the total' }
    ]);
    const th = getTheme(root), ch = ensureChart(root, u.chartEl);
    if (ch) {
      if (st.cs.view === 'hist' || !cs.lorenz.length) {
        ch.setOption({ backgroundColor: 'transparent', animationDuration: 260, tooltip: { trigger: 'axis', confine: true, backgroundColor: th.tipBg, borderColor: th.border, textStyle: { color: th.text } }, grid: { top: 24, left: 16, right: 20, bottom: 42, containLabel: true }, xAxis: { type: 'category', data: cs.histogram.map(b => `${fmt(b.lo, 1)}–${fmt(b.hi, 1)}`), axisLabel: { color: th.muted, fontSize: 10, rotate: 30 } }, yAxis: { type: 'value', axisLabel: { color: th.muted }, splitLine: { lineStyle: { color: th.grid } } }, series: [{ name: 'Count', type: 'bar', itemStyle: { color: COLOR_A, borderRadius: [3, 3, 0, 0] }, data: cs.histogram.map(b => b.count) }] }, true);
      } else {
        ch.setOption({ backgroundColor: 'transparent', animationDuration: 260, tooltip: { trigger: 'axis', confine: true, backgroundColor: th.tipBg, borderColor: th.border, textStyle: { color: th.text } }, legend: { top: 0, textStyle: { color: th.text } }, grid: { top: 52, left: 16, right: 24, bottom: 40, containLabel: true }, xAxis: { type: 'value', min: 0, max: 100, name: 'Cumulative Entities (%)', nameLocation: 'middle', nameGap: 24, axisLabel: { color: th.muted }, splitLine: { lineStyle: { color: th.grid } } }, yAxis: { type: 'value', min: 0, max: 100, name: 'Cumulative Share (%)', nameGap: 12, nameTextStyle: { align: 'left', color: th.muted, fontSize: 11 }, axisLabel: { color: th.muted }, splitLine: { lineStyle: { color: th.grid } } }, series: [{ name: 'Equality Line', type: 'line', showSymbol: false, lineStyle: { type: 'dashed', color: th.muted, width: 1.5 }, data: [[0, 0], [100, 100]] }, { name: `Lorenz (Gini = ${fmt(cs.gini, 3)})`, type: 'line', showSymbol: false, lineStyle: { color: COLOR_B, width: 2.5 }, areaStyle: { color: 'rgba(122,28,46,0.12)' }, data: cs.lorenz.map(p => [+p.popPct.toFixed(2), +p.valPct.toFixed(2)]) }] }, true);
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

  function closeStudio(root, showChooser = true) {
    const st = getState(root);
    st.active = false;
    resetState(root);
    syncUrl(st);
    root.querySelector('.idh-pane-quant')?.classList.add('idh-pane-hidden');
    root.querySelectorAll('.idh-lab-mode-btn.is-quant-tab').forEach(btn => btn.classList.remove('is-active'));
    if (showChooser) {
      root.querySelector('.idh-pane-chooser')?.classList.remove('idh-pane-hidden');
    }
  }

  function jumpToHostMode(root, targetMode) {
    closeStudio(root, false);
    const hostBtn = Array.from(root.querySelectorAll('.idh-lab-mode-tabs button:not(.is-quant-tab)')).find(btn => {
      const dm = (btn.dataset.mode || '').toLowerCase();
      const txt = (btn.textContent || '').toLowerCase();
      if (targetMode === 'compare') return dm === 'compare' || /compare|השווא/.test(txt);
      if (targetMode === 'explore') return dm === 'explore' || /explore|חקיר|פילוח|חיתוך/.test(txt);
      return dm === 'chooser' || /switch|back|החלפ|חזרה/.test(txt);
    });
    if (hostBtn && hostBtn.offsetParent !== null) {
      hostBtn.click();
    } else {
      const cards = Array.from(root.querySelectorAll('.idh-choice-card:not(.is-quant)'));
      const targetCard = targetMode === 'compare' ? cards[0] : (targetMode === 'explore' ? cards[1] : null);
      if (targetCard) {
        root.querySelector('.idh-pane-chooser')?.classList.remove('idh-pane-hidden');
        targetCard.click();
      } else {
        root.querySelector('.idh-pane-chooser')?.classList.remove('idh-pane-hidden');
      }
    }
    const paneSel = targetMode === 'compare' ? '.idh-pane-compare' : (targetMode === 'explore' ? '.idh-pane-explore' : '.idh-pane-chooser');
    root.querySelector(paneSel)?.classList.remove('idh-pane-hidden');
    requestAnimationFrame(() => window.dispatchEvent(new Event('resize')));
  }

  document.addEventListener('click', (e) => {
    const card = e.target.closest('.idh-choice-card.is-quant');
    if (card) {
      const root = card.closest('.idh-lab');
      if (root) { e.preventDefault(); e.stopPropagation(); openStudio(root); }
      return;
    }
    const quantTab = e.target.closest('.idh-lab-mode-tabs .idh-lab-mode-btn.is-quant-tab');
    if (quantTab) {
      const root = quantTab.closest('.idh-lab');
      if (root) { e.preventDefault(); e.stopPropagation(); openStudio(root); }
      return;
    }
    const navPill = e.target.closest('.idh-pane-quant [data-qnav]');
    if (navPill) {
      const root = navPill.closest('.idh-lab');
      if (root) {
        e.preventDefault();
        const mode = navPill.dataset.qnav;
        if (mode !== 'quant') jumpToHostMode(root, mode);
      }
      return;
    }
    const subBtn = e.target.closest('.idh-pane-quant [data-qsub]');
    if (subBtn) {
      const root = subBtn.closest('.idh-lab');
      if (root) { e.preventDefault(); openStudio(root, subBtn.dataset.qsub); }
      return;
    }
    const resetBtn = e.target.closest('.idh-q-reset-btn');
    if (resetBtn) {
      const root = resetBtn.closest('.idh-lab');
      if (root) {
        e.preventDefault();
        const st = getState(root);
        const curSub = st.sub;
        resetState(root);
        st.sub = curSub;
        syncUrl(st);
        renderAll(root);
      }
      return;
    }
    const guideBtn = e.target.closest('.idh-q-guide-btn');
    if (guideBtn) {
      const root = guideBtn.closest('.idh-lab');
      if (root) { e.preventDefault(); openGuideModal(root, getState(root)); }
      return;
    }
    const backBtn = e.target.closest('.idh-q-back-pill');
    if (backBtn) {
      const root = backBtn.closest('.idh-lab');
      if (root) { e.preventDefault(); closeStudio(root, true); }
      return;
    }
    const modeBtn = e.target.closest('.idh-lab-mode-tabs button:not(.is-quant-tab)');
    if (modeBtn) {
      const root = modeBtn.closest('.idh-lab');
      if (root && getState(root).active) {
        const txt = (modeBtn.textContent || '').toLowerCase();
        const dm = (modeBtn.dataset.mode || '').toLowerCase();
        const isSwitch = dm === 'chooser' || /switch|back|החלפ|חזרה/.test(txt);
        closeStudio(root, isSwitch);
        if (!isSwitch) {
          const isCmp = dm === 'compare' || /compare|השווא/.test(txt);
          const paneSel = isCmp ? '.idh-pane-compare' : '.idh-pane-explore';
          modeBtn.closest('.idh-lab-mode-tabs')?.querySelectorAll('button').forEach(b => b.classList.toggle('is-active', b === modeBtn));
          root.querySelector(paneSel)?.classList.remove('idh-pane-hidden');
          requestAnimationFrame(() => window.dispatchEvent(new Event('resize')));
        }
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
    ensureModeTab(root);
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
        ensureModeTab(root);
        const st = getState(root);
        const nextLang = isRtl(root) ? 'he' : 'en';
        const langChanged = nextLang !== st.lang;
        if (langChanged) st.lang = nextLang;
        if (st.active) {
          const hostRevealed = Array.from(root.querySelectorAll('.idh-pane-chooser, .idh-pane-compare, .idh-pane-explore'))
            .some(el => !el.classList.contains('idh-pane-hidden'));
          if (hostRevealed) {
            closeStudio(root, false);
            return;
          }
          const hadPane = !!root.querySelector('.idh-pane-quant');
          if (!hadPane || langChanged) {
            openStudio(root);
          }
        }
      });
    });
    mo.observe(root, { attributes: true, attributeFilter: ['dir'], childList: true });
    root.querySelectorAll('.idh-pane-chooser, .idh-pane-compare, .idh-pane-explore').forEach(p => {
      mo.observe(p, { attributes: true, attributeFilter: ['class'] });
    });
    root.querySelectorAll('.idh-lab-mode-tabs').forEach(bar => {
      if (!bar.closest('.idh-pane-quant')) {
        mo.observe(bar, { attributes: true, attributeFilter: ['class', 'style'], childList: true, subtree: true });
      }
    });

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
