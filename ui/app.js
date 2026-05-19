/* ── Autonomous AI Engineer — Dashboard App ── */

const API = window.location.origin;
const WS_URL = `ws://${window.location.host}/ws`;

let ws = null;
let wsReconnectTimer = null;
let state = {
  training: null,
  topics: [],
  agents: [],
  events: [],
  approvals: [],
  knowledge: [],
  reflections: [],
  resources: null,
  totalTokens: 0,
  totalCost: 0,
  eventCount: 0,
  topicFilter: 'all',
};

/* ── WebSocket ── */
function connectWS() {
  ws = new WebSocket(WS_URL);

  ws.onopen = () => {
    setWsStatus(true);
    clearTimeout(wsReconnectTimer);
  };

  ws.onmessage = (e) => {
    const msg = JSON.parse(e.data);
    handleMessage(msg);
  };

  ws.onclose = () => {
    setWsStatus(false);
    wsReconnectTimer = setTimeout(connectWS, 3000);
  };

  ws.onerror = () => {
    setWsStatus(false);
  };
}

function handleMessage(msg) {
  switch (msg.type) {
    case 'connected':
      document.getElementById('stat-ws').textContent = msg.payload.connections || 1;
      break;

    case 'snapshot':
      state.training = msg.payload.training;
      state.topics = msg.payload.topics || [];
      if (msg.payload.recent_events) {
        state.events = msg.payload.recent_events;
        renderRecentEvents();
      }
      updateDashboard();
      renderTopicsTable();
      break;

    case 'event':
      handleEvent(msg.payload);
      break;
  }
}

function handleEvent(event) {
  state.eventCount++;
  document.getElementById('stat-events').textContent = state.eventCount;

  state.events.unshift(event);
  if (state.events.length > 50) state.events.pop();

  // Update tokens/cost from agent events
  if (event.type === 'agent.tokens_used') {
    state.totalTokens = event.data.total_tokens || state.totalTokens;
    state.totalCost = event.data.total_cost_usd || state.totalCost;
    document.getElementById('stat-tokens').textContent = fmtNum(state.totalTokens);
    document.getElementById('stat-cost').textContent = '$' + state.totalCost.toFixed(4);
  }

  // Update training state
  if (event.type.startsWith('curriculum.')) {
    fetchTrainingProgress();
  }

  // Add to live feed
  addFeedLine(event);
  renderRecentEvents();
}

/* ── API calls ── */
async function fetchTrainingProgress() {
  try {
    const r = await fetch(`${API}/api/training/progress`);
    state.training = await r.json();
    updateDashboard();
  } catch(e) {}
}

async function fetchTopics() {
  try {
    const r = await fetch(`${API}/api/training/topics`);
    const d = await r.json();
    state.topics = d.topics || [];
    renderTopicsTable();
  } catch(e) {}
}

async function fetchAgents() {
  try {
    const r = await fetch(`${API}/api/agents/status`);
    const d = await r.json();
    state.agents = d.agents || [];
    renderAgents();
  } catch(e) {}
}

async function fetchApprovals() {
  try {
    const r = await fetch(`${API}/api/agents/pending-approvals`);
    const d = await r.json();
    state.approvals = d.approvals || [];
    renderApprovals();
    updateApprovalBadge();
  } catch(e) {}
}

async function fetchKnowledge() {
  try {
    const r = await fetch(`${API}/api/audit/knowledge?limit=20`);
    const d = await r.json();
    state.knowledge = d.entries || [];
    renderKnowledge();
  } catch(e) {}
}

async function fetchReflections() {
  try {
    const r = await fetch(`${API}/api/audit/reflections?limit=20`);
    const d = await r.json();
    state.reflections = d.reflections || [];
    renderReflections();
  } catch(e) {}
}

async function fetchAuditLog() {
  try {
    const r = await fetch(`${API}/api/audit/logs?limit=50`);
    const d = await r.json();
    renderAuditLog(d.logs || []);
  } catch(e) {}
}

async function trainingControl(action) {
  try {
    const res = await fetch(`${API}/api/training/${action}`, { method: 'POST' });
    const d = await res.json();
    setTimeout(fetchTrainingProgress, 500);
    setTimeout(fetchTopics, 800);
  } catch(e) { console.error('trainingControl', action, e); }
}

/* ── Learning Journal ── */
let _journalSSE = null;
let _journalEntries = [];

function startJournalStream() {
  if (_journalSSE) return;
  _journalSSE = new EventSource(`${API}/api/journal/stream`);
  _journalSSE.onmessage = (e) => {
    const entry = JSON.parse(e.data);
    if (entry.type === 'connected') return;
    _journalEntries.unshift(entry);
    if (_journalEntries.length > 200) _journalEntries.pop();
    appendJournalEntry(entry);
  };
  _journalSSE.onerror = () => {
    _journalSSE = null;
    setTimeout(startJournalStream, 3000);
  };
}

async function fetchJournalHistory() {
  try {
    const r = await fetch(`${API}/api/journal/entries?limit=80`);
    const d = await r.json();
    _journalEntries = d.entries || [];
    renderJournal();
  } catch(e) {}
}

function renderJournal() {
  const feed = document.getElementById('journal-feed');
  if (!feed) return;
  if (!_journalEntries.length) {
    feed.innerHTML = '<div class="empty-state">Waiting for learning activity...</div>';
    return;
  }
  feed.innerHTML = _journalEntries.slice(0, 80).map(e => journalEntryHTML(e)).join('');
}

function appendJournalEntry(entry) {
  renderDashJournal();
  const feed = document.getElementById('journal-feed');
  if (!feed) return;
  // Remove empty-state if present
  const empty = feed.querySelector('.empty-state');
  if (empty) empty.remove();

  const div = document.createElement('div');
  div.innerHTML = journalEntryHTML(entry);
  feed.insertBefore(div.firstElementChild, feed.firstChild);

  // Cap displayed entries
  while (feed.children.length > 100) feed.removeChild(feed.lastChild);

  if (document.getElementById('journal-scroll')?.checked) {
    feed.scrollTop = 0;
  }
}

function journalEntryHTML(e) {
  return `
    <div class="j-entry ${e.kind}">
      <span class="j-ts">${fmtTime(e.timestamp)}</span>
      <span class="j-kind ${e.kind}">${e.kind}</span>
      <div class="j-body">
        <div class="j-msg">${esc(e.message)}</div>
        ${e.detail ? `<div class="j-detail">${esc(e.detail)}</div>` : ''}
      </div>
    </div>`;
}

function clearJournal() {
  _journalEntries = [];
  const feed = document.getElementById('journal-feed');
  if (feed) feed.innerHTML = '<div class="empty-state">Cleared</div>';
}

async function approveAction(sessionId) {
  await fetch(`${API}/api/agents/approve/${sessionId}`, { method: 'POST' });
  fetchApprovals();
}

async function rejectAction(sessionId) {
  await fetch(`${API}/api/agents/reject/${sessionId}`, { method: 'POST' });
  fetchApprovals();
}

/* ── Render: Dashboard ── */
function updateDashboard() {
  if (!state.training) return;
  const t = state.training;

  // Stats
  document.getElementById('stat-topics-done').textContent = t.completed || 0;
  document.getElementById('stat-in-progress').textContent = t.in_progress || 0;
  document.getElementById('trend-topics').textContent = (t.percent_complete || 0) + '%';

  // Overall bar
  const pct = t.percent_complete || 0;
  document.getElementById('overall-progress-bar').style.width = pct + '%';
  document.getElementById('overall-pct').textContent = pct + '%';

  // Phase bars
  const ps = t.phase_stats || {};
  ['1','2','3'].forEach(p => {
    const ps_p = ps[`phase_${p}`] || { percent: 0 };
    document.getElementById(`phase${p}-bar`).style.width = ps_p.percent + '%';
    document.getElementById(`phase${p}-pct`).textContent = ps_p.percent + '%';
  });

  // Training status badge + button states
  const badge = document.getElementById('training-status-badge');
  const btnStart = document.getElementById('btn-start');
  const btnPause = document.getElementById('btn-pause');
  const btnStop  = document.getElementById('btn-stop');
  if (t.running && !t.paused) {
    badge.textContent = '● Running';
    badge.className = 'card-badge running';
    if (btnStart) { btnStart.textContent = '▶ Running'; btnStart.disabled = true; }
    if (btnPause) { btnPause.textContent = '⏸ Pause'; btnPause.disabled = false; }
    if (btnStop)  { btnStop.disabled = false; }
  } else if (t.paused) {
    badge.textContent = '⏸ Paused';
    badge.className = 'card-badge paused';
    if (btnStart) { btnStart.textContent = '▶ Resume'; btnStart.disabled = false; }
    if (btnPause) { btnPause.textContent = '⏸ Paused'; btnPause.disabled = true; }
    if (btnStop)  { btnStop.disabled = false; }
  } else {
    badge.textContent = 'Idle';
    badge.className = 'card-badge';
    if (btnStart) { btnStart.textContent = '▶ Start'; btnStart.disabled = false; }
    if (btnPause) { btnPause.textContent = '⏸ Pause'; btnPause.disabled = true; }
    if (btnStop)  { btnStop.disabled = true; }
  }

  // CPU/RAM from resources cache
  if (state.resources) {
    const r = state.resources;
    document.getElementById('stat-cpu').textContent = r.cpu.percent.toFixed(1) + '%';
    document.getElementById('stat-ram').textContent = r.memory.percent.toFixed(1) + '%';
  }

  // Current topic
  const ct = t.current_topic;
  const ctEl = document.getElementById('current-topic-card');
  if (ct) {
    ctEl.innerHTML = `
      <div class="current-topic">
        <div class="ct-phase">Phase ${ct.phase}</div>
        <div class="ct-topic">${esc(ct.topic)}</div>
        <div class="ct-category">${esc(ct.category || '')}</div>
        <div class="ct-status">
          ${ct.status === 'in_progress' ? '<span class="spinner"></span>' : ''}
          ${esc(ct.status)}
        </div>
      </div>`;
  } else {
    ctEl.innerHTML = '<div class="empty-state">No active training session</div>';
  }
}

function renderRecentEvents() {
  const el = document.getElementById('recent-events');
  if (!state.events.length) {
    el.innerHTML = '<div class="empty-state">No events yet</div>';
    return;
  }
  el.innerHTML = state.events.slice(0, 20).map(e => `
    <div class="event-item">
      <span class="event-time">${fmtTime(e.timestamp)}</span>
      <span class="event-type">${esc(e.type)}</span>
      <span class="event-detail">${esc(summarizeData(e.data))}</span>
    </div>`).join('');
}

/* ── Render: Training tab ── */
function renderTopicsTable() {
  // Phase summary cards
  const ps = state.training?.phase_stats || {};
  const phaseColors = { 1: 'var(--phase1)', 2: 'var(--phase2)', 3: 'var(--phase3)' };
  const phaseNames = { 1: 'Phase 1 — CS Foundations', 2: 'Phase 2 — Languages', 3: 'Phase 3 — Specialization' };
  const psRow = document.getElementById('phase-summary-row');
  if (psRow) {
    psRow.innerHTML = [1, 2, 3].map(p => {
      const data = ps[`phase_${p}`] || { total: 0, completed: 0, percent: 0 };
      const pending = data.total - data.completed;
      return `
        <div class="phase-summary-card">
          <div class="ps-header">
            <div class="ps-title">${phaseNames[p]}</div>
            <div class="ps-pct" style="color:${phaseColors[p]}">${data.percent}%</div>
          </div>
          <div class="ps-bar-wrap">
            <div class="ps-bar" style="width:${data.percent}%;background:${phaseColors[p]}"></div>
          </div>
          <div class="ps-stats">
            <div>Done: <span>${data.completed}</span></div>
            <div>Left: <span>${pending}</span></div>
            <div>Total: <span>${data.total}</span></div>
          </div>
        </div>`;
    }).join('');
  }

  // Grouped curriculum
  const filter = state.topicFilter;
  const currentTopic = state.training?.current_topic?.topic;
  const grouped = {};
  for (const t of state.topics) {
    if (filter !== 'all' && t.status !== filter) continue;
    const key = `phase_${t.phase}`;
    if (!grouped[key]) grouped[key] = { phase: t.phase, topics: [] };
    grouped[key].topics.push(t);
  }

  const container = document.getElementById('curriculum-grouped');
  if (!container) return;
  if (!Object.keys(grouped).length) {
    container.innerHTML = '<div class="empty-state">No topics match the filter</div>';
    return;
  }

  container.innerHTML = Object.values(grouped).map(g => {
    const done = g.topics.filter(t => t.status === 'completed').length;
    const pct = g.topics.length ? Math.round(done / g.topics.length * 100) : 0;
    const topicRows = g.topics.map(t => {
      const isCurrent = t.topic === currentTopic && t.status === 'in_progress';
      return `
        <div class="topic-card ${isCurrent ? 'is-current' : ''}">
          <div class="tc-num">${t.index + 1}</div>
          <div class="tc-info">
            <div class="tc-topic">${isCurrent ? '<span class="spinner" style="margin-right:5px"></span>' : ''}${esc(t.topic)}</div>
            <div class="tc-category">${esc(t.category)}</div>
            ${t.competency_check ? `<div class="tc-check">✦ ${esc(t.competency_check)}</div>` : ''}
            <div class="tc-depth">${esc(t.depth || 'intermediate')}</div>
          </div>
          <div>
            <span class="status-pill ${t.status}">${esc(t.status.replace('_', ' '))}</span>
          </div>
          <div class="tc-score">
            <div class="score-bar">
              <div class="score-mini-bar"><div class="score-fill" style="width:${(t.score*100).toFixed(0)}%"></div></div>
              <span class="score-txt">${(t.score*100).toFixed(0)}%</span>
            </div>
            <div style="font-size:10px;color:var(--text-muted);margin-top:3px">${t.attempts} attempt${t.attempts !== 1 ? 's' : ''}</div>
          </div>
          <div style="font-size:11px;color:var(--text-muted)">${t.completed_at ? fmtDate(t.completed_at) : '—'}</div>
          <div class="tc-actions">
            <button class="btn btn-sm" onclick="skipTopic(${t.index})" title="Skip">⏭</button>
            <button class="btn btn-sm" onclick="retryTopic(${t.index})" title="Retry">🔄</button>
          </div>
        </div>`;
    }).join('');

    return `
      <div class="curriculum-phase">
        <div class="phase-group-header" onclick="togglePhase(${g.phase})">
          <span class="pg-phase-tag phase-tag p${g.phase}">Phase ${g.phase}</span>
          <span class="pg-title">${phaseNames[g.phase]}</span>
          <span class="pg-count">${done}/${g.topics.length}</span>
          <span class="pg-progress" style="color:${phaseColors[g.phase]}">${pct}% ▾</span>
        </div>
        <div class="phase-topics" id="phase-topics-${g.phase}">
          ${topicRows}
        </div>
      </div>`;
  }).join('');
}

function togglePhase(phase) {
  const el = document.getElementById(`phase-topics-${phase}`);
  if (el) el.style.display = el.style.display === 'none' ? '' : 'none';
}

async function skipTopic(i) {
  await fetch(`${API}/api/training/skip/${i}`, { method: 'POST' });
  fetchTopics();
}

async function retryTopic(i) {
  await fetch(`${API}/api/training/retry/${i}`, { method: 'POST' });
  fetchTopics();
}

/* ── Render: Agents ── */
function renderAgents() {
  const grid = document.getElementById('agents-grid');
  if (!state.agents.length) {
    grid.innerHTML = '<div class="empty-state">No agents initialized yet</div>';
    return;
  }

  const icons = { orchestrator: '🧠', researcher: '🔍', builder: '⚙️', validator: '🛡️' };
  grid.innerHTML = state.agents.map(a => `
    <div class="agent-card">
      <div class="agent-header">
        <div class="agent-avatar">${icons[a.agent_type] || '🤖'}</div>
        <div>
          <div class="agent-name">${esc(a.agent_type.charAt(0).toUpperCase() + a.agent_type.slice(1))}</div>
          <div class="agent-id">${esc(a.agent_id)}</div>
        </div>
        <div style="margin-left:auto">
          <span class="status-pill ${mapStateToClass(a.state)}">${esc(a.state)}</span>
        </div>
      </div>
      <div class="agent-task" title="${esc(a.current_task)}">${esc(a.current_task || 'Idle')}</div>
      <div class="agent-meta">
        <div class="agent-meta-item">
          <div class="agent-meta-label">Tokens</div>
          <div class="agent-meta-value">${fmtNum(a.total_tokens)}</div>
        </div>
        <div class="agent-meta-item">
          <div class="agent-meta-label">Cost</div>
          <div class="agent-meta-value">$${(a.total_cost_usd||0).toFixed(4)}</div>
        </div>
      </div>
    </div>`).join('');
}

function mapStateToClass(s) {
  const m = { IDLE: 'pending', LEARN: 'in_progress', EXECUTING: 'in_progress', COMPLETED: 'completed', FAILED: 'failed' };
  return m[s] || 'pending';
}

/* ── Render: Live feed ── */
function addFeedLine(event) {
  const feed = document.getElementById('live-feed');
  const data = summarizeData(event.data);
  const line = document.createElement('div');
  line.className = 'feed-line';
  line.innerHTML = `
    <span class="feed-ts">${fmtTime(event.timestamp)}</span>
    <span class="feed-evt">${esc(event.type)}</span>
    <span class="feed-src">${esc(event.source || '')}</span>
    <span class="feed-data">${esc(data)}</span>`;
  feed.appendChild(line);
  if (document.getElementById('auto-scroll').checked) {
    feed.scrollTop = feed.scrollHeight;
  }
  // Cap at 200 entries
  while (feed.children.length > 200) feed.removeChild(feed.firstChild);
}

function clearActivity() {
  document.getElementById('live-feed').innerHTML = '';
}

/* ── Render: Memory tab ── */
function renderKnowledge() {
  const el = document.getElementById('knowledge-list');
  if (!state.knowledge.length) {
    el.innerHTML = '<div class="empty-state">No knowledge stored yet</div>';
    return;
  }
  el.innerHTML = state.knowledge.map(k => `
    <div class="k-item">
      <div class="k-category">${esc(k.category)}</div>
      <div class="k-topic">${esc(k.topic)}</div>
      <div class="k-content">${esc(k.content)}</div>
      <div class="k-meta">conf: ${(k.confidence*100).toFixed(0)}% · ${fmtDate(k.created_at)}</div>
    </div>`).join('');
}

function renderReflections() {
  const el = document.getElementById('reflection-list');
  if (!state.reflections.length) {
    el.innerHTML = '<div class="empty-state">No reflections yet</div>';
    return;
  }
  el.innerHTML = state.reflections.map(r => `
    <div class="r-item">
      <div class="r-task">${esc(r.task)}</div>
      <span class="r-outcome ${r.outcome}">${esc(r.outcome)}</span>
      <div class="r-lesson">${esc(r.lesson_learned)}</div>
      <div class="k-meta">conf: ${(r.confidence*100).toFixed(0)}% · ${fmtDate(r.timestamp)}</div>
    </div>`).join('');
}

/* ── Render: Approvals ── */
function renderApprovals() {
  const el = document.getElementById('approvals-list');
  if (!state.approvals.length) {
    el.innerHTML = `<div class="empty-state"><div class="empty-icon">✅</div><div>No pending approvals — all clear!</div></div>`;
    return;
  }
  el.innerHTML = state.approvals.map(a => `
    <div class="approval-card">
      <div class="approval-header">
        <div class="approval-title">${esc(a.objective)}</div>
        <span class="risk-badge risk-${a.risk_tier}">Tier ${a.risk_tier} — ${esc(a.risk_tier_label)}</span>
      </div>
      <div class="approval-body">
        <div class="approval-label">Planned Actions</div>
        <ul>${(a.planned_actions||[]).map(x => `<li>${esc(x)}</li>`).join('')}</ul>
        <div class="approval-label" style="margin-top:10px">Expected Result</div>
        <p>${esc(a.expected_result)}</p>
        <div class="approval-label" style="margin-top:10px">Potential Risks</div>
        <ul>${(a.potential_risks||[]).map(x => `<li>${esc(x)}</li>`).join('')}</ul>
        <div class="approval-label" style="margin-top:10px">Blast Radius</div>
        <p>${esc(a.blast_radius)}</p>
        <div class="approval-label" style="margin-top:10px">Rollback Strategy</div>
        <p>${esc(a.rollback_strategy)}</p>
        <div class="approval-label" style="margin-top:10px">Estimated Duration</div>
        <p>${esc(a.estimated_duration)}</p>
      </div>
      <div class="approval-actions">
        <button class="btn btn-success" onclick="approveAction('${esc(a.session_id)}')">✅ Approve</button>
        <button class="btn btn-danger" onclick="rejectAction('${esc(a.session_id)}')">❌ Reject</button>
      </div>
    </div>`).join('');
}

function updateApprovalBadge() {
  const badge = document.getElementById('approval-badge');
  const count = state.approvals.length;
  badge.textContent = count;
  badge.classList.toggle('visible', count > 0);
}

/* ── Resources tab ── */
async function fetchResources() {
  try {
    const r = await fetch(`${API}/api/resources/snapshot`);
    const d = await r.json();
    renderResources(d);
  } catch(e) {}
}

function renderResources(d) {
  state.resources = d;

  // Update dashboard stat cards if visible
  const cpuEl = document.getElementById('stat-cpu');
  const ramEl = document.getElementById('stat-ram');
  if (cpuEl) cpuEl.textContent = d.cpu.percent.toFixed(1) + '%';
  if (ramEl) ramEl.textContent = d.memory.percent.toFixed(1) + '%';

  // Update dashboard mini-panel
  renderDashResources(d);

  // CPU
  const cpuPct = d.cpu.percent;
  document.getElementById('res-cpu-pct').textContent = cpuPct.toFixed(1) + '%';
  const cpuBar = document.getElementById('res-cpu-bar');
  cpuBar.style.width = cpuPct + '%';
  cpuBar.className = 'gauge-bar cpu-bar' + (cpuPct > 90 ? ' crit' : cpuPct > 70 ? ' warn' : '');
  document.getElementById('res-cpu-sub').textContent =
    `${d.cpu.cores_logical} logical · ${d.cpu.cores_physical} physical · ${d.cpu.freq_mhz} MHz`;

  // Per-core bars
  const coreRow = document.getElementById('res-per-core');
  coreRow.innerHTML = (d.cpu.per_core || []).map(pct => {
    const h = Math.max(2, Math.round(pct / 100 * 28));
    return `<div class="core-bar" style="height:${h}px" title="${pct}%"></div>`;
  }).join('');

  // Memory
  const memPct = d.memory.percent;
  document.getElementById('res-mem-pct').textContent = memPct.toFixed(1) + '%';
  const memBar = document.getElementById('res-mem-bar');
  memBar.style.width = memPct + '%';
  memBar.className = 'gauge-bar mem-bar' + (memPct > 90 ? ' crit' : memPct > 75 ? ' warn' : '');
  document.getElementById('res-mem-sub').textContent = `${d.memory.used_fmt} used of ${d.memory.total_fmt}`;
  document.getElementById('res-swap').textContent = `Swap: ${d.swap.used_fmt} / ${d.swap.total_fmt} (${d.swap.percent.toFixed(1)}%)`;

  // Disk
  const diskPct = d.disk.percent;
  document.getElementById('res-disk-pct').textContent = diskPct.toFixed(1) + '%';
  const diskBar = document.getElementById('res-disk-bar');
  diskBar.style.width = diskPct + '%';
  diskBar.className = 'gauge-bar disk-bar' + (diskPct > 90 ? ' crit' : diskPct > 75 ? ' warn' : '');
  document.getElementById('res-disk-sub').textContent = `${d.disk.used_fmt} used · ${d.disk.free_fmt} free`;

  // Network
  document.getElementById('res-net-rx').textContent = d.network.rx_bps_fmt;
  document.getElementById('res-net-tx').textContent = d.network.tx_bps_fmt;
  document.getElementById('res-net-total').textContent = `Total RX: ${d.network.total_rx} · TX: ${d.network.total_tx}`;

  // Load average
  document.getElementById('res-load1').textContent = d.cpu.load_1m;
  document.getElementById('res-load5').textContent = d.cpu.load_5m;
  document.getElementById('res-load15').textContent = d.cpu.load_15m;

  // System info
  const uptime = d.system.uptime;
  document.getElementById('res-sysinfo').innerHTML = `
    <tr><td>Uptime</td><td>${esc(uptime)}</td></tr>
    <tr><td>Processes</td><td>${d.system.process_count}</td></tr>
    <tr><td>CPU cores</td><td>${d.cpu.cores_logical} logical / ${d.cpu.cores_physical} physical</td></tr>
    <tr><td>Max freq</td><td>${d.cpu.freq_max_mhz} MHz</td></tr>
    <tr><td>Total RAM</td><td>${d.memory.total_fmt}</td></tr>
    <tr><td>Available RAM</td><td>${d.memory.available_fmt}</td></tr>
    <tr><td>Disk total</td><td>${d.disk.total_fmt}</td></tr>
  `;

  // Proc count
  document.getElementById('res-proc-count').textContent = `${d.system.process_count} processes`;

  // Ollama memory estimate (find ollama process)
  const ollamaProc = (d.system.top_processes || []).find(p => p.name === 'ollama');
  document.getElementById('res-ollama-mem').textContent = ollamaProc
    ? `~${ollamaProc.mem.toFixed(1)}% of RAM`
    : 'Running (check ollama list)';

  // Top processes
  document.getElementById('res-procs').innerHTML = (d.system.top_processes || []).map(p => `
    <tr>
      <td style="font-family:var(--mono);color:var(--text-muted)">${p.pid}</td>
      <td>${esc(p.name)}</td>
      <td><span style="color:${p.cpu > 50 ? 'var(--danger)' : p.cpu > 20 ? 'var(--warning)' : 'var(--text)'}">${p.cpu}%</span></td>
      <td>${p.mem.toFixed(1)}%</td>
    </tr>`).join('');
}

/* ── Render: Dashboard resource mini-panel ── */
function renderDashResources(d) {
  const el = document.getElementById('dash-resources');
  if (!el) return;
  const cpuCls = d.cpu.percent > 90 ? 'crit' : d.cpu.percent > 70 ? 'warn' : '';
  const memCls = d.memory.percent > 90 ? 'crit' : d.memory.percent > 75 ? 'warn' : '';
  el.innerHTML = `
    <div class="dash-res-row">
      <span class="dash-res-label">CPU</span>
      <div class="dash-res-bar-wrap">
        <div class="dash-res-bar ${cpuCls}" style="width:${d.cpu.percent}%"></div>
      </div>
      <span class="dash-res-val">${d.cpu.percent.toFixed(1)}%</span>
    </div>
    <div class="dash-res-row">
      <span class="dash-res-label">RAM</span>
      <div class="dash-res-bar-wrap">
        <div class="dash-res-bar ${memCls}" style="width:${d.memory.percent}%"></div>
      </div>
      <span class="dash-res-val">${d.memory.percent.toFixed(1)}%</span>
    </div>
    <div class="dash-res-row">
      <span class="dash-res-label">Disk</span>
      <div class="dash-res-bar-wrap">
        <div class="dash-res-bar" style="width:${d.disk.percent}%"></div>
      </div>
      <span class="dash-res-val">${d.disk.percent.toFixed(1)}%</span>
    </div>
    <div style="font-size:11px;color:var(--text-muted);margin-top:8px">
      RAM: ${d.memory.used_fmt} / ${d.memory.total_fmt} &nbsp;·&nbsp;
      Net: ↓${d.network.rx_bps_fmt} ↑${d.network.tx_bps_fmt}
    </div>`;
}

/* ── Render: Audit Log ── */
function renderAuditLog(logs) {
  const el = document.getElementById('audit-list');
  if (!el) return;
  if (!logs.length) {
    el.innerHTML = '<div class="empty-state">No audit entries yet</div>';
    return;
  }
  el.innerHTML = logs.map(l => `
    <div class="audit-item">
      <span class="audit-ts">${fmtTime(l.timestamp)}</span>
      <span class="audit-type">${esc(l.action_type || l.event_type || '—')}</span>
      <span class="audit-detail">${esc(l.action_detail || '—')}</span>
      <span class="audit-tier">${esc(l.agent_id || '')} ${l.risk_tier ? '· T' + l.risk_tier : ''} · ${esc(l.status || '')}</span>
    </div>`).join('');
}

/* ── Render: Dashboard journal mini-panel ── */
function renderDashJournal() {
  const el = document.getElementById('dash-journal');
  if (!el) return;
  const entries = _journalEntries.slice(0, 8);
  if (!entries.length) {
    el.innerHTML = '<div class="empty-state" style="padding:10px">Waiting for activity...</div>';
    return;
  }
  el.innerHTML = entries.map(e => `
    <div class="event-item">
      <span class="event-time">${fmtTime(e.timestamp)}</span>
      <span class="j-kind ${e.kind}" style="font-size:10px">${e.kind}</span>
      <span class="event-detail" style="flex:1">${esc((e.message || '').slice(0, 80))}</span>
    </div>`).join('');
}

/* ── Tab navigation ── */
document.querySelectorAll('.nav-link').forEach(link => {
  link.addEventListener('click', (e) => {
    e.preventDefault();
    const tab = link.dataset.tab;
    switchTab(tab, link);
  });
});

function switchTab(tab, link) {
  document.querySelectorAll('.nav-link').forEach(l => l.classList.remove('active'));
  document.querySelectorAll('.tab-content').forEach(t => t.classList.remove('active'));
  link.classList.add('active');
  document.getElementById(`tab-${tab}`).classList.add('active');

  const titles = {
    dashboard: ['Dashboard', 'Overview'],
    training:  ['Training', 'Curriculum — 81 Topics across 3 Phases'],
    journal:   ['Learning Journal', 'Live trace of what the AI is studying'],
    agents:    ['Agents', 'Agent Status'],
    activity:  ['Events', 'Real-time Event Stream'],
    memory:    ['Memory', 'Knowledge Base & Reflections'],
    audit:     ['Audit Log', 'Action History'],
    resources: ['Resources', 'Server Resource Monitor'],
    approvals: ['Approvals', 'Human-in-the-Loop Gate'],
  };
  document.getElementById('page-title').textContent = titles[tab]?.[0] || tab;
  document.getElementById('breadcrumb').textContent = titles[tab]?.[1] || '';

  // Lazy-load tab data
  if (tab === 'training') { fetchTopics(); fetchTrainingProgress(); }
  if (tab === 'journal') fetchJournalHistory();
  if (tab === 'agents') fetchAgents();
  if (tab === 'memory') { fetchKnowledge(); fetchReflections(); }
  if (tab === 'audit') fetchAuditLog();
  if (tab === 'approvals') fetchApprovals();
  if (tab === 'resources') fetchResources();
}

/* ── Filter buttons ── */
document.querySelectorAll('.filter-btn').forEach(btn => {
  btn.addEventListener('click', () => {
    document.querySelectorAll('.filter-btn').forEach(b => b.classList.remove('active'));
    btn.classList.add('active');
    state.topicFilter = btn.dataset.filter;
    renderTopicsTable();
  });
});

/* ── Helpers ── */
function setWsStatus(connected) {
  const dot = document.getElementById('ws-dot');
  const txt = document.getElementById('ws-status');
  dot.className = 'status-dot ' + (connected ? 'connected' : 'disconnected');
  txt.textContent = connected ? 'Connected' : 'Reconnecting...';
}

function fmtTime(iso) {
  if (!iso) return '';
  const d = new Date(iso);
  return d.toLocaleTimeString('en-US', { hour12: false });
}

function fmtDate(iso) {
  if (!iso) return '';
  const d = new Date(iso);
  return d.toLocaleDateString();
}

function fmtNum(n) {
  if (n >= 1_000_000) return (n/1_000_000).toFixed(1) + 'M';
  if (n >= 1_000) return (n/1_000).toFixed(1) + 'K';
  return String(n || 0);
}

function summarizeData(data) {
  if (!data || typeof data !== 'object') return '';
  const keys = ['topic', 'task', 'message', 'summary', 'error', 'phase', 'state'];
  for (const k of keys) {
    if (data[k]) return String(data[k]).slice(0, 80);
  }
  const vals = Object.values(data).filter(v => typeof v === 'string');
  return vals[0]?.slice(0, 80) || JSON.stringify(data).slice(0, 80);
}

function esc(str) {
  return String(str || '').replace(/&/g,'&amp;').replace(/</g,'&lt;').replace(/>/g,'&gt;').replace(/"/g,'&quot;');
}

/* ── System clock ── */
function updateClock() {
  document.getElementById('system-time').textContent = new Date().toLocaleTimeString('en-US', { hour12: false });
}
setInterval(updateClock, 1000);
updateClock();

/* ── Polling fallback ── */
setInterval(() => {
  fetchTrainingProgress();
  updateApprovalBadge();
}, 5000);

// Resources: poll every 6s to keep dashboard stats fresh
setInterval(() => {
  fetchResources();
}, 6000);

setInterval(() => {
  if (document.getElementById('tab-agents').classList.contains('active')) fetchAgents();
}, 4000);

/* ── Init ── */
connectWS();
fetchTrainingProgress();
fetchTopics();
fetchResources();
startJournalStream();
