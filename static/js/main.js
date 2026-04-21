/* Smart Farm Dashboard – main.js */

const API_PREFIX = '/farm-api';

// ── DOM refs ──────────────────────────────────────────────────────────────────
const elLastUpdated     = document.getElementById('last-updated');
const elAlertBanner     = document.getElementById('alert-banner');
const elAlertText       = document.getElementById('alert-text');

const elValTemp         = document.getElementById('val-temp');
const elValHumidity     = document.getElementById('val-humidity');
const elValSoil         = document.getElementById('val-soil');

const elBarTemp         = document.getElementById('bar-temp');
const elBarHumidity     = document.getElementById('bar-humidity');
const elBarSoil         = document.getElementById('bar-soil');

const elScaleTempMid    = document.getElementById('scale-temp-mid');
const elScaleHumidityMid= document.getElementById('scale-humidity-mid');
const elScaleSoilMid    = document.getElementById('scale-soil-mid');

const elBadgeAction     = document.getElementById('badge-action');
const elBadgeCrop       = document.getElementById('badge-crop');
const elBadgeConf       = document.getElementById('badge-confidence');
const elBadgeState      = document.getElementById('badge-state');
const elBadgeConfWrap   = document.getElementById('badge-confidence-wrap');

const elHistoryBody     = document.getElementById('history-body');

const elBtnEnter        = document.getElementById('btn-enter-values');
const elBtnSimulate     = document.getElementById('btn-simulate');
const elBtnClosePanel   = document.getElementById('btn-close-panel');
const elManualPanel     = document.getElementById('manual-entry-panel');
const elManualForm      = document.getElementById('manual-form');
const elBtnApply        = document.getElementById('btn-apply');

const elInputTemp       = document.getElementById('input-temp');
const elInputHumidity   = document.getElementById('input-humidity');
const elInputSoil       = document.getElementById('input-soil');

const elToast           = document.getElementById('toast');

// ── State helpers ─────────────────────────────────────────────────────────────

function getTempState(t) {
  if (t < 15) return 'cold';
  if (t > 30) return 'warning';
  return 'optimal';
}
function getHumidityState(h) {
  if (h < 40) return 'dry';
  if (h > 80) return 'humid';
  return 'optimal';
}
function getSoilState(s) {
  if (s < 300) return 'critical';
  if (s < 700) return 'warning';
  return 'optimal';
}

function stateMidLabel(state, type) {
  if (type === 'temp') {
    if (state === 'cold') return 'Cold';
    if (state === 'warning') return 'Warning';
    return 'Optimal';
  }
  if (type === 'humidity') {
    if (state === 'dry') return 'Dry';
    if (state === 'humid') return 'Humid';
    return 'Optimal';
  }
  if (type === 'soil') {
    if (state === 'critical') return 'Critical';
    if (state === 'warning') return 'Warning';
    return 'Optimal';
  }
}

// ── Render ────────────────────────────────────────────────────────────────────

function formatTime(iso) {
  const d = new Date(iso);
  return d.toLocaleTimeString([], { hour: '2-digit', minute: '2-digit', second: '2-digit' });
}

function applyState(valueEl, barEl, state) {
  const states = ['optimal', 'warning', 'critical', 'cold', 'dry', 'humid'];
  states.forEach(s => {
    valueEl.classList.remove(s);
    barEl.classList.remove(s);
  });
  valueEl.classList.add(state);
  barEl.classList.add(state);
}

function renderDashboard(data) {
  const { temperature, humidity, soil_moisture, timestamp, analysis } = data;

  // Timestamp
  elLastUpdated.textContent = formatTime(timestamp);

  // Alert
  if (analysis && analysis.alert) {
    elAlertText.textContent = analysis.alert;
    elAlertBanner.style.display = 'flex';
  } else {
    elAlertBanner.style.display = 'none';
  }

  // Temperature card
  const tState = getTempState(temperature);
  elValTemp.textContent = temperature.toFixed(1);
  elBarTemp.style.width = `${(temperature / 50) * 100}%`;
  elScaleTempMid.textContent = stateMidLabel(tState, 'temp');
  applyState(elValTemp, elBarTemp, tState);

  // Humidity card
  const hState = getHumidityState(humidity);
  elValHumidity.textContent = humidity.toFixed(1);
  elBarHumidity.style.width = `${(humidity / 100) * 100}%`;
  elScaleHumidityMid.textContent = stateMidLabel(hState, 'humidity');
  applyState(elValHumidity, elBarHumidity, hState);

  // Soil moisture card
  const sState = getSoilState(soil_moisture);
  elValSoil.textContent = soil_moisture.toFixed(1);
  elBarSoil.style.width = `${(soil_moisture / 1024) * 100}%`;
  elScaleSoilMid.textContent = stateMidLabel(sState, 'soil');
  applyState(elValSoil, elBarSoil, sState);

  // System intelligence badges
  if (analysis) {
    elBadgeAction.textContent = analysis.irrigation_recommendation || '—';
    elBadgeCrop.textContent   = analysis.crop_suggestion ? `🌱 ${analysis.crop_suggestion}` : '—';

    const conf = analysis.ml_confidence != null
      ? `${(analysis.ml_confidence * 100).toFixed(1)}%`
      : '—';
    elBadgeConf.textContent = conf;

    elBadgeConfWrap.className = 'decision-badge ' +
      ((analysis.ml_confidence || 0) > 0.8 ? 'badge-success' : 'badge-warning');

    elBadgeState.textContent = `${analysis.soil_state || '—'} / ${analysis.temp_state || '—'}`;
  }
}

function renderHistory(readings) {
  if (!readings || readings.length === 0) {
    elHistoryBody.innerHTML = '<tr><td colspan="6" class="empty-row">No history yet.</td></tr>';
    return;
  }
  const rows = [...readings].reverse().map(r => {
    const a = r.analysis || {};
    return `<tr>
      <td>${formatTime(r.timestamp)}</td>
      <td>${Number(r.temperature).toFixed(1)}</td>
      <td>${Number(r.humidity).toFixed(1)}</td>
      <td>${Number(r.soil_moisture).toFixed(0)}</td>
      <td>${a.crop_suggestion || '—'}</td>
      <td>${a.irrigation_recommendation || '—'}</td>
    </tr>`;
  }).join('');
  elHistoryBody.innerHTML = rows;
}

// ── Data fetching ─────────────────────────────────────────────────────────────

async function fetchSensorData() {
  try {
    const res = await fetch(`${API_PREFIX}/sensor-data`);
    if (!res.ok) throw new Error('Bad response');
    const data = await res.json();
    renderDashboard(data);
  } catch (e) {
    console.error('Fetch error:', e);
  }
}

async function fetchHistory() {
  try {
    const res = await fetch(`${API_PREFIX}/history`);
    if (!res.ok) throw new Error('Bad response');
    const data = await res.json();
    renderHistory(data.readings || []);
  } catch (e) {
    console.error('History fetch error:', e);
  }
}

function dotClass(score) {
  if (score >= 75) return 'good';
  if (score >= 45) return 'ok';
  return 'poor';
}

function renderCropAdvisor(crops) {
  if (!crops || crops.length === 0) return;

  const top = crops[0];
  document.getElementById('top-crop-emoji').textContent = top.emoji;
  document.getElementById('top-crop-name').textContent  = top.name;
  document.getElementById('top-crop-note').textContent  = top.notes;
  document.getElementById('top-crop-score').textContent = `${top.score}%`;

  const list = document.getElementById('crop-list');
  list.innerHTML = crops.map((crop, i) => {
    const matchClass = crop.score >= 75 ? 'top-match' : crop.score >= 45 ? 'good-match' : 'poor-match';
    return `
      <div class="crop-row ${matchClass}">
        <div class="crop-row-emoji">${crop.emoji}</div>
        <div class="crop-row-body">
          <div class="crop-row-header">
            <span class="crop-row-name">${crop.name}</span>
            <span class="crop-row-pct">${crop.score}%</span>
          </div>
          <div class="crop-row-bar-track">
            <div class="crop-row-bar" style="width:${crop.score}%"></div>
          </div>
          <div class="crop-row-factors">
            <span class="crop-factor">
              <span class="crop-factor-dot ${dotClass(crop.soil_score)}"></span>
              Soil ${crop.soil_score}%
            </span>
            <span class="crop-factor">
              <span class="crop-factor-dot ${dotClass(crop.temp_score)}"></span>
              Temp ${crop.temp_score}%
            </span>
            <span class="crop-factor">
              <span class="crop-factor-dot ${dotClass(crop.hum_score)}"></span>
              Humidity ${crop.hum_score}%
            </span>
            <span class="crop-factor" style="margin-left:auto;color:#9ca3af;font-style:italic;">
              Ideal soil: ${crop.ideal_soil} · ${crop.ideal_temp}
            </span>
          </div>
        </div>
        <div class="crop-row-rank">#${i + 1}</div>
      </div>`;
  }).join('');
}

async function fetchCropSuggestions() {
  try {
    const res = await fetch(`${API_PREFIX}/crop-suggestions`);
    if (!res.ok) throw new Error('Bad response');
    const data = await res.json();
    renderCropAdvisor(data.crops || []);
  } catch (e) {
    console.error('Crop suggestions error:', e);
  }
}

async function fetchAll() {
  await Promise.all([fetchSensorData(), fetchHistory(), fetchCropSuggestions()]);
}

// ── Toast ─────────────────────────────────────────────────────────────────────

let toastTimer = null;
function showToast(msg, isError = false) {
  elToast.textContent = msg;
  elToast.className = 'toast' + (isError ? ' error' : '');
  elToast.style.display = 'block';
  if (toastTimer) clearTimeout(toastTimer);
  toastTimer = setTimeout(() => { elToast.style.display = 'none'; }, 3000);
}

// ── Simulate button ───────────────────────────────────────────────────────────

elBtnSimulate.addEventListener('click', async () => {
  elBtnSimulate.disabled = true;
  elBtnSimulate.textContent = 'Simulating…';
  try {
    const res = await fetch(`${API_PREFIX}/simulate`, { method: 'POST' });
    if (!res.ok) throw new Error();
    const data = await res.json();
    renderDashboard(data);
    await Promise.all([fetchHistory(), fetchCropSuggestions()]);
    showToast('New sensor readings generated.');
  } catch {
    showToast('Simulation failed.', true);
  } finally {
    elBtnSimulate.disabled = false;
    elBtnSimulate.innerHTML = `<svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><rect x="3" y="3" width="18" height="18" rx="2"/><path d="M3 9h18M9 21V9"/></svg> Simulate Sensor Data`;
  }
});

// ── Manual entry panel ────────────────────────────────────────────────────────

elBtnEnter.addEventListener('click', () => {
  const visible = elManualPanel.style.display !== 'none';
  elManualPanel.style.display = visible ? 'none' : 'block';
});

elBtnClosePanel.addEventListener('click', () => {
  elManualPanel.style.display = 'none';
});

elManualForm.addEventListener('submit', async (e) => {
  e.preventDefault();
  const temp  = parseFloat(elInputTemp.value);
  const hum   = parseFloat(elInputHumidity.value);
  const soil  = parseFloat(elInputSoil.value);

  if (isNaN(temp) || isNaN(hum) || isNaN(soil)) {
    showToast('Please enter valid numbers for all fields.', true);
    return;
  }

  elBtnApply.disabled = true;
  elBtnApply.textContent = 'Updating…';

  try {
    const res = await fetch(`${API_PREFIX}/sensor-data`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ temperature: temp, humidity: hum, soil_moisture: soil }),
    });
    if (!res.ok) throw new Error();
    const data = await res.json();
    renderDashboard(data);
    await Promise.all([fetchHistory(), fetchCropSuggestions()]);
    elManualPanel.style.display = 'none';
    elManualForm.reset();
    showToast('Sensor readings updated successfully.');
  } catch {
    showToast('Failed to submit values.', true);
  } finally {
    elBtnApply.disabled = false;
    elBtnApply.innerHTML = `<svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><line x1="22" y1="2" x2="11" y2="13"/><polygon points="22 2 15 22 11 13 2 9 22 2"/></svg> Apply Values`;
  }
});

// ── Smooth nav scroll ─────────────────────────────────────────────────────────
document.querySelectorAll('.nav-link').forEach(link => {
  link.addEventListener('click', e => {
    const href = link.getAttribute('href');
    if (href && href.startsWith('#')) {
      e.preventDefault();
      document.querySelector(href)?.scrollIntoView({ behavior: 'smooth' });
      document.querySelectorAll('.nav-link').forEach(l => l.classList.remove('active'));
      link.classList.add('active');
    }
  });
});

// ── Init ──────────────────────────────────────────────────────────────────────
fetchAll();
setInterval(fetchAll, 5000);
