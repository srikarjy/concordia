const API_BASE = (globalThis.CONCORDIA_API_BASE || '').replace(/\/$/, '') || '/api/v1';
const state = { project: null, dataset: null, quality: null, plan: null, run: null };
const $ = (selector) => document.querySelector(selector);
const $$ = (selector) => [...document.querySelectorAll(selector)];

function setStatus(message, kind = 'info') {
  const node = $('#global-status');
  node.textContent = message;
  node.className = `status ${kind}`;
  node.hidden = !message;
}

function setBusy(form, busy, label) {
  form.setAttribute('aria-busy', String(busy));
  const button = form.querySelector('button[type="submit"]');
  if (!button) return;
  if (busy) { button.dataset.originalLabel = button.innerHTML; button.innerHTML = `<span class="spinner" aria-hidden="true"></span>${label}`; }
  else if (button.dataset.originalLabel) button.innerHTML = button.dataset.originalLabel;
  button.disabled = busy;
}

async function request(path, options = {}) {
  const response = await fetch(`${API_BASE}${path}`, { ...options, headers: { Accept: 'application/json', 'X-Concordia-Token': globalThis.CONCORDIA_LOCAL_TOKEN || 'local-dev-token', ...(options.headers || {}) } });
  const body = response.headers.get('content-type')?.includes('json') ? await response.json() : await response.text();
  if (!response.ok) {
    const detail = body?.error?.message || body?.detail || 'The Concordia API returned an unexpected error.';
    const error = new Error(detail); error.code = body?.error?.code; error.status = response.status; throw error;
  }
  return body;
}

function goTo(step) {
  $$('[data-panel]').forEach((panel) => { panel.hidden = panel.dataset.panel !== step; });
  $$('.step').forEach((button) => { button.classList.toggle('is-active', button.dataset.step === step); button.setAttribute('aria-current', button.dataset.step === step ? 'step' : 'false'); });
  const heading = $(`[data-panel="${step}"] h2`); heading?.focus?.();
  window.scrollTo({ top: 0, behavior: 'smooth' });
}

function unlock(...steps) { steps.forEach((step) => { const button = $(`.step[data-step="${step}"]`); if (button) button.disabled = false; }); }
function escapeHtml(value) { return String(value ?? '').replace(/[&<>"']/g, (char) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' })[char]); }

function renderQuality(report) {
  state.quality = report;
  $('#quality-loading').hidden = true; $('#quality-content').hidden = false;
  const eligible = report.eligible ?? report.quality_status === 'eligible';
  $('#quality-badge').textContent = eligible ? 'Eligible with review' : (report.quality_status || 'Review required');
  $('#quality-badge').className = `badge ${eligible ? 'success' : 'warning'}`;
  const metrics = [['Rows', report.row_count ?? report.total_rows ?? '—'], ['Modalities', report.modality_count ?? report.modalities?.length ?? '—'], ['Status', report.quality_status || (eligible ? 'eligible' : 'review_required')], ['Dataset digest', (report.digest || report.normalized_sha256 || 'pending').slice(0, 12)] ];
  $('#quality-summary').innerHTML = metrics.map(([label, value]) => `<div class="metric"><span>${escapeHtml(label)}</span><strong>${escapeHtml(value)}</strong></div>`).join('');
  const warnings = report.warnings || [];
  $('#quality-warnings').innerHTML = warnings.length ? warnings.map((warning) => `<article class="warning-card ${escapeHtml(warning.severity || 'warning')}"><div><strong>${escapeHtml(warning.rule_id || warning.id || 'Quality warning')}</strong><p>${escapeHtml(warning.message || 'Review this warning before continuing.')}</p></div><span class="severity">${escapeHtml(warning.severity || 'warning')}</span></article>`).join('') : '<div class="empty-state compact"><p>No warnings were returned. The backend remains the source of eligibility.</p></div>';
}

function renderRun(run, results, findings) {
  state.run = run;
  $('#run-loading').hidden = true; $('#results-content').hidden = false;
  $('#run-badge').textContent = run.status || 'completed'; $('#run-badge').className = `badge ${run.status === 'completed' ? 'success' : 'warning'}`;
  const rows = results?.items || results?.results || (Array.isArray(results) ? results : []);
  const first = rows[0] || {};
  const metrics = [['Run status', run.status || 'completed'], ['Method', run.method_id || state.plan?.operation_id || 'registered method'], ['Primary metric', first.value != null ? `${first.value}${first.unit ? ` ${first.unit}` : ''}` : 'See result table'], ['Uncertainty', first.uncertainty_method || 'Reported by backend']];
  $('#results-summary').innerHTML = metrics.map(([label, value]) => `<div class="metric"><span>${escapeHtml(label)}</span><strong>${escapeHtml(value)}</strong></div>`).join('');
  const cards = (findings?.items || findings?.findings || (Array.isArray(findings) ? findings : []));
  $('#findings-list').innerHTML = cards.length ? cards.map((item) => `<article class="finding-card"><div class="finding-marker ${escapeHtml(item.severity || 'info')}" aria-hidden="true"></div><div><strong>${escapeHtml(item.check_id || item.id || 'Finding')}</strong><p>${escapeHtml(item.message || 'No finding message supplied.')}</p>${item.limitation ? `<small>Limitation: ${escapeHtml(item.limitation)}</small>` : ''}</div><span class="severity">${escapeHtml(item.severity || 'info')}</span></article>`).join('') : '<div class="empty-state compact"><p>No findings were returned for this run.</p></div>';
}

function renderPlanPreview() {
  const values = Object.fromEntries(new FormData($('#analysis-form')));
  const policy = values.missing_modality_policy === 'mask_and_gate' ? 'mask and gate available modalities' : 'complete cases only';
  $('#plan-preview').innerHTML = `<strong>Plan preview</strong><span>${escapeHtml(values.operation_id)} · target <strong>${escapeHtml(values.declared_target || 'not declared')}</strong> · ${escapeHtml(policy)} · server validation required</span>`;
}

$('#project-form').addEventListener('submit', async (event) => {
  event.preventDefault(); const form = event.currentTarget; setBusy(form, true, 'Creating project…'); setStatus('Creating the project…');
  try { const values = Object.fromEntries(new FormData(form)); state.project = await request('/projects', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ name: values.name, purpose: values.purpose, data_category: values.data_category, data_policy: 'permitted_derived_features', storage_profile: 'local_managed' }) }); unlock('dataset'); goTo('dataset'); setStatus('Project created. Add a permitted derived-feature table to continue.', 'success'); }
  catch (error) { setStatus(error.message, 'error'); } finally { setBusy(form, false); }
});

$('#dataset-form').addEventListener('submit', async (event) => {
  event.preventDefault(); const form = event.currentTarget; const file = $('#dataset-file').files[0]; if (!file || !state.project?.project_id) return setStatus('Choose a local table after creating a project.', 'error'); setBusy(form, true, 'Uploading and validating…'); setStatus('Uploading the local table and running quality checks…');
  try { const values = Object.fromEntries(new FormData(form)); const data = new FormData(); data.append('file', file); data.append('source_label', values.source_label); data.append('license_name', values.license_name); const modalityIds = values.modality_ids.split(',').map((value) => value.trim()).filter(Boolean); data.append('modalities', JSON.stringify(modalityIds.map((modality_id) => ({ modality_id, display_label: modality_id.toUpperCase(), feature_namespace: `${modality_id}_feature`, source_ref: values.source_label, unit_policy: 'declared_by_user', allowed_missingness: 'explicit_mask' })))); state.dataset = await request(`/projects/${encodeURIComponent(state.project.project_id)}/datasets`, { method: 'POST', body: data }); unlock('quality'); goTo('quality'); $('#quality-loading').hidden = false; $('#quality-content').hidden = true; const report = await request(`/datasets/${encodeURIComponent(state.dataset.dataset_id)}/quality`); renderQuality(report); setStatus('Dataset validated. Review the quality ledger before analysis.', 'success'); }
  catch (error) { setStatus(error.message, 'error'); } finally { setBusy(form, false); }
});

$('#ack-form').addEventListener('submit', async (event) => {
  event.preventDefault(); const datasetId = state.dataset?.id || state.dataset?.dataset_id; if (!datasetId) return setStatus('No dataset is loaded.', 'error'); const button = event.currentTarget.querySelector('button'); button.disabled = true; setStatus('Recording human review…');
  try { const acknowledgement = await request(`/datasets/${encodeURIComponent(datasetId)}/acknowledgements`, { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ warning_ids: (state.quality?.warnings || []).map((warning) => warning.id || warning.warning_id).filter(Boolean), digest: state.quality?.digest || state.quality?.normalized_sha256 }) }); state.acknowledgement = acknowledgement; unlock('analysis'); goTo('analysis'); setStatus('Quality review recorded. Configure and approve a frozen analysis plan.', 'success'); }
  catch (error) { setStatus(error.message, 'error'); } finally { button.disabled = false; }
});

$('#analysis-form').addEventListener('submit', async (event) => {
  event.preventDefault(); const form = event.currentTarget; const datasetId = state.dataset?.id || state.dataset?.dataset_id; if (!datasetId) return setStatus('No dataset is loaded.', 'error'); setBusy(form, true, 'Approving plan…'); setStatus('Creating and approving the analysis plan…');
  try { const values = Object.fromEntries(new FormData(form)); state.plan = await request('/analysis-plans', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ dataset_id: datasetId, operation_id: values.operation_id, approved_options: { analysis_unit: values.analysis_unit, declared_target: values.declared_target, missing_modality_policy: values.missing_modality_policy }, qc_acknowledgement_id: state.acknowledgement?.id }) }); const planId = state.plan.id || state.plan.plan_id; state.plan = await request(`/analysis-plans/${encodeURIComponent(planId)}/approve`, { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ digest: state.plan.plan_hash || state.plan.digest, confirmation: true }) }); const run = await request('/runs', { method: 'POST', headers: { 'Content-Type': 'application/json', 'Idempotency-Key': crypto.randomUUID() }, body: JSON.stringify({ plan_id: planId }) }); unlock('results'); goTo('results'); await pollRun(run.id || run.run_id); }
  catch (error) { setStatus(error.message, 'error'); } finally { setBusy(form, false); }
});

$('#analysis-form').addEventListener('input', renderPlanPreview);
$('#analysis-form').addEventListener('change', renderPlanPreview);
renderPlanPreview();

async function pollRun(runId) { $('#run-loading').hidden = false; $('#results-content').hidden = true; for (let attempt = 0; attempt < 60; attempt += 1) { const run = await request(`/runs/${encodeURIComponent(runId)}`); $('#run-badge').textContent = run.status || run.stage || 'running'; if (['completed', 'failed', 'cancelled'].includes(run.status)) { if (run.status !== 'completed') throw new Error(run.failure_code || 'The analysis run did not complete.'); const [results, findings] = await Promise.all([request(`/runs/${encodeURIComponent(runId)}/results`), request(`/runs/${encodeURIComponent(runId)}/findings`)]); renderRun(run, results, findings); setStatus('Analysis complete. Review results, findings, and limitations before export.', 'success'); return; } await new Promise((resolve) => setTimeout(resolve, 1000)); } throw new Error('The run exceeded the local polling window; check its status in the API.'); }

$('#export-report').addEventListener('click', async () => { const runId = state.run?.id || state.run?.run_id; if (!runId) return; const button = $('#export-report'); button.disabled = true; $('#export-status').textContent = 'Preparing the reproducible report…'; try { const response = await fetch(`${API_BASE}/runs/${encodeURIComponent(runId)}/report?format=markdown`, { headers: { Accept: 'text/markdown, text/plain, application/json' } }); if (!response.ok) throw new Error('The report could not be exported.'); const blob = await response.blob(); const url = URL.createObjectURL(blob); const link = document.createElement('a'); link.href = url; link.download = `concordia-${runId}-report.md`; link.click(); URL.revokeObjectURL(url); $('#export-status').textContent = 'Report downloaded. Keep it with the run manifest and input digest.'; } catch (error) { $('#export-status').textContent = error.message; } finally { button.disabled = false; } });

$$('[data-back]').forEach((button) => button.addEventListener('click', () => goTo(button.dataset.back)));
$$('.step').forEach((button) => button.addEventListener('click', () => { if (!button.disabled) goTo(button.dataset.step); }));
$('#restart').addEventListener('click', () => { window.location.reload(); });
$('#project-heading').setAttribute('tabindex', '-1'); $('#dataset-heading').setAttribute('tabindex', '-1'); $('#quality-heading').setAttribute('tabindex', '-1'); $('#analysis-heading').setAttribute('tabindex', '-1'); $('#results-heading').setAttribute('tabindex', '-1');
