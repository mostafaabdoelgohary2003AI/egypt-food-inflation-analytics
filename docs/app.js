/* Dashboard for the Egypt food inflation project.
   Everything rendered here comes from data.json, which analysis/run_queries.py
   writes from SQL results. No figure is typed by hand. */

const TEAL = '#17c5c5';
const BLUE = '#1b7fc4';
const AMBER = '#f5a524';
const RED = '#ef5b5b';
const GREEN = '#3fb950';
const MUTED = '#93a4bd';
const GRID = 'rgba(255,255,255,0.07)';

const num = (v, d = 1) =>
  v === null || v === undefined || Number.isNaN(v)
    ? 'n/a'
    : Number(v).toLocaleString('en-US', { minimumFractionDigits: d, maximumFractionDigits: d });

const monthLabel = (m) => {
  if (!m) return '';
  const [y, mm] = m.split('-');
  const names = ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec'];
  return `${names[Number(mm) - 1]} ${y}`;
};

const baseScales = (yTitle) => ({
  x: {
    grid: { color: GRID, drawTicks: false },
    ticks: { color: MUTED, maxTicksLimit: 9, font: { size: 11 } },
    border: { color: GRID },
  },
  y: {
    grid: { color: GRID, drawTicks: false },
    ticks: { color: MUTED, font: { size: 11 } },
    border: { color: GRID },
    title: yTitle ? { display: true, text: yTitle, color: MUTED, font: { size: 11 } } : undefined,
  },
});

const tooltipStyle = {
  backgroundColor: 'rgba(9,16,28,0.96)',
  borderColor: 'rgba(255,255,255,0.14)',
  borderWidth: 1,
  titleColor: '#eaf1fb',
  bodyColor: '#c4d2e6',
  padding: 10,
  displayColors: true,
  boxWidth: 8,
  boxHeight: 8,
  usePointStyle: true,
};

const baseOptions = (extra = {}) => ({
  responsive: true,
  maintainAspectRatio: false,
  interaction: { mode: 'index', intersect: false },
  plugins: {
    legend: { labels: { color: MUTED, boxWidth: 8, boxHeight: 8, usePointStyle: true, font: { size: 11 } } },
    tooltip: tooltipStyle,
  },
  ...extra,
});

const line = (label, data, color, extra = {}) => ({
  label,
  data,
  borderColor: color,
  backgroundColor: extra.fill ? `${color}22` : color,
  borderWidth: 2,
  pointRadius: 0,
  pointHoverRadius: 3,
  tension: 0.25,
  fill: extra.fill || false,
  yAxisID: extra.yAxisID || 'y',
  borderDash: extra.dash || [],
});

async function main() {
  const res = await fetch('data.json');
  const d = await res.json();

  document.getElementById('chip-cpi').textContent = `Official CPI: ${monthLabel(d.meta.coverage.cpi.split(' to ')[0])} to ${monthLabel(d.meta.coverage.cpi.split(' to ')[1])}`;
  document.getElementById('chip-prices').textContent = `Retail prices: ${monthLabel(d.meta.coverage.prices.split(' to ')[0])} to ${monthLabel(d.meta.coverage.prices.split(' to ')[1])}`;
  document.getElementById('chip-generated').textContent = `Built ${d.meta.generated_utc.slice(0, 10)}`;

  /* KPIs */
  const kpiBox = document.getElementById('kpis');
  d.kpis.filter((k) => !k.hidden).forEach((k) => {
    const el = document.createElement('article');
    el.className = 'kpi';
    el.innerHTML = `
      <p class="kpi-label">${k.label}</p>
      <div class="kpi-value">${num(k.value, k.digits ?? (k.unit === 'EGP' ? 2 : 1))}<small>${k.unit}</small></div>
      <div class="kpi-foot"><span>${k.note}</span><span>${monthLabel(k.as_of)}</span></div>`;
    kpiBox.appendChild(el);
  });

  /* CPI charts with range control */
  const cpi = d.cpi;
  const months = cpi.map((r) => r.month);
  const foodIdx = cpi.map((r) => r.food_index);
  const genIdx = cpi.map((r) => r.general_index);
  const foodYoy = cpi.map((r) => r.food_yoy_published);
  const genYoy = cpi.map((r) => r.general_yoy);

  const idxChart = new Chart(document.getElementById('chart-index'), {
    type: 'line',
    data: { labels: months, datasets: [line('Food', foodIdx, TEAL, { fill: true }), line('All items', genIdx, BLUE)] },
    options: baseOptions({ scales: baseScales('index, 2015 = 100') }),
  });

  const yoyChart = new Chart(document.getElementById('chart-yoy'), {
    type: 'line',
    data: { labels: months, datasets: [line('Food inflation', foodYoy, TEAL, { fill: true }), line('All items', genYoy, BLUE)] },
    options: baseOptions({ scales: baseScales('percent, year on year') }),
  });

  const slice = (start) => {
    const i = months.findIndex((m) => m >= start);
    return i < 0 ? 0 : i;
  };
  const applyRange = (start) => {
    const i = slice(start);
    idxChart.data.labels = months.slice(i);
    idxChart.data.datasets[0].data = foodIdx.slice(i);
    idxChart.data.datasets[1].data = genIdx.slice(i);
    yoyChart.data.labels = months.slice(i);
    yoyChart.data.datasets[0].data = foodYoy.slice(i);
    yoyChart.data.datasets[1].data = genYoy.slice(i);
    idxChart.update();
    yoyChart.update();
  };
  document.querySelectorAll('.segmented button').forEach((btn) => {
    btn.addEventListener('click', () => {
      document.querySelectorAll('.segmented button').forEach((b) => b.classList.remove('active'));
      btn.classList.add('active');
      applyRange(btn.dataset.start);
    });
  });
  applyRange('2015-01');
  document.querySelector('.segmented button[data-start="2015-01"]').classList.add('active');

  /* Episodes callout */
  const ep = d.episodes.filter((e) => e.months_above_30 >= 3);
  if (ep.length) {
    const parts = ep.map(
      (e) => `<strong>${monthLabel(e.start_month)} to ${monthLabel(e.end_month)}</strong> (${e.months_above_30} months, peak ${num(e.peak_yoy, 1)}% in ${monthLabel(e.peak_month)})`
    );
    document.getElementById('episodes').innerHTML =
      `<strong>Episodes above 30% food inflation:</strong> ${parts.join(' · ')}. The earlier short spikes are the 2008 world food price crisis and the 2016 currency float.`;
  }

  /* Basket */
  const modern = d.baskets.modern14;
  const long = d.baskets.long6;
  const cost = modern.cost;
  new Chart(document.getElementById('chart-cost'), {
    type: 'line',
    data: {
      labels: cost.map((r) => r.month),
      datasets: [line('Cost of one unit of each of 14 items', cost.map((r) => r.cost_egp), TEAL, { fill: true })],
    },
    options: baseOptions({
      plugins: {
        legend: { display: false },
        tooltip: { ...tooltipStyle, callbacks: { label: (c) => `${num(c.parsed.y, 2)} EGP` } },
      },
      scales: baseScales('EGP'),
    }),
  });

  const baseMonth = '2021-01';
  const baseFood = (cpi.find((r) => r.month === baseMonth) || {}).food_index;
  const rebasedFood = cpi.filter((r) => r.month >= baseMonth).map((r) => (r.food_index / baseFood) * 100);
  const rebasedMonths = cpi.filter((r) => r.month >= baseMonth).map((r) => r.month);
  const basketMap = new Map(modern.series.map((r) => [r.month, r.index_value]));
  new Chart(document.getElementById('chart-basket'), {
    type: 'line',
    data: {
      labels: rebasedMonths,
      datasets: [
        line('Retail basket (14 items)', rebasedMonths.map((m) => basketMap.get(m) ?? null), TEAL),
        line('Official food CPI', rebasedFood, BLUE, { dash: [5, 4] }),
      ],
    },
    options: baseOptions({ scales: baseScales('index, 2021-01 = 100') }),
  });

  const v = d.validation.find((r) => r.basket_id === 'modern14');
  document.getElementById('validation-badge').textContent =
    `Basket vs official CPI: r = ${num(v.correlation, 2)} over ${v.months} months`;

  /* Drivers */
  const contrib = [...d.contributions].sort((a, b) => b.contribution_share_pct - a.contribution_share_pct);
  new Chart(document.getElementById('chart-contribution'), {
    type: 'bar',
    data: {
      labels: contrib.map((r) => r.display_name),
      datasets: [{
        label: 'Share of the basket annual change',
        data: contrib.map((r) => r.contribution_share_pct),
        backgroundColor: contrib.map((r) => (r.contribution_share_pct >= 0 ? 'rgba(239,91,91,0.75)' : 'rgba(63,185,80,0.75)')),
        borderRadius: 4,
      }],
    },
    options: baseOptions({
      indexAxis: 'y',
      plugins: {
        legend: { display: false },
        tooltip: { ...tooltipStyle, callbacks: { label: (c) => `${num(c.parsed.x, 1)}% of the total` } },
      },
      scales: {
        x: { grid: { color: GRID }, ticks: { color: MUTED, font: { size: 11 }, callback: (val) => `${val}%` }, border: { color: GRID } },
        y: { grid: { display: false }, ticks: { color: MUTED, font: { size: 11 } }, border: { color: GRID } },
      },
    }),
  });

  const active = d.commodities
    .filter((r) => r.latest_month >= '2026-01' && r.yoy_pct !== null)
    .sort((a, b) => a.yoy_pct - b.yoy_pct);
  new Chart(document.getElementById('chart-commodities'), {
    type: 'bar',
    data: {
      labels: active.map((r) => r.display_name),
      datasets: [{
        label: 'Year-on-year change',
        data: active.map((r) => r.yoy_pct),
        backgroundColor: active.map((r) => (r.yoy_pct >= 0 ? 'rgba(239,91,91,0.72)' : 'rgba(63,185,80,0.72)')),
        borderRadius: 4,
      }],
    },
    options: baseOptions({
      indexAxis: 'y',
      plugins: {
        legend: { display: false },
        tooltip: {
          ...tooltipStyle,
          callbacks: { label: (c) => `${num(c.parsed.x, 1)}% (${monthLabel(active[c.dataIndex].latest_month)})` },
        },
      },
      scales: {
        x: { grid: { color: GRID }, ticks: { color: MUTED, font: { size: 11 }, callback: (val) => `${val}%` }, border: { color: GRID } },
        y: { grid: { display: false }, ticks: { color: MUTED, font: { size: 11 } }, border: { color: GRID } },
      },
    }),
  });

  /* Commodity table */
  const table = document.getElementById('commodity-table');
  table.querySelector('thead').innerHTML = `<tr>
    <th>Commodity</th><th>Unit</th><th>Latest price (EGP)</th><th>Month</th>
    <th>12-month</th><th>36-month</th><th>Months of data</th></tr>`;
  const rows = d.commodities
    .filter((r) => r.latest_month >= '2026-01')
    .sort((a, b) => (b.yoy_pct ?? -999) - (a.yoy_pct ?? -999));
  table.querySelector('tbody').innerHTML = rows.map((r) => `<tr>
      <td>${r.display_name}</td>
      <td class="dim">${r.unit}</td>
      <td>${num(r.latest_price_egp, 2)}</td>
      <td class="dim">${monthLabel(r.latest_month)}</td>
      <td class="${r.yoy_pct >= 0 ? 'pos' : 'neg'}">${r.yoy_pct === null ? 'n/a' : `${num(r.yoy_pct, 1)}%`}</td>
      <td class="${r.change_3y_pct >= 0 ? 'pos' : 'neg'}">${r.change_3y_pct === null ? 'n/a' : `${num(r.change_3y_pct, 0)}%`}</td>
      <td class="dim">${r.months_of_history}</td>
    </tr>`).join('');

  /* Seasonality */
  const wanted = ['Tomatoes', 'Potatoes', 'Onions (red)', 'Cucumbers (medium sized)'];
  const palette = [TEAL, BLUE, AMBER, GREEN];
  const monthNames = ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec'];
  const seasonSets = wanted.map((c, i) => {
    const rowsFor = d.seasonality.filter((r) => r.commodity === c);
    if (!rowsFor.length) return null;
    const byMonth = new Map(rowsFor.map((r) => [r.month_num, r.seasonal_factor]));
    return line(rowsFor[0].display_name, monthNames.map((_, idx) => byMonth.get(idx + 1) ?? null), palette[i]);
  }).filter(Boolean);
  new Chart(document.getElementById('chart-season'), {
    type: 'line',
    data: { labels: monthNames, datasets: seasonSets },
    options: baseOptions({
      scales: {
        x: { grid: { color: GRID }, ticks: { color: MUTED, font: { size: 11 } }, border: { color: GRID } },
        y: { grid: { color: GRID }, ticks: { color: MUTED, font: { size: 11 }, callback: (v) => `${v.toFixed(2)}x` }, border: { color: GRID } },
      },
      plugins: {
        legend: { labels: { color: MUTED, boxWidth: 8, boxHeight: 8, usePointStyle: true, font: { size: 11 } } },
        tooltip: { ...tooltipStyle, callbacks: { label: (c) => `${c.dataset.label}: ${num(c.parsed.y, 2)}x trend` } },
      },
    }),
  });

  /* FX */
  const fx = d.fx.filter((r) => r.month >= '2015-01');
  const fxMap = new Map(d.cpi.map((r) => [r.month, r.food_yoy_published]));
  new Chart(document.getElementById('chart-fx'), {
    type: 'line',
    data: {
      labels: fx.map((r) => r.month),
      datasets: [
        line('EGP per USD', fx.map((r) => r.egp_per_usd), AMBER, { yAxisID: 'y' }),
        line('Food inflation', fx.map((r) => fxMap.get(r.month) ?? null), TEAL, { yAxisID: 'y1' }),
      ],
    },
    options: baseOptions({
      scales: {
        x: { grid: { color: GRID }, ticks: { color: MUTED, maxTicksLimit: 9, font: { size: 11 } }, border: { color: GRID } },
        y: { position: 'left', grid: { color: GRID }, ticks: { color: MUTED, font: { size: 11 } }, border: { color: GRID }, title: { display: true, text: 'EGP per USD', color: MUTED, font: { size: 11 } } },
        y1: { position: 'right', grid: { display: false }, ticks: { color: MUTED, font: { size: 11 }, callback: (v) => `${v}%` }, border: { color: GRID }, title: { display: true, text: 'food inflation, %', color: MUTED, font: { size: 11 } } },
      },
    }),
  });

  const lag = d.passthrough_2022;
  const best = lag.reduce((a, b) => (b.correlation > a.correlation ? b : a), lag[0]);
  new Chart(document.getElementById('chart-lag'), {
    type: 'bar',
    data: {
      labels: lag.map((r) => `${r.lag}m`),
      datasets: [{
        label: 'correlation (2022 onwards)',
        data: lag.map((r) => r.correlation),
        backgroundColor: lag.map((r) => (r.lag === best.lag ? 'rgba(23,197,197,0.9)' : 'rgba(27,127,196,0.55)')),
        borderRadius: 4,
      }],
    },
    options: baseOptions({
      plugins: {
        legend: { display: false },
        tooltip: { ...tooltipStyle, callbacks: { label: (c) => `r = ${num(c.parsed.y, 3)} at lag ${lag[c.dataIndex].lag} month(s)` } },
      },
      scales: {
        x: { grid: { display: false }, ticks: { color: MUTED, font: { size: 11 } }, border: { color: GRID }, title: { display: true, text: 'lag in months', color: MUTED, font: { size: 11 } } },
        y: { grid: { color: GRID }, ticks: { color: MUTED, font: { size: 11 } }, border: { color: GRID }, min: 0, max: 1 },
      },
    }),
  });

  /* Insights */
  const list = document.getElementById('insights-list');
  d.insights.forEach((it, i) => {
    const el = document.createElement('article');
    el.className = 'insight';
    el.innerHTML = `<div class="num">Insight ${String(i + 1).padStart(2, '0')}</div>
      <h3>${it.title}</h3><p>${it.body}</p><div class="q">Query: <code>${it.query}</code></div>`;
    list.appendChild(el);
  });

  /* Arabic summary, built from the same numbers */
  const kpi = Object.fromEntries(d.kpis.map((k) => [k.key, k]));
  const topDriver = d.contributions[0];
  const arMonths = ['يناير', 'فبراير', 'مارس', 'أبريل', 'مايو', 'يونيو', 'يوليو', 'أغسطس', 'سبتمبر', 'أكتوبر', 'نوفمبر', 'ديسمبر'];
  const arMonth = (m) => (m ? `${arMonths[Number(m.split('-')[1]) - 1]} ${m.split('-')[0]}` : '');
  const arNames = {
    Tomatoes: 'الطماطم', Sugar: 'السكر', Onions: 'البصل', Rice: 'الأرز', Eggs: 'البيض',
    Lentils: 'العدس', Pasta: 'المكرونة', Potatoes: 'البطاطس', 'Fresh milk': 'اللبن',
    'Chicken (farm, whole)': 'الفراخ', 'Cottonseed oil (800 g)': 'زيت القطن',
    'Wheat flour (unpacked, 72%)': 'الدقيق', 'Fava beans (dry)': 'الفول',
  };
  const ar = [
    `أعلى تضخم غذائي في السلسلة الرسمية: ${num(kpi.food_inflation_peak.value, 1)}% في ${arMonth(kpi.food_inflation_peak.as_of)}.`,
    `مؤشر الغذاء أعلى بنحو ${num(kpi.food_cpi_cumulative_since_2022_01.value, 0)}% من يناير 2022، وآخر شهر متاح فيه ${num(kpi.food_inflation_latest.value, 2)}% سنويًا مقابل ${num(kpi.general_inflation_latest.value, 2)}% للتضخم العام.`,
    `سلة 14 سلعة (وحدة من كل سلعة) بقت ${num(kpi.basket_cost_latest_modern14.value, 0)} جنيه في ${arMonth(kpi.basket_cost_latest_modern14.as_of)}، وأكبر مساهم في آخر زيادة سنوية هو ${arNames[topDriver.display_name] || topDriver.display_name} بنسبة ${num(topDriver.contribution_share_pct, 0)}%.`,
    `الدولار من ${num(kpi.egp_per_usd_2022_01.value, 2)} جنيه في يناير 2022 إلى ${num(kpi.egp_per_usd_latest.value, 2)} جنيه في ${arMonth(kpi.egp_per_usd_latest.as_of)}، وأقوى ارتباط مع تضخم الغذاء ${best.lag === 0 ? 'في نفس الشهر' : `بعد ${best.lag} شهر`} (r = ${num(best.correlation, 2)}).`,
  ];
  document.getElementById('insights-ar').innerHTML = ar.map((t) => `<li>${t}</li>`).join('');

  /* Sources and limits */
  document.getElementById('source-list').innerHTML = d.meta.sources.map((s) => `
    <li>
      <span class="src-title">${s.title}</span>
      <span class="src-meta">${s.publisher}</span><br />
      <span class="src-meta"><a href="${s.dataset_page}" target="_blank" rel="noopener">dataset page</a> · retrieved ${s.retrieved_utc.slice(0, 10)} · sha256 ${s.sha256.slice(0, 12)}…</span>
    </li>`).join('');

  const limits = [
    ...d.meta.notes,
    'The retail file is a national average. It cannot show governorate or market-level differences, so no geographic analysis is claimed here.',
    'Basket weights are equal, so the basket index measures the direction and rough size of price change, not the exact weight of food in a household budget.',
    'The WFP series stops reporting several items during 2026; the basket index keeps tracking the items that are still priced and shows how many it compared each month.',
  ];
  document.getElementById('limits-list').innerHTML = limits.map((t) => `<li>${t}</li>`).join('');

  document.getElementById('footer-note').innerHTML =
    `Egypt food inflation · official CPI ${d.meta.coverage.cpi}, retail prices ${d.meta.coverage.prices}, FX ${d.meta.coverage.fx}. ` +
    `Built with Instinct's help. Sources: WFP VAM and FAOSTAT via HDX. Generated ${d.meta.generated_utc.slice(0, 10)}.`;
}

main().catch((err) => {
  document.body.insertAdjacentHTML('afterbegin', `<pre style="color:#ff8f8f;padding:16px">${err}</pre>`);
  console.error(err);
});
