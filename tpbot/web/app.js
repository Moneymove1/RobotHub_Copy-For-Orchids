/* TraderPro — interface. Un fichier, sans dépendance hormis la bibliothèque de graphiques. */
(function () {
  'use strict';
  const LC = window.LightweightCharts, TOKEN = window.TP_TOKEN;
  const $ = (s, r) => (r || document).querySelector(s), $$ = (s, r) => Array.from((r || document).querySelectorAll(s));
  const esc = (s) => String(s == null ? '' : s).replace(/[&<>"]/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c]));
  const nf = (n, d = 2) => n == null || isNaN(n) ? '—' : (n < 0 ? '−' : '') + Math.abs(n).toFixed(d).replace(/\B(?=(\d{3})+(?!\d))/g, '\u202f');
  const sg = (n, d = 2) => n == null || isNaN(n) ? '—' : (n > 0 ? '+' : '') + nf(n, d);
  const cls = (n) => n > 1e-9 ? 'up' : n < -1e-9 ? 'down' : '';
  const p2 = (n) => (n < 10 ? '0' : '') + n;
  const MON = ['janv.', 'févr.', 'mars', 'avr.', 'mai', 'juin', 'juil.', 'août', 'sept.', 'oct.', 'nov.', 'déc.'];
  const MONTH = ['Janvier', 'Février', 'Mars', 'Avril', 'Mai', 'Juin', 'Juillet', 'Août', 'Septembre', 'Octobre', 'Novembre', 'Décembre'];
  const DAYS = ['lun.', 'mar.', 'mer.', 'jeu.', 'ven.', 'sam.', 'dim.'];
  const when = (t) => { const d = new Date(t * 1000); return `${d.getUTCDate()} ${MON[d.getUTCMonth()]} ${String(d.getUTCFullYear()).slice(2)} ${p2(d.getUTCHours())}:${p2(d.getUTCMinutes())}`; };
  const hm = (t) => { const d = new Date(t * 1000); return `${p2(d.getUTCHours())}:${p2(d.getUTCMinutes())}`; };
  const dur = (s) => s < 3600 ? Math.round(s / 60) + ' min' : s < 86400 ? Math.floor(s / 3600) + ' h ' + p2(Math.round(s % 3600 / 60)) : (s / 86400).toFixed(1) + ' j';
  const side = (s) => s === 'buy' ? '<span class="up">Achat</span>' : '<span class="down">Vente</span>';
  const css = (n) => getComputedStyle(document.documentElement).getPropertyValue(n).trim();
  const TITLES = { cockpit: 'Cockpit', terminal: 'Terminal', positions: 'Positions', journal: 'Journal de trades', performance: 'Performance', strategies: 'Stratégies', lab: 'Laboratoire', market: 'Marché',
    calendar: 'Annonces économiques', risk: 'Garde-fous', connection: 'Connexion MT5', logs: 'Événements', settings: 'Réglages' };
  const D = { st: null, stats: null, lab: null, market: null, cal: null, settings: null, view: 'cockpit', days: 0, tf: 60, tfUser: false, calMonth: null, logF: 'tous', jF: 'tous', built: {} };
  const charts = [];

  // ---------- réseau
  async function get(path) { const r = await fetch('/api/' + path); return r.json(); }
  let toastT = 0;
  function toast(msg, err) { const t = $('#toast'); t.textContent = msg; t.className = 'toast' + (err ? ' err' : ''); t.hidden = false; clearTimeout(toastT); toastT = setTimeout(() => { t.hidden = true; }, 5200); }
  async function post(name, body) {
    try {
      const r = await fetch('/api/' + name, { method: 'POST', headers: { 'Content-Type': 'application/json', 'X-Token': TOKEN }, body: JSON.stringify(body || {}) });
      const j = await r.json();
      if (!j.ok) toast(j.error || 'Action refusée', true);
      await tick(true);
      return j;
    } catch (e) { toast('Le serveur local ne répond pas', true); return { ok: false }; }
  }

  // ---------- graphiques
  function theme() {
    return { layout: { background: { type: 'solid', color: 'transparent' }, textColor: css('--fg-3'), fontFamily: css('--mono'), fontSize: 11 },
      grid: { vertLines: { color: css('--line') }, horzLines: { color: css('--line') } },
      rightPriceScale: { borderColor: css('--line') }, timeScale: { borderColor: css('--line'), timeVisible: true, secondsVisible: false },
      crosshair: { mode: LC.CrosshairMode.Normal, vertLine: { color: css('--fg-3'), labelBackgroundColor: css('--panel-3') }, horzLine: { color: css('--fg-3'), labelBackgroundColor: css('--panel-3') } } };
  }
  function mkChart(el, extra) { const c = LC.createChart(el, Object.assign({ autoSize: true }, theme(), extra || {})); charts.push({ c, recolor: [] }); return c; }
  function onTheme(c, fn) { const e = charts.find((x) => x.c === c); e.recolor.push(fn); fn(); }
  function retheme() { charts.forEach((e) => { e.c.applyOptions(theme()); e.recolor.forEach((f) => f()); }); }
  const uniq = (pts) => { const out = []; let last = -1; for (const p of pts) { if (p.time > last) { out.push(p); last = p.time; } else if (out.length) out[out.length - 1] = Object.assign({}, p, { time: last }); } return out; };

  // ---------- gabarits
  const P = (c, title, meta, body, extra) => `<div class="p ${c}"><header><h2>${title}</h2>${meta || ''}</header><div class="b ${extra || ''}">${body}</div></div>`;
  const empty = (a, b) => `<div class="empty"><b>${a}</b>${b || ''}</div>`;
  const kv = (rows) => `<dl class="kv">${rows.map(([k, v]) => `<dt>${k}</dt><dd>${v}</dd>`).join('')}</dl>`;
  const hbar = (label, frac, val, c) => `<div class="hbar"><span title="${esc(label)}">${esc(label)}</span><div class="meter ${c || ''}"><i style="width:${Math.max(0, Math.min(100, frac * 100))}%"></i></div><b class="${c === 'up' ? 'up' : c === 'down' ? 'down' : ''}">${val}</b></div>`;
  const tstat = (s) => !s || s.r == null ? '<span class="dim">—</span>' : `<span class="${cls(s.r)}">${sg(s.r, 2)} R</span> <span class="dim">· ${s.n} · t ${sg(s.t, 1)}</span>`;
  const stratName = (r) => `${esc(r.label)} <span class="dim">${esc(Object.entries(r.params || {}).map(([k, v]) => k + ' ' + v).join(', '))}</span>`;
  const stratTags = (r) => `<span class="badge">${esc(r.tf)}</span> <span class="badge">${esc(r.exit)}</span>${r.dir === 'achat seul' ? ' <span class="badge acc">achat seul</span>' : ''}${r.htf ? ' <span class="badge acc">tendance jour</span>' : ''}${r.session ? ' <span class="badge">7 h à 21 h</span>' : ''}`;

  // ================= VUES =================
  const V = {};

  V.cockpit = {
    build(el) {
      el.innerHTML = `<div class="row" style="margin-bottom:12px"><div class="seg" id="ckDays"><button data-d="0">Tout</button><button data-d="90">90 jours</button><button data-d="30">30 jours</button><button data-d="7">7 jours</button></div><span class="dim mono" id="ckSpan" style="font-size:12px"></span></div>
      <div class="g">
        <div class="p hero c12"><div class="kpis" id="ckKpi"></div></div>
        <div class="p c8"><header><h2>Fonds du compte</h2><span class="meta" id="ckEqMeta"></span></header><div class="b flush" style="height:290px"><div class="chart" id="ckEq"></div></div></div>
        <div class="p c4"><header><h2>Décision en cours</h2><span id="ckStatus"></span></header><div class="b stack" id="ckDec"></div></div>
        <div class="p c8"><header><h2>Calendrier des résultats</h2><div class="row"><button class="btn sm" id="calPrev" aria-label="Mois précédent">‹</button><span class="meta" id="calLabel" style="min-width:108px;text-align:center"></span><button class="btn sm" id="calNext" aria-label="Mois suivant">›</button></div></header><div class="b fill"><div class="cal" id="ckCal"></div></div></div>
        <div class="c4 stack">
          <div class="p"><header><h2>Garde-fous</h2><span class="meta" id="ckGuardMeta"></span></header><div class="b stack" id="ckGuards"></div></div>
          <div class="p"><header><h2>Prochaines annonces</h2><span class="meta">USD</span></header><div class="b flush"><ul class="events" id="ckNews"></ul></div></div>
        </div>
        <div class="p c4"><header><h2>Issues des trades</h2><span class="meta" id="ckOutMeta"></span></header><div class="b" id="ckOut"></div></div>
        <div class="p c4"><header><h2>Répartition en R</h2><span class="meta" id="ckRMeta"></span></header><div class="b" id="ckR"></div></div>
        <div class="p c4"><header><h2>Résultat par jour</h2><span class="meta" id="ckDayMeta"></span></header><div class="b"><div class="vbars" id="ckDaily"></div></div></div>
      </div>`;
      $('#ckDays').addEventListener('click', (e) => { const b = e.target.closest('button'); if (b) { D.days = Number(b.dataset.d); loadStats(); } });
      $('#calPrev').addEventListener('click', () => { shiftMonth(-1); }); $('#calNext').addEventListener('click', () => { shiftMonth(1); });
      this.chart = mkChart($('#ckEq'), { handleScroll: false, handleScale: false });
      this.area = this.chart.addAreaSeries({ lineWidth: 2, priceLineVisible: false });
      onTheme(this.chart, () => this.area.applyOptions({ lineColor: css('--acc'), topColor: css('--acc-soft'), bottomColor: 'transparent' }));
    },
    render() {
      const s = D.st && D.st.snap, st = D.stats || {}, cur = s ? s.account.currency : '';
      $$('#ckDays button').forEach((b) => b.classList.toggle('on', Number(b.dataset.d) === D.days));
      const k = (label, val, sub, c) => `<div class="kpi"><span>${label}</span><b class="${c || ''}">${val}</b><small>${sub || '&nbsp;'}</small></div>`;
      $('#ckKpi').innerHTML = k('Résultat net', st.n ? sg(st.net) : '—', st.n ? `${st.n} trades · ${cur}` : 'aucun trade fermé', st.n ? cls(st.net) : '') +
        k('Taux de réussite', st.n ? nf(st.win_rate, 1) + ' %' : '—', st.n ? `${st.wins} G · ${st.losses} P · ${st.flat} nuls` : '') +
        k('Facteur de profit', st.n ? nf(st.profit_factor) : '—', st.n ? 'gains ÷ pertes' : '') +
        k('Gain / perte moyens', st.n && st.payoff ? nf(st.payoff) + ' ×' : '—', st.n ? `${nf(st.avg_win)} / ${nf(st.avg_loss)}` : '') +
        k('Espérance par trade', st.n ? sg(st.avg_r, 2) + ' R' : '—', st.n ? `${sg(st.expectancy)} ${cur}` : '', st.n ? cls(st.avg_r) : '') +
        k('Recul maximal', st.n ? nf(st.max_dd) : '—', st.n ? `pire série : ${st.max_losing_streak} pertes` : '') +
        k('Fonds', s ? nf(s.account.equity) : '—', s ? `solde ${nf(s.account.balance)} ${cur}` : 'non connecté');
      const eq = uniq((st.equity || []).map((p) => ({ time: p[0], value: p[1] })));
      this.area.setData(eq); if (eq.length) this.chart.timeScale().fitContent();
      $('#ckEqMeta').textContent = eq.length ? `${when(eq[0].time)} → ${when(eq[eq.length - 1].time)}` : 'en attente de connexion';
      $('#ckSpan').textContent = st.n ? `${st.trading_days} jours tradés · ${st.green_days} positifs` : '';
      // décision
      const a = s && s.analysis, thr = a ? a.seuil : 70, sp = D.st ? D.st.strategy : null;
      $('#ckStatus').innerHTML = sp ? `<span class="badge ${sp.status === 'validée' ? 'up' : 'warn'}">${esc(sp.status)}</span>` : '';
      $('#ckDec').innerHTML = a ? `<div><div class="decision ${a.signal === 'buy' ? 'up' : a.signal === 'sell' ? 'down' : 'dim'}">${a.signal === 'buy' ? 'ACHAT' : a.signal === 'sell' ? 'VENTE' : 'ATTENTE'}</div><p class="soft" style="margin-top:6px;font-size:13px">${esc(a.raison.charAt(0).toUpperCase() + a.raison.slice(1))}</p></div>
        <p style="font-size:13px">${esc(sp.label)}</p>${kv([['Dernière bougie', when(a.bar)], ['Prix', nf(a.close)]])}
        <div><div class="kv"><dt>Lecture du marché, côté achat</dt><dd>${a.long.total} / 100</dd></div><div class="meter up" style="margin-top:6px"><i style="width:${a.long.total}%"></i><em style="left:${thr}%"></em></div></div>
        <div><div class="kv"><dt>Lecture du marché, côté vente</dt><dd>${a.short.total} / 100</dd></div><div class="meter down" style="margin-top:6px"><i style="width:${a.short.total}%"></i><em style="left:${thr}%"></em></div></div>`
        : empty('Aucune analyse en cours', 'Connecte un compte MT5 ou lance la simulation dans « Connexion MT5 ».');
      // garde-fous
      const r = s && s.risk;
      if (r) {
        const g = (label, used, max, txt) => { const f = max ? used / max : 0; return `<div><div class="kv"><dt>${label}</dt><dd>${txt}</dd></div><div class="meter ${f >= 1 ? 'down' : f >= .66 ? 'warn' : ''}" style="margin-top:6px"><i style="width:${Math.min(100, f * 100)}%"></i></div></div>`; };
        $('#ckGuards').innerHTML = g('Perte du jour', Math.max(0, -r.day_pnl), r.day_limit, `${nf(Math.max(0, -r.day_pnl))} / ${nf(r.day_limit)}`) + g('Opérations du jour', r.day_trades, r.max_trades_day, `${r.day_trades} / ${r.max_trades_day}`) + g('Recul depuis le sommet', r.dd_pct, r.max_dd_pct, `${nf(r.dd_pct, 1)} % / ${nf(r.max_dd_pct, 0)} %`);
        $('#ckGuardMeta').textContent = s.killed ? 'coupe-circuit déclenché' : s.can_trade ? 'ordres autorisés' : 'ordres bloqués';
      } else $('#ckGuards').innerHTML = empty('Non connecté');
      renderCal(); renderOutcomes(); renderNews($('#ckNews'), 5);
    },
  };
  function shiftMonth(d) { const m = D.calMonth; const x = new Date(Date.UTC(m[0], m[1] + d, 1)); D.calMonth = [x.getUTCFullYear(), x.getUTCMonth()]; renderCal(); }
  function renderCal() {
    const el = $('#ckCal'); if (!el) return;
    const daily = (D.stats && D.stats.daily) || {}, keys = Object.keys(daily);
    if (!D.calMonth) { const ref = keys.length ? keys[keys.length - 1] : new Date().toISOString().slice(0, 10); D.calMonth = [Number(ref.slice(0, 4)), Number(ref.slice(5, 7)) - 1]; D.calAuto = keys.length; }
    else if (D.calAuto !== undefined && keys.length && D.calAuto === 0) { const ref = keys[keys.length - 1]; D.calMonth = [Number(ref.slice(0, 4)), Number(ref.slice(5, 7)) - 1]; D.calAuto = keys.length; }
    const [y, m] = D.calMonth; $('#calLabel').textContent = `${MONTH[m]} ${y}`;
    const first = new Date(Date.UTC(y, m, 1)), start = new Date(first); start.setUTCDate(1 - ((first.getUTCDay() + 6) % 7));
    const today = D.st && D.st.snap ? new Date(D.st.snap.now * 1000).toISOString().slice(0, 10) : '';
    let h = DAYS.map((d) => `<div class="hd">${d}</div>`).join('') + '<div class="hd">Semaine</div>';
    for (let w = 0; w < 6; w++) {
      let wk = 0, wn = 0, row = '';
      for (let i = 0; i < 7; i++) {
        const d = new Date(start); d.setUTCDate(start.getUTCDate() + w * 7 + i);
        const key = d.toISOString().slice(0, 10), v = daily[key], out = d.getUTCMonth() !== m;
        if (v && !out) { wk += v.pnl; wn += v.n; }
        row += `<div class="${out ? 'out' : ''} ${v && !out ? (v.pnl > 0 ? 'pos' : v.pnl < 0 ? 'neg' : '') : ''} ${key === today ? 'today' : ''}"><span class="d">${d.getUTCDate()}</span>${v && !out ? `<span class="v ${cls(v.pnl)}">${sg(v.pnl, 0)}</span><span class="dim">${v.n} trade${v.n > 1 ? 's' : ''}</span>` : ''}</div>`;
      }
      if (w === 5 && new Date(start.getTime() + 35 * 864e5).getUTCMonth() !== m) break;
      h += row + `<div><span class="d">S${w + 1}</span><span class="v ${cls(wk)}">${wn ? sg(wk, 0) : '—'}</span><span class="dim">${wn ? wn + ' trade' + (wn > 1 ? 's' : '') : ''}</span></div>`;
    }
    el.innerHTML = h;
  }
  function renderOutcomes() {
    const st = D.stats || {};
    const out = $('#ckOut'), rd = $('#ckR'), dl = $('#ckDaily'); if (!out) return;
    if (!st.n) { out.innerHTML = rd.innerHTML = empty('Aucun trade fermé'); dl.innerHTML = ''; return; }
    const by = Object.entries(st.by_reason).sort((a, b) => b[1].n - a[1].n), mx = Math.max(...by.map((x) => x[1].n));
    out.innerHTML = by.map(([k, v]) => hbar(k.charAt(0).toUpperCase() + k.slice(1), v.n / mx, `${v.n} · ${sg(v.pnl, 0)}`, v.pnl > 0 ? 'up' : v.pnl < 0 ? 'down' : '')).join('');
    $('#ckOutMeta').textContent = `${st.n} fermés`;
    const mr = Math.max(...st.r_dist.map((x) => x.n), 1);
    rd.innerHTML = st.r_dist.map((x) => hbar(x.label, x.n / mr, String(x.n), x.neg ? 'down' : 'up')).join('');
    $('#ckRMeta').textContent = `total ${sg(st.total_r, 1)} R`;
    const days = Object.entries(st.daily).slice(-48), md = Math.max(...days.map((x) => Math.abs(x[1].pnl)), 1);
    dl.innerHTML = days.map(([k, v]) => `<div title="${k} : ${sg(v.pnl)}"><i class="${v.pnl < 0 ? 'neg' : v.pnl === 0 ? 'zero' : ''}" style="height:${Math.max(2, Math.abs(v.pnl) / md * 100)}%"></i></div>`).join('');
    $('#ckDayMeta').textContent = `${days.length} derniers jours tradés`;
  }
  function renderNews(el, max) {
    if (!el) return; const c = D.cal;
    if (!c || !c.loaded) { el.innerHTML = `<li class="day">Calendrier en cours de chargement</li>`; return; }
    const hi = c.events.filter((e) => e.impact === 'High' && e.t >= c.now - 3600).slice(0, max);
    el.innerHTML = hi.length ? hi.map((e) => { const m = Math.round((e.t - c.now) / 60); return `<li class="${m < 0 ? 'past' : ''}"><span class="mono">${hm(e.t)}</span><span class="mono dim">${new Date(e.t * 1000).getUTCDate()} ${MON[new Date(e.t * 1000).getUTCMonth()]}</span><span>${esc(e.event)}</span><span class="mono dim">${m < 0 ? 'passée' : m < 90 ? 'dans ' + m + ' min' : m < 2880 ? 'dans ' + Math.round(m / 60) + ' h' : 'dans ' + Math.round(m / 1440) + ' j'}</span></li>`; }).join('') : '<li class="day">Aucune annonce majeure dans les 8 prochains jours</li>';
  }

  V.terminal = {
    build(el) {
      el.innerHTML = `<div class="g">
        <div class="p hero c9"><div class="chartbar"><div class="seg" id="tfSeg">${[[1, 'M1'], [5, 'M5'], [15, 'M15'], [60, 'H1'], [240, 'H4'], [1440, 'J1']].map(([v, l]) => `<button data-tf="${v}">${l}</button>`).join('')}</div>
            <button class="toggle on" data-ind="ema20">MM 20</button><button class="toggle on" data-ind="ema50">MM 50</button><button class="toggle on" data-ind="ema200">MM 200</button><button class="toggle on" data-ind="vol">Volume</button>
            <button class="btn sm" id="tFit">Recentrer</button><div class="legend" id="tLegend"></div></div>
          <div class="chartbox" style="flex:1 1 460px;min-height:460px"><div class="chart" id="tChart"></div></div>
          <div class="chartbox" style="flex:none;height:118px;border-top:1px solid var(--line)"><div class="chart" id="tRsi"></div></div></div>
        <div class="c3 stack">
          <div class="p"><header><h2>Décision</h2><span id="tStatus"></span></header><div class="b stack" id="tDec"></div></div>
          <div class="p"><header><h2>Opération ouverte</h2></header><div class="b stack" id="tOp"></div></div>
          <div class="p"><header><h2>Mesures</h2></header><div class="b" id="tMeas"></div></div>
        </div></div>`;
      const c = this.c = mkChart($('#tChart')), r = this.r = mkChart($('#tRsi'), { handleScroll: false, handleScale: false });
      this.cs = c.addCandlestickSeries({ borderVisible: false, priceLineVisible: true });
      this.vol = c.addHistogramSeries({ priceFormat: { type: 'volume' }, priceScaleId: 'vol', lastValueVisible: false, priceLineVisible: false });
      c.priceScale('vol').applyOptions({ scaleMargins: { top: 0.84, bottom: 0 } });
      const ln = (ch) => ch.addLineSeries({ lineWidth: 1, priceLineVisible: false, lastValueVisible: false, crosshairMarkerVisible: false });
      this.ema = { ema20: ln(c), ema50: ln(c), ema200: ln(c) };
      this.rsi = r.addLineSeries({ lineWidth: 1, priceLineVisible: false, lastValueVisible: true });
      [30, 70].forEach((p) => this.rsi.createPriceLine({ price: p, color: css('--fg-3'), lineWidth: 1, lineStyle: LC.LineStyle.Dotted, axisLabelVisible: false }));
      onTheme(c, () => { this.cs.applyOptions({ upColor: css('--up'), downColor: css('--down'), wickUpColor: css('--up'), wickDownColor: css('--down') }); this.ema.ema20.applyOptions({ color: css('--acc') }); this.ema.ema50.applyOptions({ color: css('--info') }); this.ema.ema200.applyOptions({ color: css('--fg-3') }); this.rsi.applyOptions({ color: css('--acc') }); });
      c.timeScale().subscribeVisibleLogicalRangeChange((rg) => { if (rg) r.timeScale().setVisibleLogicalRange(rg); });
      c.subscribeCrosshairMove((p) => { const b = p && p.seriesData ? p.seriesData.get(this.cs) : null; this.legend(b); });
      $('#tfSeg').addEventListener('click', (e) => { const b = e.target.closest('button'); if (b) { D.tf = Number(b.dataset.tf); D.tfUser = true; this.last = 0; this.load(true); } });
      el.addEventListener('click', (e) => { const t = e.target.closest('[data-ind]'); if (!t) return; t.classList.toggle('on'); const on = t.classList.contains('on'), k = t.dataset.ind; (k === 'vol' ? this.vol : this.ema[k]).applyOptions({ visible: on }); });
      $('#tFit').addEventListener('click', () => c.timeScale().scrollToRealTime());
      this.lines = []; this.last = 0; this.times = [];
    },
    legend(b) { const x = b || this.lastBar; $('#tLegend').innerHTML = x ? `<span>O <b class="mono">${nf(x.open)}</b></span><span>H <b class="mono">${nf(x.high)}</b></span><span>B <b class="mono">${nf(x.low)}</b></span><span>C <b class="mono ${x.close >= x.open ? 'up' : 'down'}">${nf(x.close)}</b></span><span><i style="background:${css('--acc')}"></i>MM 20</span><span><i style="background:${css('--info')}"></i>MM 50</span><span><i style="background:${css('--fg-3')}"></i>MM 200</span>` : ''; },
    async load(full) {
      if (!D.st || !D.st.connected) return;
      let d; try { d = await get(`bars?tf=${D.tf}&n=${full ? 1500 : 400}`); } catch (e) { return; }
      if (!d.t || !d.t.length) return;
      if (d.tf !== D.tf && D.tfUser) { toast(`Unité de temps indisponible ici : affichage en ${d.tf} min`); D.tf = d.tf; D.tfUser = false; }
      $$('#tfSeg button').forEach((b) => b.classList.toggle('on', Number(b.dataset.tf) === D.tf));
      const bars = d.t.map((t, i) => ({ time: t, open: d.o[i], high: d.h[i], low: d.l[i], close: d.c[i] }));
      const volc = (i) => ({ time: d.t[i], value: d.v[i], color: (d.c[i] >= d.o[i] ? css('--up') : css('--down')) + '55' });
      const line = (k) => d.t.map((t, i) => d[k][i] == null ? null : { time: t, value: d[k][i] }).filter(Boolean);
      if (full || !this.last || d.t[0] > this.last) {
        this.cs.setData(bars); this.vol.setData(d.t.map((_, i) => volc(i)));
        for (const k of ['ema20', 'ema50', 'ema200']) this.ema[k].setData(line(k));
        this.rsi.setData(line('rsi')); this.times = d.t.slice();
        if (full) this.c.timeScale().scrollToRealTime();
      } else {
        for (let i = 0; i < d.t.length; i++) { if (d.t[i] < this.last) continue; this.cs.update(bars[i]); this.vol.update(volc(i)); for (const k of ['ema20', 'ema50', 'ema200']) if (d[k][i] != null) this.ema[k].update({ time: d.t[i], value: d[k][i] }); if (d.rsi[i] != null) this.rsi.update({ time: d.t[i], value: d.rsi[i] }); if (d.t[i] > this.last) this.times.push(d.t[i]); }
      }
      this.last = d.t[d.t.length - 1]; this.lastBar = bars[bars.length - 1]; this.legend();
      const snap = (t) => { let lo = 0, hi = this.times.length - 1, a = -1; while (lo <= hi) { const m = (lo + hi) >> 1; if (this.times[m] <= t) { a = m; lo = m + 1; } else hi = m - 1; } return a < 0 ? null : this.times[a]; };
      const marks = []; for (const m of d.marks) { const t = snap(m.t); if (t == null || t < this.times[0]) continue; const buy = m.side === 'buy';
        if (m.kind === 'in') marks.push({ time: t, position: buy ? 'belowBar' : 'aboveBar', color: buy ? css('--up') : css('--down'), shape: buy ? 'arrowUp' : 'arrowDown', text: buy ? 'Achat' : 'Vente' });
        else marks.push({ time: t, position: buy ? 'aboveBar' : 'belowBar', color: m.pnl >= 0 ? css('--up') : css('--down'), shape: 'circle', text: sg(m.r, 1) + ' R' }); }
      marks.sort((a, b) => a.time - b.time); this.cs.setMarkers(marks);
      this.lines.forEach((l) => this.cs.removePriceLine(l)); this.lines = [];
      if (d.levels) for (const [k, col, title] of [['entry', css('--fg-2'), 'Entrée'], ['sl', css('--down'), 'Stop'], ['t1', css('--up'), 'Cible 1'], ['t2', css('--up'), 'Cible 2']])
        this.lines.push(this.cs.createPriceLine({ price: d.levels[k], color: col, lineWidth: 1, lineStyle: LC.LineStyle.Dashed, axisLabelVisible: true, title }));
    },
    render() {
      const s = D.st && D.st.snap; if (!s) { $('#tDec').innerHTML = $('#tOp').innerHTML = $('#tMeas').innerHTML = empty('Non connecté', 'Lance la simulation ou connecte MT5.'); return; }
      const a = s.analysis, sp = D.st.strategy, cur = s.account.currency;
      if (!D.tfUser && D.tf !== s.tf_min) { D.tf = s.tf_min; this.last = 0; this.load(true); }
      $('#tStatus').innerHTML = `<span class="badge ${sp.status === 'validée' ? 'up' : 'warn'}">${esc(sp.status)}</span>`;
      if (a) {
        $('#tDec').innerHTML = `<div class="decision ${a.signal === 'buy' ? 'up' : a.signal === 'sell' ? 'down' : 'dim'}">${a.signal === 'buy' ? 'ACHAT' : a.signal === 'sell' ? 'VENTE' : 'ATTENTE'}</div><p class="soft" style="font-size:13px">${esc(sp.label)}</p>` +
          ['tendance', 'momentum', 'force', 'volume', 'h4'].map((k) => { const lab = { tendance: 'Tendance', momentum: 'Momentum', force: 'Force', volume: 'Volume', h4: 'Tendance de fond' }[k]; return `<div class="hbar" style="grid-template-columns:104px 1fr 1fr 0"><span>${lab}</span><div class="meter up"><i style="width:${a.long[k] * 5}%"></i></div><div class="meter down"><i style="width:${a.short[k] * 5}%"></i></div></div>`; }).join('') +
          kv([['Lecture achat / vente', `<span class="up">${a.long.total}</span> / <span class="down">${a.short.total}</span>`]]);
        $('#tMeas').innerHTML = kv([['Vente / achat', `${nf(s.bid)} / ${nf(s.ask)}`], ['Écart', `${nf(s.spread)} <span class="dim">max ${nf(s.risk.max_spread)}</span>`], ['RSI 14', nf(a.rsi, 1)], ['ADX 14', nf(a.adx, 1)], ['ATR', nf(a.atr)], ['Rang de volatilité', a.vol_rank == null ? '—' : nf(a.vol_rank * 100, 0) + ' %'], ['Annonce', s.news && s.news.blocked ? '<span class="down">fenêtre de blocage</span>' : s.news && s.news.next ? 'dans ' + (s.news.next.in_min < 120 ? s.news.next.in_min + ' min' : Math.round(s.news.next.in_min / 60) + ' h') : '—']]);
      }
      const g = s.groups[0];
      $('#tOp').innerHTML = g ? kv([['Sens et taille', `${side(g.side)} ${nf(g.lots)} lot`], ['Entrée', nf(g.entry)], ['Stop', `<span class="down">${nf(g.sl)}</span>`], ['Cibles', `<span class="up">${nf(g.t1)}</span> · <span class="up">${nf(g.t2)}</span>`], ['Risque engagé', `${nf(g.risk)} ${cur}`], ['Résultat en cours', `<span class="${cls(s.positions.reduce((x, p) => x + p.profit, 0) + g.pnl)}">${sg(s.positions.reduce((x, p) => x + p.profit, 0) + g.pnl)} ${cur}</span>`]]) + '<button class="btn danger" data-act="close_all">Fermer l\'opération</button>' : empty('Aucune opération ouverte', 'Le système attend un signal.');
    },
  };

  V.positions = {
    build(el) { el.innerHTML = `<div class="g"><div class="p c9"><header><h2>Positions ouvertes</h2><span class="meta" id="poMeta"></span></header><div class="b flush tw" id="poTable"></div></div><div class="p c3"><header><h2>Exposition</h2></header><div class="b stack" id="poExp"></div></div></div>`; },
    render() {
      const s = D.st && D.st.snap; if (!s) { $('#poTable').innerHTML = empty('Non connecté'); $('#poExp').innerHTML = ''; return; }
      const ps = s.positions, cur = s.account.currency, a = s.account;
      $('#poMeta').textContent = ps.length ? `${ps.length} position${ps.length > 1 ? 's' : ''}` : '';
      $('#poTable').innerHTML = ps.length ? `<table><thead><tr><th>Ticket</th><th>Sens</th><th class="n">Lots</th><th class="n">Entrée</th><th class="n">Stop</th><th class="n">Cible</th><th>Rôle</th><th>Ouverte</th><th class="n">Résultat</th></tr></thead><tbody>${ps.map((p) => `<tr><td class="n" style="text-align:left">#${p.ticket}</td><td>${side(p.side)}</td><td class="n">${nf(p.volume)}</td><td class="n">${nf(p.open)}</td><td class="n down">${p.sl ? nf(p.sl) : '—'}</td><td class="n up">${p.tp ? nf(p.tp) : '—'}</td><td class="dim">${esc((p.comment || '').replace('tpbot ', ''))}</td><td class="n" style="text-align:left">${when(p.time)}</td><td class="n ${cls(p.profit)}">${sg(p.profit)}</td></tr>`).join('')}</tbody></table>` : empty('Aucune position ouverte', 'Chaque position porte son stop et sa cible chez le courtier.');
      const lots = ps.reduce((x, p) => x + p.volume, 0), fl = ps.reduce((x, p) => x + p.profit, 0), g = s.groups[0];
      $('#poExp').innerHTML = kv([['Lots ouverts', nf(lots)], ['Résultat flottant', `<span class="${cls(fl)}">${sg(fl)} ${cur}</span>`], ['Risque jusqu\'au stop', g ? `${nf(g.risk)} ${cur}` : '—'], ['Marge utilisée', nf(a.margin)], ['Marge libre', nf(a.free)], ['Niveau de marge', a.level ? nf(a.level, 0) + ' %' : '—'], ['Levier du compte', '1:' + a.leverage], ['Levier utilisé au plus', nf(s.risk.max_leverage, 0) + ' ×']]) + (ps.length ? '<button class="btn danger" data-act="close_all">Tout fermer</button>' : '');
    },
  };

  V.journal = {
    build(el) { el.innerHTML = `<div class="p"><header><h2>Journal de trades</h2><div class="seg" id="jSeg"><button data-f="tous">Tous</button><button data-f="gains">Gains</button><button data-f="pertes">Pertes</button><button data-f="buy">Achats</button><button data-f="sell">Ventes</button></div><span class="meta" id="jMeta"></span></header><div class="b flush tw" id="jTable" style="max-height:74dvh;overflow-y:auto"></div></div>`;
      $('#jSeg').addEventListener('click', (e) => { const b = e.target.closest('button'); if (b) { D.jF = b.dataset.f; this.render(); } });
      el.addEventListener('click', (e) => { const tr = e.target.closest('tr[data-t]'); if (tr) { location.hash = 'terminal'; setTimeout(() => { const t = Number(tr.dataset.t), w = D.tf * 60 * 90; try { V.terminal.c.timeScale().setVisibleRange({ from: t - w, to: t + w }); } catch (er) { /* hors de l'historique chargé */ } }, 700); } }); },
    render() {
      $$('#jSeg button').forEach((b) => b.classList.toggle('on', b.dataset.f === D.jF));
      let tr = (D.stats && D.stats.trades) || []; const f = D.jF;
      tr = tr.filter((t) => f === 'tous' || (f === 'gains' && t.pnl > 0) || (f === 'pertes' && t.pnl < 0) || t.side === f);
      $('#jMeta').textContent = tr.length ? `${tr.length} trades · ${sg(tr.reduce((x, t) => x + t.pnl, 0))}` : '';
      $('#jTable').innerHTML = tr.length ? `<table><thead><tr><th class="n">N°</th><th>Clôture</th><th>Sens</th><th>Séance</th><th class="n">Lots</th><th class="n">Entrée</th><th class="n">Stop</th><th class="n">Risque</th><th class="n">Résultat</th><th class="n">En R</th><th class="n">Durée</th><th>Sortie</th><th class="n">Score</th></tr></thead><tbody>${tr.map((t) => `<tr class="click" data-t="${t.t_open}" title="Voir sur le graphique"><td class="n dim">${t.id}</td><td class="n" style="text-align:left">${when(t.t_close)}</td><td>${side(t.side)}</td><td class="soft">${esc(t.session)}</td><td class="n">${nf(t.lots)}</td><td class="n">${nf(t.entry)}</td><td class="n dim">${nf(t.sl)}</td><td class="n dim">${nf(t.risk)}</td><td class="n ${cls(t.pnl)}">${sg(t.pnl)}</td><td class="n ${cls(t.r)}">${sg(t.r, 2)}</td><td class="n dim">${dur(t.dur)}</td><td><span class="badge ${/cible/.test(t.reason) && t.pnl > 0 ? 'up' : /stop/.test(t.reason) && t.pnl < 0 ? 'down' : ''}">${esc(t.reason)}</span></td><td class="n dim">${t.score}</td></tr>`).join('')}</tbody></table>` : empty('Aucun trade pour ce filtre', 'Les trades fermés par le système apparaissent ici, avec leur contexte.');
    },
  };

  V.performance = {
    build(el) {
      el.innerHTML = `<div class="g"><div class="p hero c8"><header><h2>Résultat cumulé et recul</h2><span class="meta" id="pfMeta"></span></header><div class="b flush" style="height:300px"><div class="chart" id="pfChart"></div></div></div>
        <div class="p c4"><header><h2>Séries et extrêmes</h2></header><div class="b" id="pfKv"></div></div>
        <div class="p c4"><header><h2>Par séance</h2></header><div class="b flush tw" id="pfSes"></div></div><div class="p c4"><header><h2>Par sens</h2></header><div class="b flush tw" id="pfSide"></div></div><div class="p c4"><header><h2>Par lecture du marché à l'entrée</h2></header><div class="b flush tw" id="pfScore"></div></div>
        <div class="p c6"><header><h2>Par heure d'entrée (UTC)</h2><span class="meta">résultat total</span></header><div class="b"><div class="vbars" id="pfHour"></div></div></div><div class="p c6"><header><h2>Par jour de la semaine</h2><span class="meta">résultat total</span></header><div class="b"><div class="vbars" id="pfDow"></div></div></div></div>`;
      this.c = mkChart($('#pfChart'), { handleScroll: false, handleScale: false });
      this.cum = this.c.addLineSeries({ lineWidth: 2, priceLineVisible: false });
      this.dd = this.c.addAreaSeries({ lineWidth: 1, priceLineVisible: false, lastValueVisible: false });
      onTheme(this.c, () => { this.cum.applyOptions({ color: css('--acc') }); this.dd.applyOptions({ lineColor: css('--down'), topColor: 'transparent', bottomColor: css('--down-soft'), invertFilledArea: true }); });
    },
    render() {
      const st = D.stats || {}; const cv = st.curve || [];
      this.cum.setData(uniq(cv.map((p) => ({ time: p[0], value: p[1] })))); this.dd.setData(uniq(cv.map((p) => ({ time: p[0], value: p[2] })))); if (cv.length) this.c.timeScale().fitContent();
      $('#pfMeta').textContent = st.n ? `${st.n} trades · recul maximal ${nf(st.max_dd)}` : '';
      if (!st.n) { ['pfKv', 'pfSes', 'pfSide', 'pfScore'].forEach((i) => { $('#' + i).innerHTML = empty('Aucun trade fermé'); }); $('#pfHour').innerHTML = $('#pfDow').innerHTML = ''; return; }
      $('#pfKv').innerHTML = kv([['Meilleur trade', `<span class="up">${sg(st.best)}</span>`], ['Pire trade', `<span class="down">${sg(st.worst)}</span>`], ['Pire série de pertes', st.max_losing_streak], ['Série en cours', st.current_streak > 0 ? `<span class="up">${st.current_streak} gains</span>` : st.current_streak < 0 ? `<span class="down">${-st.current_streak} pertes</span>` : '—'], ['Durée moyenne', dur(st.avg_dur)], ['Jours positifs', `${st.green_days} / ${st.trading_days}`], ['Total en R', `<span class="${cls(st.total_r)}">${sg(st.total_r, 1)} R</span>`], ['Signaux ignorés par les règles', Object.values(st.skips || {}).reduce((a, b) => a + b, 0)]]);
      const tb = (o, order) => `<table><thead><tr><th>Groupe</th><th class="n">Trades</th><th class="n">Réussite</th><th class="n">R moyen</th><th class="n">Résultat</th></tr></thead><tbody>${(order || Object.keys(o)).filter((k) => o[k]).map((k) => `<tr><td>${esc(k)}</td><td class="n">${o[k].n}</td><td class="n">${nf(o[k].win_rate, 0)} %</td><td class="n ${cls(o[k].avg_r)}">${sg(o[k].avg_r, 2)}</td><td class="n ${cls(o[k].pnl)}">${sg(o[k].pnl, 0)}</td></tr>`).join('')}</tbody></table>`;
      $('#pfSes').innerHTML = tb(st.by_session, ['Asie', 'Londres', 'New York']); $('#pfSide').innerHTML = tb(st.by_side); $('#pfScore').innerHTML = tb(st.by_score);
      const vb = (o, keys, lab) => { const mx = Math.max(...keys.map((k) => Math.abs((o[k] || {}).pnl || 0)), 1); return keys.map((k, i) => { const v = (o[k] || {}).pnl || 0; return `<div title="${lab[i]} : ${sg(v)} · ${(o[k] || {}).n || 0} trades"><i class="${v < 0 ? 'neg' : v === 0 ? 'zero' : ''}" style="height:${Math.max(2, Math.abs(v) / mx * 100)}%"></i><small>${lab[i]}</small></div>`; }).join(''); };
      const hrs = Array.from({ length: 24 }, (_, i) => p2(i)); $('#pfHour').innerHTML = vb(st.by_hour, hrs, hrs); $('#pfDow').innerHTML = vb(st.by_weekday, ['0', '1', '2', '3', '4'], DAYS.slice(0, 5));
    },
  };

  V.strategies = {
    build(el) { el.innerHTML = `<div class="g"><div class="p hero c5"><header><h2>Stratégie active</h2><span id="sgStatus"></span></header><div class="b stack" id="sgActive"></div></div><div class="p c7"><header><h2>Portefeuille de 8 stratégies de tendance</h2><span class="meta">choisies sur 2017-2021 seulement</span></header><div class="b flush tw" id="sgPort"></div></div>
      <div class="p c12"><header><h2>Classement des variantes de tendance</h2><span class="meta" id="sgMeta"></span></header><div class="b flush tw" id="sgTop"></div></div></div>`;
      el.addEventListener('click', async (e) => { const b = e.target.closest('[data-strat]'); if (!b) return; b.disabled = true; const j = await post('strategy', { round: 2, id: Number(b.dataset.strat) }); if (j.ok) { toast('Stratégie activée'); D.lab = null; loadLab(); } }); },
    render() {
      const sp = D.st ? D.st.strategy : null, L = D.lab;
      if (sp) { $('#sgStatus').innerHTML = `<span class="badge ${sp.status === 'validée' ? 'up' : 'warn'}">${esc(sp.status)}</span>`;
        $('#sgActive').innerHTML = `<div style="font:600 19px/1.25 var(--sans);letter-spacing:-.02em">${esc(sp.label)}</div>` + kv([['Unité de temps', sp.tf_min >= 60 ? sp.tf_min / 60 + ' h' : sp.tf_min + ' min'], ['Sens', sp.direction], ['Filtre de tendance journalière', sp.htf ? 'oui' : 'non'], ['Stop', (sp.exit.atr_stop || 1.5) + ' × ATR'], ['Cibles', `${sp.exit.t1_r || 1} R puis ${sp.exit.t2_r || 2} R`], ['Sortie au temps', (sp.exit.max_bars || 96) + ' bougies'], ['Paramètres', esc(Object.entries(sp.params || {}).map(([k, v]) => k + ' = ' + v).join(', ') || 'par défaut')]]) +
          `<p class="note">${sp.status === 'validée' ? 'Cette stratégie a rempli les critères du protocole.' : 'En observation : positive sur les trois périodes de test, mais sous le seuil statistique fixé. Elle tourne en simulation et en compte démo, pas sur compte réel.'}</p>`; }
      if (!L || !L.round2) { $('#sgPort').innerHTML = $('#sgTop').innerHTML = empty('Résultats de recherche introuvables', 'Lance research_round2.py pour les produire.'); return; }
      const pf = L.round2.meta.portefeuille, row = (k, lab) => `<tr><td>${lab}</td><td class="n">${pf[k].trades}</td><td class="n ${cls(pf[k].r_par_an)}">${sg(pf[k].r_par_an, 1)} R</td><td class="n">${nf(pf[k].mois_positifs_pct, 0)} %</td><td class="n down">${sg(pf[k].pire_mois_r, 1)} R</td><td class="n">${nf(pf[k].recul_max_r, 1)} R</td><td class="n">${pf[k].t_mensuel == null ? '—' : sg(pf[k].t_mensuel, 1)}</td></tr>`;
      $('#sgPort').innerHTML = `<table><thead><tr><th>Période</th><th class="n">Trades</th><th class="n">Par an</th><th class="n">Mois positifs</th><th class="n">Pire mois</th><th class="n">Recul max</th><th class="n">t mensuel</th></tr></thead><tbody>${row('train', 'Apprentissage 2017-2021')}${row('val', 'Validation 2022-2024')}${row('test', 'Test 2025-2026')}</tbody></table><p class="note" style="padding:12px 14px">1 R = le risque d'une opération, réparti à parts égales entre les 8 stratégies. À 1 % de risque par R, « +5 R par an » se lit « environ +5 % par an ».</p>`;
      $('#sgMeta').textContent = `${L.round2.meta.essais} variantes testées · meilleur t attendu par hasard ${nf(L.round2.meta.t_hasard, 1)}`;
      const act = sp ? sp.label : '';
      $('#sgTop').innerHTML = `<table><thead><tr><th></th><th>Stratégie</th><th>Réglage</th><th>2017-2021</th><th>2022-2024</th><th>2025-2026</th><th class="n">Achats au hasard</th></tr></thead><tbody>${L.round2.top.map((r) => `<tr><td><button class="btn sm" data-strat="${r.id}">Activer</button></td><td>${stratName(r)}</td><td>${stratTags(r)}</td><td class="mono">${tstat(r.train)}</td><td class="mono">${tstat(r.val)}</td><td class="mono">${tstat(r.test)}</td><td class="n dim">${r.base ? [r.base.train, r.base.val, r.base.test].map((x) => sg(x, 2)).join(' · ') : '—'}</td></tr>`).join('')}</tbody></table>`;
    },
  };

  V.lab = {
    build(el) { el.innerHTML = `<div class="g"><div class="p hero c12"><div class="kpis" id="lbKpi"></div></div>
      <div class="p c5"><header><h2>Protocole</h2></header><div class="b"><ul class="steps">
        <li><b>1</b><span>Données réelles : XAUUSD à la minute, 2017 à 2026, source Dukascopy. Frais comptés : écart de 0,30 $, glissement, swap.</span></li>
        <li><b>2</b><span>Trois périodes séparées : apprentissage 2017-2021, validation 2022-2024, test final 2025-2026.</span></li>
        <li><b>3</b><span>Une variante est retenue si t ≥ 2,5 en apprentissage, puis confirmée si elle reste positive avec t ≥ 1,5 en validation.</span></li>
        <li><b>4</b><span>Le test final ne sert qu'à vérifier. Le nombre d'essais est compté : plus on essaie, plus un bon résultat isolé peut venir du hasard.</span></li>
        <li><b>5</b><span>Chaque stratégie est vérifiée par un test automatique : elle ne peut pas utiliser d'information future.</span></li></ul></div></div>
      <div class="p c7"><header><h2>Résultat par unité de temps</h2><span class="meta">gain médian par trade, frais inclus</span></header><div class="b" id="lbTf"></div></div>
      <div class="p c7"><header><h2>Familles de stratégies</h2><span class="meta">premier balayage</span></header><div class="b flush tw" id="lbFam" style="max-height:420px;overflow-y:auto"></div></div>
      <div class="c5 stack"><div class="p"><header><h2>Effet des annonces économiques</h2></header><div class="b" id="lbNews"></div></div><div class="p"><header><h2>Critères de passage au compte réel</h2></header><div class="b" id="lbGate"></div></div></div>
      <div class="p c12"><header><h2>Meilleures variantes du premier balayage</h2><span class="meta">classées sur l'apprentissage</span></header><div class="b flush tw" id="lbTop"></div></div></div>`; },
    render() {
      const L = D.lab; if (!L || !L.sweep) { $('#lbKpi').innerHTML = ''; $('#lbTf').innerHTML = empty('Aucun balayage enregistré', 'Lance research_sweep.py.'); return; }
      const m = L.sweep.meta, m2 = L.round2 ? L.round2.meta : null, k = (a, b, c) => `<div class="kpi"><span>${a}</span><b>${b}</b><small>${c}</small></div>`;
      $('#lbKpi').innerHTML = k('Variantes testées', nf(m.essais + (m2 ? m2.essais : 0), 0), 'sur 10 ans de données réelles') + k('Retenues en apprentissage', String(m.retenues_apprentissage + (m2 ? m2.retenues_apprentissage : 0)), 'seuil t ≥ 2,5') + k('Confirmées en validation', String(m.confirmees_validation + (m2 ? m2.confirmees_validation : 0)), 'attendu par hasard : ' + nf(m.attendu_par_hasard + (m2 ? m2.attendu_par_hasard : 0), 1)) + k('Meilleur t attendu par hasard', nf(m.t_hasard, 1), 'avec autant d\'essais') + k('Familles', String(L.sweep.families.length), 'tendance, retour, séances, heures');
      const tf = L.sweep.by_tf, names = { '1min': '1 minute', '5min': '5 minutes', '15min': '15 minutes', '1h': '1 heure', '4h': '4 heures' };
      $('#lbTf').innerHTML = Object.keys(names).filter((x) => tf[x]).map((x) => hbar(names[x], Math.min(1, Math.abs(tf[x].median_r) / 0.75), `${sg(tf[x].median_r, 2)} R`, tf[x].median_r > 0 ? 'up' : 'down') + `<div class="dim mono" style="font-size:11.5px;margin:-2px 0 8px 160px">${tf[x].essais} variantes · ${nf(tf[x].positifs_pct, 0)} % positives</div>`).join('') + '<p class="note">Plus l\'unité de temps est courte, plus l\'écart pèse par rapport au stop. En 1 et 5 minutes, aucune variante n\'est positive.</p>';
      $('#lbFam').innerHTML = `<table><thead><tr><th>Famille</th><th class="n">Variantes</th><th class="n">Positives</th><th class="n">R moyen</th><th class="n">Meilleure</th></tr></thead><tbody>${L.sweep.families.map((f) => `<tr><td>${esc(f.label)}</td><td class="n">${f.essais}</td><td class="n">${f.positifs}</td><td class="n ${cls(f.avg_r)}">${sg(f.avg_r, 3)}</td><td class="n ${cls(f.best_r)}">${sg(f.best_r, 3)}</td></tr>`).join('')}</tbody></table>`;
      const n = L.sweep.news; $('#lbNews').innerHTML = kv([['Trades pris à ±30 min d\'une annonce', nf(n.n_in, 0)], ['Gain moyen dans la fenêtre', `<span class="${cls(n.r_in)}">${sg(n.r_in, 3)} R</span>`], ['Gain moyen hors fenêtre', `<span class="${cls(n.r_out)}">${sg(n.r_out, 3)} R</span>`]]) + '<p class="note" style="margin-top:10px">Le backtest suppose un écart constant. En réalité l\'écart s\'élargit fortement pendant une annonce : le blocage reste actif pour le risque d\'exécution.</p>';
      $('#lbGate').innerHTML = L.gate ? L.gate.map((c) => `<div class="hbar" style="grid-template-columns:44px 1fr"><span class="badge ${c.ok ? 'up' : 'down'}">${c.ok ? 'oui' : 'non'}</span><span style="white-space:normal;color:var(--fg-2)">${esc(c.critere)} <span class="dim">· ${esc(c.detail)}</span></span></div>`).join('') : empty('Aucun test enregistré');
      $('#lbTop').innerHTML = `<table><thead><tr><th>Stratégie</th><th>Réglage</th><th>2017-2021</th><th>2022-2024</th><th>2025-2026</th></tr></thead><tbody>${L.sweep.top.map((r) => `<tr><td>${stratName(r)}</td><td>${stratTags(r)}</td><td class="mono">${tstat(r.train)}</td><td class="mono">${tstat(r.val)}</td><td class="mono">${tstat(r.test)}</td></tr>`).join('')}</tbody></table>`;
    },
  };

  V.market = {
    build(el) { el.innerHTML = `<div class="g"><div class="p hero c12"><header><h2>Lecture sur plusieurs unités de temps</h2><span class="meta" id="mkMeta"></span></header><div class="b flush tw" id="mkTable"></div></div>
      <div class="p c6"><header><h2>Les cinq confirmations</h2><span class="meta" id="mkBar"></span></header><div class="b flush tw" id="mkConf"></div></div>
      <div class="p c3"><header><h2>Séances</h2><span class="meta">UTC</span></header><div class="b stack" id="mkSes"></div></div><div class="p c3"><header><h2>Régime</h2></header><div class="b" id="mkReg"></div></div></div>`; },
    render() {
      const s = D.st && D.st.snap, M = D.market;
      if (!s) { $('#mkTable').innerHTML = empty('Non connecté'); return; }
      $('#mkMeta').textContent = s.symbol;
      const tr = (t) => `<span class="badge ${t === 'haussière' ? 'up' : t === 'baissière' ? 'down' : ''}">${t}</span>`, rel = (px, e) => e == null ? '<span class="dim">—</span>' : `<span class="${px > e ? 'up' : 'down'}">${px > e ? 'au-dessus' : 'en dessous'}</span>`;
      $('#mkTable').innerHTML = M && M.rows.length ? `<table><thead><tr><th>Unité</th><th>Tendance</th><th class="n">Clôture</th><th class="n">Variation</th><th>MM 20</th><th>MM 50</th><th>MM 200</th><th class="n">RSI</th><th class="n">ADX</th><th class="n">ATR</th><th class="n">Plus haut 20</th><th class="n">Plus bas 20</th></tr></thead><tbody>${M.rows.map((r) => `<tr><td>${r.tf}</td><td>${tr(r.trend)}</td><td class="n">${nf(r.close)}</td><td class="n ${cls(r.chg_pct)}">${sg(r.chg_pct, 2)} %</td><td>${rel(r.close, r.ema20)}</td><td>${rel(r.close, r.ema50)}</td><td>${rel(r.close, r.ema200)}</td><td class="n ${r.rsi > 70 ? 'down' : r.rsi < 30 ? 'up' : ''}">${nf(r.rsi, 1)}</td><td class="n">${nf(r.adx, 1)}</td><td class="n">${nf(r.atr)} <span class="dim">${nf(r.atr_pct, 2)} %</span></td><td class="n">${nf(r.hi20)}</td><td class="n">${nf(r.lo20)}</td></tr>`).join('')}</tbody></table>` : empty('Lecture en cours');
      const a = s.analysis; if (a) { $('#mkBar').textContent = 'bougie de ' + when(a.bar);
        const rows = [['Tendance', 'Prix face aux moyennes 20, 50 et 200', 'tendance'], ['Momentum', 'RSI : qui contrôle, sans excès', 'momentum'], ['Force', 'ADX : la tendance est-elle assez forte', 'force'], ['Volume', 'Activité face à la normale', 'volume'], ['Tendance de fond', 'L\'unité supérieure va-t-elle dans le même sens', 'h4']];
        $('#mkConf').innerHTML = `<table><thead><tr><th>Confirmation</th><th>Ce qu'elle vérifie</th><th class="n">Achat</th><th class="n">Vente</th></tr></thead><tbody>${rows.map(([n, d, k]) => `<tr><td>${n}</td><td class="dim wrap">${d}</td><td class="n up">${a.long[k]}</td><td class="n down">${a.short[k]}</td></tr>`).join('')}<tr><td><b>Total sur 100</b></td><td class="dim">indicatif</td><td class="n up"><b>${a.long.total}</b></td><td class="n down"><b>${a.short.total}</b></td></tr></tbody></table>`;
        $('#mkReg').innerHTML = kv([['Rang de volatilité', a.vol_rank == null ? '—' : nf(a.vol_rank * 100, 0) + ' %'], ['ATR', nf(a.atr)], ['Écart actuel', nf(s.spread)], ['Écart ÷ ATR', a.atr ? nf(s.spread / a.atr * 100, 1) + ' %' : '—'], ['État', a.regime_ok ? '<span class="up">négociable</span>' : '<span class="down">trop agité</span>']]); }
      const h = new Date(s.now * 1000).getUTCHours() + new Date(s.now * 1000).getUTCMinutes() / 60, ses = [['Asie', 0, 7], ['Londres', 7, 16], ['New York', 12, 21]];
      $('#mkSes').innerHTML = ses.map(([n, a0, b0]) => { const on = h >= a0 && h < b0; return `<div><div class="kv"><dt>${n} <span class="dim mono">${p2(a0)}:00 à ${p2(b0)}:00</span></dt><dd><span class="badge ${on ? 'up' : ''}">${on ? 'ouverte' : 'fermée'}</span></dd></div><div class="meter ${on ? 'up' : ''}" style="margin-top:6px"><i style="left:${a0 / 24 * 100}%;width:${(b0 - a0) / 24 * 100}%;opacity:${on ? 1 : .35}"></i><em style="left:${h / 24 * 100}%"></em></div></div>`; }).join('');
    },
  };

  V.calendar = {
    build(el) { el.innerHTML = `<div class="g"><div class="p hero c8"><header><h2>Annonces à venir</h2><span class="meta" id="caMeta"></span></header><div class="b flush"><ul class="events" id="caList"></ul></div></div><div class="c4 stack"><div class="p"><header><h2>État du blocage</h2></header><div class="b stack" id="caState"></div></div><div class="p"><header><h2>Source</h2></header><div class="b" id="caSrc"></div></div></div></div>`; },
    render() {
      const c = D.cal; if (!c || !c.loaded) { $('#caList').innerHTML = '<li class="day">Calendrier en cours de téléchargement</li>'; $('#caState').innerHTML = empty('Calendrier indisponible', 'Le système le télécharge au démarrage, puis toutes les 6 heures.'); return; }
      let h = '', day = '', firstNext = true;
      for (const e of c.events) { const d = new Date(e.t * 1000), key = `${['dimanche', 'lundi', 'mardi', 'mercredi', 'jeudi', 'vendredi', 'samedi'][d.getUTCDay()]} ${d.getUTCDate()} ${MON[d.getUTCMonth()]}`; if (key !== day) { h += `<li class="day">${key}</li>`; day = key; }
        const past = e.t < c.now, isNext = !past && e.impact === 'High' && firstNext; if (isNext) firstNext = false;
        h += `<li class="${past ? 'past' : ''} ${isNext ? 'next' : ''}"><span class="mono">${hm(e.t)}</span><span class="badge ${e.impact === 'High' ? 'down' : 'warn'}">${e.impact === 'High' ? 'majeure' : 'moyenne'}</span><span>${esc(e.event)}</span><span class="mono dim">${e.actual ? 'réel ' + esc(e.actual) : e.forecast ? 'prévu ' + esc(e.forecast) : ''}${e.previous ? ' · préc. ' + esc(e.previous) : ''}</span></li>`; }
      $('#caList').innerHTML = h || '<li class="day">Aucune annonce sur la période</li>';
      $('#caMeta').textContent = 'USD · heures UTC';
      const st = c.state;
      $('#caState').innerHTML = `<div class="decision ${st.blocked ? 'down' : 'up'}" style="font-size:22px">${st.blocked ? 'Entrées bloquées' : 'Entrées autorisées'}</div>` + kv([['Raison', st.blocked ? esc(st.reason) : 'aucune annonce majeure proche'], ['Prochaine annonce majeure', st.next ? esc(st.next.event) : '—'], ['Dans', st.next ? (st.next.in_min < 120 ? st.next.in_min + ' min' : st.next.in_min < 2880 ? Math.round(st.next.in_min / 60) + ' h' : Math.round(st.next.in_min / 1440) + ' j') : '—'], ['Fenêtre de blocage', `${c.before} min avant · ${c.after} min après`]]) + '<p class="note">Pendant la fenêtre, aucune nouvelle position n\'est ouverte. Les positions déjà ouvertes gardent leur stop chez le courtier.</p>';
      $('#caSrc').innerHTML = kv([['Événements chargés', nf(c.count, 0)], ['Couvre jusqu\'au', c.last], ['Mise à jour', 'toutes les 6 heures'], ['Filtre', 'annonces USD majeures']]);
    },
  };

  V.risk = {
    build(el) { el.innerHTML = `<div class="g"><div class="p hero c12"><div class="kpis" id="rkKpi"></div></div><div class="p c6"><header><h2>Règles appliquées par le programme</h2></header><div class="b" id="rkRules"></div></div>
      <div class="c6 stack"><div class="p"><header><h2>Signaux refusés par les règles</h2><span class="meta" id="rkSkipMeta"></span></header><div class="b" id="rkSkips"></div></div><div class="p"><header><h2>Coupe-circuit</h2></header><div class="b stack" id="rkKill"></div></div></div></div>`; },
    render() {
      const s = D.st && D.st.snap; if (!s) { $('#rkKpi').innerHTML = ''; $('#rkRules').innerHTML = empty('Non connecté'); return; }
      const r = s.risk, cur = s.account.currency, k = (a, b, c, f) => `<div class="kpi"><span>${a}</span><b>${b}</b><small>${c}</small><div class="meter ${f >= 1 ? 'down' : f >= .66 ? 'warn' : ''}" style="margin-top:9px"><i style="width:${Math.min(100, f * 100)}%"></i></div></div>`;
      $('#rkKpi').innerHTML = k('Perte du jour', nf(Math.max(0, -r.day_pnl)), `limite ${nf(r.day_limit)} ${cur}`, Math.max(0, -r.day_pnl) / (r.day_limit || 1)) + k('Opérations du jour', r.day_trades, `maximum ${r.max_trades_day}`, r.day_trades / r.max_trades_day) + k('Recul depuis le sommet', nf(r.dd_pct, 1) + ' %', `coupe-circuit à ${nf(r.max_dd_pct, 0)} %`, r.dd_pct / r.max_dd_pct) + k('Écart actuel', nf(s.spread), `maximum ${nf(r.max_spread)}`, s.spread / r.max_spread) + k('Pause après perte', r.cooldown ? Math.ceil(r.cooldown / 60) + ' min' : 'aucune', 'avant la prochaine entrée', r.cooldown ? 1 : 0);
      $('#rkRules').innerHTML = kv([['Risque par opération', nf(r.risk_pct, 2) + ' % du solde'], ['Stop', nf(r.atr_stop, 1) + ' × ATR, enregistré chez le courtier'], ['Cibles', `${nf(r.t1_r, 1)} R (moitié) puis ${nf(r.t2_r, 1)} R`], ['Après la première cible', 'stop remonté au prix d\'entrée'], ['Sortie au temps', r.max_bars + ' bougies'], ['Opérations simultanées', 'une seule, jamais de renfort'], ['Levier utilisé au plus', nf(r.max_leverage, 0) + ' × le solde'], ['Écart maximal à l\'entrée', nf(r.max_spread)], ['Annonces majeures', `${r.news_before} min avant, ${r.news_after} min après`], ['Vendredi', `plus d'entrée après ${r.friday_stop_hour} h`], ['Perte journalière maximale', `${nf(r.day_limit)} ${cur}`], ['Coupe-circuit', `arrêt complet à ${nf(r.max_dd_pct, 0)} % de recul`], ['Position inconnue sur le compte', 'entrées suspendues'], ['Compte réel', s.live_unlocked ? 'déverrouillé à la main' : 'verrouillé']]);
      const sk = Object.entries(r.skips || {}).sort((a, b) => b[1] - a[1]), mx = Math.max(...sk.map((x) => x[1]), 1), tot = sk.reduce((a, b) => a + b[1], 0);
      $('#rkSkipMeta').textContent = tot ? tot + ' au total' : ''; $('#rkSkips').innerHTML = sk.length ? sk.map(([n, v]) => hbar(n.charAt(0).toUpperCase() + n.slice(1), v / mx, String(v))).join('') : empty('Aucun signal refusé', 'Chaque signal écarté par une règle est compté ici.');
      $('#rkKill').innerHTML = s.killed ? `<div class="decision down" style="font-size:22px">Déclenché</div><p class="soft">${esc(s.kill_reason)}</p><button class="btn" data-act="rearm">Réarmer le coupe-circuit</button>` : `<div class="decision up" style="font-size:22px">Armé</div><p class="soft">Sommet des fonds : ${nf(r.peak)} ${cur}. Arrêt complet si les fonds reculent de ${nf(r.max_dd_pct, 0)} %.</p>`;
    },
  };

  V.connection = {
    build(el) { el.innerHTML = `<div class="g"><div class="p hero c7"><header><h2>Compte MetaTrader 5</h2><span id="cnBadge"></span></header><div class="b stack"><div class="form">
        <div class="field"><label for="fLogin">Numéro de compte</label><input id="fLogin" inputmode="numeric" autocomplete="off"></div><div class="field"><label for="fPass">Mot de passe</label><input id="fPass" type="password" autocomplete="off"></div>
        <div class="field"><label for="fServer">Serveur</label><input id="fServer" placeholder="PUPrime-Demo" autocomplete="off"></div><div class="field"><label for="fSymbol">Symbole de l'or</label><input id="fSymbol" value="XAUUSD.s" autocomplete="off"></div></div>
        <div class="row"><button class="btn pri" id="btnConnect">Connecter MT5</button><button class="btn" id="btnDisc">Déconnecter</button></div>
        <ul class="steps"><li><b>1</b><span>Ouvre MetaTrader 5 sur cet ordinateur (Windows) et connecte-toi au compte.</span></li><li><b>2</b><span>Active le bouton « Algo Trading » dans MT5.</span></li><li><b>3</b><span>Saisis les identifiants ici. Le mot de passe reste en mémoire le temps de la session, jamais sur le disque.</span></li><li><b>4</b><span>Le système démarre en observation. Passe en automatique quand tu es prêt.</span></li></ul></div></div>
      <div class="c5 stack"><div class="p"><header><h2>Simulation</h2><span class="meta">historique réel de l'or</span></header><div class="b stack"><p class="soft" style="font-size:13px">Rejoue 10 ans de marché réel sur un compte fictif de 10 000 CAD. Aucun ordre réel.</p><div class="row"><button class="btn pri" id="btnReplay">Lancer la simulation</button><div class="seg" id="spSeg">${[[0, 'Pause'], [1, '×1'], [8, '×8'], [48, '×48']].map(([v, l]) => `<button data-s="${v}">${l}</button>`).join('')}</div></div><div class="row"><span class="dim" style="font-size:12.5px">Avance rapide</span><button class="btn sm" data-fwd="6000">3 mois</button><button class="btn sm" data-fwd="24000">1 an</button><button class="btn sm" data-fwd="72000">3 ans</button></div></div></div>
        <div class="p"><header><h2>Compte connecté</h2></header><div class="b" id="cnAcct"></div></div><div class="p"><header><h2>Fiche du symbole</h2></header><div class="b" id="cnSpec"></div></div></div></div>`;
      $('#btnReplay').addEventListener('click', async () => { const j = await post('connect', { kind: 'replay' }); if (j.ok) { await post('mode', { mode: 'auto' }); toast('Simulation lancée en mode automatique'); V.terminal.last = 0; } });
      $('#btnDisc').addEventListener('click', () => post('disconnect'));
      $('#btnConnect').addEventListener('click', async () => { const b = { kind: 'mt5', login: $('#fLogin').value.trim(), password: $('#fPass').value, server: $('#fServer').value.trim(), symbol: $('#fSymbol').value.trim() }; if (!b.login || !b.password || !b.server) return toast('Numéro de compte, mot de passe et serveur sont requis', true); const j = await post('connect', b); $('#fPass').value = ''; if (j.ok) toast('Compte connecté en mode observation'); });
      $('#spSeg').addEventListener('click', (e) => { const b = e.target.closest('button'); if (b) post('speed', { speed: Number(b.dataset.s) }); });
      el.addEventListener('click', async (e) => { const b = e.target.closest('[data-fwd]'); if (!b) return; b.disabled = true; toast('Avance rapide en cours'); const j = await post('forward', { bars: Number(b.dataset.fwd) }); b.disabled = false; if (j.ok) { toast('Avance rapide terminée'); V.terminal.last = 0; loadStats(); } }); },
    render() {
      const st = D.st, s = st && st.snap; $$('#spSeg button').forEach((b) => b.classList.toggle('on', st && Number(b.dataset.s) === st.speed));
      $('#cnBadge').innerHTML = s ? `<span class="badge ${st.kind === 'replay' ? 'acc' : s.account.is_demo ? 'up' : 'down'}">${st.kind === 'replay' ? 'simulation' : s.account.is_demo ? 'démo' : 'réel'}</span>` : '<span class="badge">non connecté</span>';
      if (!s) { $('#cnAcct').innerHTML = empty('Aucun compte connecté'); $('#cnSpec').innerHTML = empty('—'); return; }
      const a = s.account, sp = s.spec;
      $('#cnAcct').innerHTML = kv([['Compte', `${a.login} · ${esc(a.server)}`], ['Devise et levier', `${a.currency} · 1:${a.leverage}`], ['Solde', nf(a.balance)], ['Fonds', nf(a.equity)], ['Couverture (hedging)', a.hedging ? 'oui' : 'non'], ['Trading automatique', a.trade_allowed ? '<span class="up">autorisé</span>' : '<span class="down">désactivé dans MT5</span>'], ['Ordres sur ce compte', s.can_trade ? '<span class="up">autorisés</span>' : `<span class="down">${esc(s.blocked_reason)}</span>`]]);
      $('#cnSpec').innerHTML = kv([['Symbole', esc(s.symbol)], ['Taille du contrat', nf(sp.contract, 0) + ' oz'], ['Lot minimal · pas', `${nf(sp.vol_min)} · ${nf(sp.vol_step)}`], ['Décimales', sp.digits], ['Distance minimale du stop', nf(sp.stops)], ['Écart actuel', nf(s.spread)]]);
    },
  };

  V.logs = {
    build(el) { el.innerHTML = `<div class="p"><header><h2>Événements du système</h2><div class="seg" id="lgSeg">${['tous', 'trade', 'alerte', 'erreur', 'info'].map((x) => `<button data-f="${x}">${x.charAt(0).toUpperCase() + x.slice(1)}</button>`).join('')}</div></header><div class="b flush"><div class="log" id="lgList"></div></div></div>`;
      $('#lgSeg').addEventListener('click', (e) => { const b = e.target.closest('button'); if (b) { D.logF = b.dataset.f; this.render(); } }); },
    render() { $$('#lgSeg button').forEach((b) => b.classList.toggle('on', b.dataset.f === D.logF)); const s = D.st && D.st.snap; const j = s ? s.journal.slice().reverse().filter((x) => D.logF === 'tous' || x.niveau === D.logF) : [];
      $('#lgList').innerHTML = j.length ? j.map((x) => `<div class="${x.niveau}"><time>${when(x.t)}</time><b>${x.niveau}</b><span>${esc(x.msg)}</span></div>`).join('') : empty('Aucun événement', 'Ordres, refus, alertes et erreurs sont consignés ici.'); },
  };

  V.settings = {
    build(el) { el.innerHTML = `<div class="g"><div class="p c4"><header><h2>Apparence</h2></header><div class="b stack"><div class="seg" id="thSeg"><button data-t="dark">Sombre</button><button data-t="light">Clair</button><button data-t="auto">Système</button></div><p class="note">Le choix est mémorisé sur cet ordinateur.</p></div></div>
      <div class="p hero c8"><header><h2>Risque</h2><span class="meta">dans des bornes fixées par le programme</span></header><div class="b stack"><div class="form" id="stForm"></div><div class="row"><button class="btn pri" id="stSave">Enregistrer</button><span class="dim" style="font-size:12.5px">Appliqué tout de suite, y compris à la session en cours.</span></div></div></div>
      <div class="p c6"><header><h2>Compte réel</h2></header><div class="b stack" id="stLock"></div></div><div class="p c6"><header><h2>À propos</h2></header><div class="b" id="stAbout"></div></div></div>`;
      $('#thSeg').addEventListener('click', (e) => { const b = e.target.closest('button'); if (b) setTheme(b.dataset.t); });
      $('#stSave').addEventListener('click', async () => { const body = {}; $$('#stForm input').forEach((i) => { body[i.dataset.k] = Number(String(i.value).replace(',', '.')); }); const j = await post('settings', body); if (j.ok) { toast('Réglages enregistrés'); D.settings = await get('settings'); this.render(true); } }); },
    render(force) {
      $$('#thSeg button').forEach((b) => b.classList.toggle('on', b.dataset.t === (localStorage.getItem('tp-theme') || 'auto')));
      const S = D.settings; if (!S) return;
      if (force || !$('#stForm').children.length) { const L = { risk_pct: ['Risque par opération', '% du solde'], daily_loss_pct: ['Perte journalière maximale', '% du solde'], max_dd_pct: ['Coupe-circuit', '% de recul'], max_trades_day: ['Opérations par jour', 'maximum'], cooldown_bars: ['Pause après une perte', 'bougies'], max_leverage: ['Levier utilisé au plus', '× le solde'], max_spread: ['Écart maximal à l\'entrée', 'dollars'], news_before_min: ['Blocage avant annonce', 'minutes'], news_after_min: ['Blocage après annonce', 'minutes'], friday_stop_hour: ['Arrêt du vendredi', 'heure du serveur'] };
        const f = (k, v, cap) => `<div class="field"><label for="st_${k}">${L[k][0]}</label><input id="st_${k}" data-k="${k}" inputmode="decimal" value="${v}"><small>${L[k][1]} · de ${cap[0]} à ${cap[1]}</small></div>`;
        $('#stForm').innerHTML = Object.keys(S.cfg).map((k) => f(k, S.cfg[k], S.caps[k])).join('') + Object.keys(S.live).map((k) => f(k, S.live[k], S.live_caps[k])).join(''); }
      $('#stLock').innerHTML = `<div class="decision ${S.live_unlocked ? 'down' : 'up'}" style="font-size:22px">${S.live_unlocked ? 'Déverrouillé' : 'Verrouillé'}</div><p class="soft" style="font-size:13px">Sur un compte réel, le système refuse tout ordre tant que <span class="mono">live_unlocked</span> vaut <span class="mono">false</span> dans le fichier <span class="mono">reglages.toml</span>. Ce verrou ne se lève pas depuis l'interface.</p>`;
      $('#stAbout').innerHTML = kv([['Symbole', esc(S.symbol)], ['Stratégie active', `<span style="font-family:var(--sans)">${esc(S.strategy.label)}</span>`], ['Graphiques', 'TradingView Lightweight Charts'], ['Données de recherche', 'Dukascopy, XAUUSD à la minute'], ['Calendrier économique', 'Forex Factory, mis à jour chaque jour'], ['Accès', 'cet ordinateur seulement (127.0.0.1)']]);
    },
  };

  // ================= CYCLE =================
  function setTheme(t) { localStorage.setItem('tp-theme', t); document.documentElement.dataset.theme = t === 'auto' ? (matchMedia('(prefers-color-scheme: light)').matches ? 'light' : 'dark') : t; retheme(); if (V.settings.built) V.settings.render(); V.terminal.built && V.terminal.legend(); }
  function show(v) {
    if (!V[v]) v = 'cockpit'; D.view = v;
    $$('#rail a').forEach((a) => a.classList.toggle('on', a.dataset.v === v));
    $$('.view').forEach((s) => s.classList.toggle('on', s.id === 'v-' + v));
    $('#title').textContent = TITLES[v];
    if (!V[v].built) { V[v].build($('#v-' + v)); V[v].built = true; }
    if (['cockpit', 'journal', 'performance'].includes(v)) loadStats();
    if (['strategies', 'lab'].includes(v)) loadLab();
    if (v === 'market') loadMarket();
    if (['cockpit', 'calendar'].includes(v)) loadCal();
    if (v === 'settings') get('settings').then((s) => { D.settings = s; V.settings.render(true); });
    if (v === 'terminal') V.terminal.load(true);
    V[v].render(); window.scrollTo(0, 0);
  }
  async function loadStats() { try { D.stats = await get('stats?days=' + D.days); } catch (e) { return; } if (['cockpit', 'journal', 'performance'].includes(D.view)) V[D.view].render(); }
  async function loadLab() { if (!D.lab) { try { D.lab = await get('lab'); } catch (e) { return; } } if (['strategies', 'lab'].includes(D.view)) V[D.view].render(); }
  async function loadMarket() { try { D.market = await get('market'); } catch (e) { return; } if (D.view === 'market') V.market.render(); }
  async function loadCal() { try { D.cal = await get('calendar'); } catch (e) { return; } if (D.view === 'calendar') V.calendar.render(); if (D.view === 'cockpit') renderNews($('#ckNews'), 5); }

  function renderTop() {
    const st = D.st, s = st && st.snap, a = s && s.account;
    const chip = $('#chipConn'); chip.className = 'chip' + (s ? (st.kind === 'mt5' && !a.is_demo ? ' real' : ' live') : '');
    chip.lastElementChild.textContent = !s ? 'Non connecté' : st.kind === 'replay' ? 'Simulation' : (a.is_demo ? 'MT5 démo · ' : 'MT5 RÉEL · ') + a.login;
    $$('#modeSeg button').forEach((b) => b.classList.toggle('on', !!s && b.dataset.mode === s.mode));
    $('#ticker').hidden = !s; if (s) { $('#tkSym').textContent = s.symbol; $('#tkBid').textContent = nf(s.bid); $('#tkAsk').textContent = nf(s.ask); $('#tkSpr').textContent = 'écart ' + nf(s.spread); }
    const cn = $('#chipNews'), nw = s && s.news; cn.hidden = !(nw && (nw.blocked || (nw.next && nw.next.in_min < 240)));
    if (!cn.hidden) { cn.className = 'chip warn'; cn.lastElementChild.textContent = nw.blocked ? 'Annonce : entrées bloquées' : `Annonce dans ${nw.next.in_min < 90 ? nw.next.in_min + ' min' : Math.round(nw.next.in_min / 60) + ' h'}`; }
    $('#subtitle').textContent = s ? `${when(s.now)} UTC` : '';
    $('#navPos').textContent = s ? s.positions.length : 0; $('#navTr').textContent = s ? s.n_trades : 0;
    const nn = $('#navNews'); nn.hidden = !(nw && nw.blocked); nn.textContent = 'blocage';
    $('#railFoot').innerHTML = s ? `${st.kind === 'replay' ? 'Simulation' : a.is_demo ? 'Compte démo' : 'Compte réel'}<br>${s.mode === 'auto' ? 'Mode automatique' : 'Mode observation'}` : 'Hors ligne';
    const ban = $('#banner'); let msg = '', c = '';
    if (st && st.error) { msg = st.error; c = 'crit'; }
    else if (s && s.killed) { msg = `Coupe-circuit déclenché : ${s.kill_reason}. Aucun ordre ne part tant qu'il n'est pas réarmé dans « Garde-fous ».`; c = 'crit'; }
    else if (s && s.mode === 'auto' && !s.can_trade) msg = `Aucun ordre ne part : ${s.blocked_reason}.`;
    else if (s && s.mode === 'observation') { msg = 'Mode observation : le système analyse le marché sans passer d\'ordre.'; c = 'info'; }
    else if (!s) { msg = 'Aucun compte connecté. Ouvre « Connexion MT5 » pour brancher ton compte ou lancer la simulation.'; c = 'info'; }
    ban.hidden = !msg; ban.textContent = msg; ban.className = 'banner ' + c;
  }
  let n = 0;
  async function tick(force) {
    try { D.st = await get('state'); } catch (e) { const b = $('#banner'); b.hidden = false; b.className = 'banner crit'; b.textContent = 'Le serveur local ne répond pas. Relance « python -m tpbot serve ».'; return; }
    renderTop(); n++;
    const v = D.view; if (V[v].built) V[v].render();
    if (v === 'terminal') V.terminal.load(false);
    if (force || n % 3 === 0) { if (['cockpit', 'journal', 'performance'].includes(v)) loadStats(); if (v === 'market') loadMarket(); }
    if (force || n % 20 === 0) { if (['cockpit', 'calendar'].includes(v)) loadCal(); }
  }
  document.addEventListener('click', (e) => { const a = e.target.closest('[data-act]'); if (a) post(a.dataset.act); });
  $('#modeSeg').addEventListener('click', (e) => { const b = e.target.closest('button'); if (b) post('mode', { mode: b.dataset.mode }); });
  $('#btnKill').addEventListener('click', () => { const b = $('#btnKill'); if (b.dataset.arm !== '1') { b.dataset.arm = '1'; b.textContent = 'Confirmer : tout fermer'; setTimeout(() => { b.dataset.arm = ''; b.textContent = "Arrêt d'urgence"; }, 4000); return; } b.dataset.arm = ''; b.textContent = "Arrêt d'urgence"; post('kill'); });
  $('#btnTheme').addEventListener('click', () => setTheme(document.documentElement.dataset.theme === 'dark' ? 'light' : 'dark'));
  window.addEventListener('hashchange', () => show(location.hash.slice(1)));
  show(location.hash.slice(1) || 'cockpit'); tick(true); setInterval(tick, 1500);
})();
