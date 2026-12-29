/* ============================================================
   AgriSense — Main JavaScript
   ============================================================ */

// ── Utilities ───────────────────────────────────────────────
function showToast(message, type = 'info') {
    const c = document.getElementById('toastContainer');
    if (!c) return;
    const normalizedType = type === 'danger' ? 'error' : type;
    const t = document.createElement('div');
    t.className = 'toast toast-' + normalizedType;
    t.textContent = message;
    c.appendChild(t);
    setTimeout(() => t.remove(), 4000);
}

function showError(elementId, message) {
    const el = document.getElementById(elementId);
    if (el) { el.textContent = message; el.classList.remove('hidden'); setTimeout(() => el.classList.add('hidden'), 6000); }
    else alert(message);
}

function capitalize(str) {
    if (!str) return '';
    return str.charAt(0).toUpperCase() + str.slice(1).replace(/_/g, ' ');
}

function fmtDate(d) {
    if (!d) return '—';
    return d.substring(0, 10);
}

// ── Mobile Sidebar ──────────────────────────────────────────
document.addEventListener('DOMContentLoaded', function () {
    const toggle = document.getElementById('mobileToggle');
    const sidebar = document.getElementById('appSidebar');
    if (toggle && sidebar) {
        toggle.addEventListener('click', () => sidebar.classList.toggle('open'));
        document.addEventListener('click', e => {
            if (window.innerWidth <= 768 && !sidebar.contains(e.target) && !toggle.contains(e.target))
                sidebar.classList.remove('open');
        });
    }
});

// ── Global Progress Bar & Multi-Step Analysis Loader ────────
let _globalBarTimer = null;
function startGlobalProgress() {
    const bar = document.getElementById('globalProgressBar');
    if (!bar) return;
    clearInterval(_globalBarTimer);
    bar.classList.add('active');
    let pct = 18;
    bar.style.width = pct + '%';
    _globalBarTimer = setInterval(() => {
        pct = Math.min(90, pct + Math.random() * 14);
        bar.style.width = pct.toFixed(0) + '%';
    }, 180);
}

function finishGlobalProgress() {
    const bar = document.getElementById('globalProgressBar');
    if (!bar) return;
    clearInterval(_globalBarTimer);
    bar.style.width = '100%';
    setTimeout(() => {
        bar.classList.remove('active');
        setTimeout(() => { bar.style.width = '0%'; }, 250);
    }, 220);
}

async function runWithAnalysisLoader(opts, asyncTask) {
    const isHi = (currentLang === 'hi');
    const loader = document.getElementById(opts.loaderId);
    const init = document.getElementById(opts.initialId);
    const results = document.getElementById(opts.resultsId);
    const steps = (isHi && opts.stepsHi) ? opts.stepsHi : (opts.stepsEn || ['Processing...']);
    const title = (isHi && opts.titleHi) ? opts.titleHi : (opts.titleEn || 'Analyzing...');

    startGlobalProgress();
    if (init) init.classList.add('hidden');
    if (results) results.classList.add('hidden');

    let stepTimer = null;
    if (loader) {
        loader.classList.remove('hidden');
        loader.innerHTML =
            '<div class="analysis-loader-card">' +
            '<div class="spinner" style="width:28px;height:28px;border-width:3px;border-color:rgba(26,107,60,0.2);border-top-color:var(--agri-primary);"></div>' +
            '<h3 class="mt-3 mb-1">' + escHtml(title) + '</h3>' +
            '<div class="loader-bar-track"><div class="loader-bar-fill" id="_loaderBarFill"></div></div>' +
            '<div class="loader-steps">' +
            steps.map((s, i) => '<div class="loader-step' + (i === 0 ? ' active' : '') + '" data-step-idx="' + i + '"><i class="fa-solid fa-' + (i === 0 ? 'circle-notch fa-spin' : 'circle') + '"></i> <span>' + escHtml(s) + '</span></div>').join('') +
            '</div></div>';

        let cur = 0;
        const fill = loader.querySelector('#_loaderBarFill');
        if (fill) fill.style.width = Math.round(100 / (steps.length + 1)) + '%';
        stepTimer = setInterval(() => {
            if (cur < steps.length - 1) {
                const prevEl = loader.querySelector('[data-step-idx="' + cur + '"]');
                if (prevEl) {
                    prevEl.classList.remove('active');
                    prevEl.classList.add('done');
                    prevEl.querySelector('i').className = 'fa-solid fa-check-circle';
                }
                cur++;
                const nextEl = loader.querySelector('[data-step-idx="' + cur + '"]');
                if (nextEl) {
                    nextEl.classList.add('active');
                    nextEl.querySelector('i').className = 'fa-solid fa-circle-notch fa-spin';
                }
                if (fill) fill.style.width = Math.min(92, Math.round(((cur + 1) / (steps.length + 0.3)) * 100)) + '%';
            }
        }, 280);
    }

    try {
        // Ensure smooth visual progression for at least 550ms so results feel deliberate
        const minWait = new Promise(r => setTimeout(r, 550));
        const [data] = await Promise.all([asyncTask(), minWait]);
        if (loader) {
            const fill = loader.querySelector('#_loaderBarFill');
            if (fill) fill.style.width = '100%';
            loader.querySelectorAll('.loader-step').forEach(el => {
                el.classList.remove('active');
                el.classList.add('done');
                el.querySelector('i').className = 'fa-solid fa-check-circle';
            });
            await new Promise(r => setTimeout(r, 180));
            loader.classList.add('hidden');
        }
        return data;
    } catch (err) {
        if (loader) loader.classList.add('hidden');
        if (init) init.classList.remove('hidden');
        throw err;
    } finally {
        clearInterval(stepTimer);
        finishGlobalProgress();
    }
}

// ── Tab Switching ───────────────────────────────────────────
function switchTab(groupId, tabName) {
    const group = document.getElementById(groupId);
    if (!group) return;
    const container = group.closest('.results-container') || group.closest('.main-content-area') || group.closest('.container') || group.parentElement;
    group.querySelectorAll('.tab-item').forEach(t => {
        t.classList.remove('active');
        const oc = t.getAttribute('onclick') || '';
        if (t.dataset.tab === tabName || oc.includes("'" + tabName + "'") || oc.includes('"' + tabName + '"')) {
            t.classList.add('active');
        }
    });
    container.querySelectorAll('.tab-pane').forEach(p => {
        p.classList.remove('active');
        if (p.getAttribute('data-tab') === tabName) p.classList.add('active');
    });
}

// ── Field CRUD ──────────────────────────────────────────────
function openFieldModal(data) {
    const m = document.getElementById('fieldModal');
    if (!m) return;
    document.getElementById('fieldModalTitle').textContent = data ? 'Edit Field' : 'Add Field';
    document.getElementById('fieldId').value = data ? data.id : '';
    document.getElementById('fieldName').value = data ? data.name : '';
    const area = document.getElementById('fieldArea'); if (area) area.value = data ? (data.area || '') : '';
    const crop = document.getElementById('fieldCrop'); if (crop) crop.value = data ? (data.current_crop || '') : '';
    const season = document.getElementById('fieldSeason'); if (season) season.value = data ? (data.season || '') : '';
    const notes = document.getElementById('fieldNotes'); if (notes) notes.value = data ? (data.notes || '') : '';
    m.style.display = 'flex';
}

function closeFieldModal() {
    const m = document.getElementById('fieldModal');
    if (m) m.style.display = 'none';
}

async function saveField() {
    const id = document.getElementById('fieldId').value;
    const name = document.getElementById('fieldName').value.trim();
    if (!name) { showToast('Field name is required', 'error'); return; }
    const body = {
        name,
        area: (document.getElementById('fieldArea') || {}).value || '',
        current_crop: (document.getElementById('fieldCrop') || {}).value || '',
        season: (document.getElementById('fieldSeason') || {}).value || '',
        notes: (document.getElementById('fieldNotes') || {}).value || ''
    };
    try {
        const url = id ? '/api/fields/' + id : '/api/fields';
        const method = id ? 'PUT' : 'POST';
        const res = await fetch(url, { method, headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(body) });
        const data = await res.json();
        if (!data.success) { showToast(data.errors ? data.errors.join(', ') : 'Error', 'error'); return; }
        showToast(id ? 'Field updated' : 'Field created', 'success');
        closeFieldModal();
        setTimeout(() => location.reload(), 500);
    } catch (e) { showToast('Error: ' + e.message, 'error'); }
}

async function deleteField(fieldId) {
    if (!confirm('Delete this field and all its operations?')) return;
    try {
        const res = await fetch('/api/fields/' + fieldId, { method: 'DELETE' });
        const data = await res.json();
        if (data.success) { showToast('Field deleted', 'success'); setTimeout(() => window.location.href = '/farm', 500); }
        else showToast('Error', 'error');
    } catch (e) { showToast('Error: ' + e.message, 'error'); }
}

function editField(fieldId) {
    fetch('/api/fields/' + fieldId).then(r => r.json()).then(d => {
        if (d.success) openFieldModal(d.field);
    });
}

// ── Operation CRUD ──────────────────────────────────────────
function openOperationModal(data, defaultFieldId) {
    const m = document.getElementById('operationModal');
    if (!m) return;
    document.getElementById('opModalTitle').textContent = data ? 'Edit Operation' : 'Create Operation';
    document.getElementById('opId').value = data ? data.id : '';
    document.getElementById('opTitle').value = data ? data.title : '';
    const typeEl = document.getElementById('opType'); if (typeEl) typeEl.value = data ? data.operation_type : '';
    const prioEl = document.getElementById('opPriority'); if (prioEl) prioEl.value = data ? data.priority : 'Medium';
    const dateEl = document.getElementById('opDate'); if (dateEl) dateEl.value = data ? (data.planned_date || '') : '';
    const statusEl = document.getElementById('opStatus'); if (statusEl) statusEl.value = data ? data.status : 'Planned';
    const fieldEl = document.getElementById('opFieldId');
    if (fieldEl) fieldEl.value = data ? (data.field_id || '') : (defaultFieldId || '');
    const notesEl = document.getElementById('opNotes'); if (notesEl) notesEl.value = data ? (data.notes || '') : '';
    m.style.display = 'flex';
}

function closeOperationModal() {
    const m = document.getElementById('operationModal');
    if (m) m.style.display = 'none';
}

async function saveOperation() {
    const id = document.getElementById('opId').value;
    const title = document.getElementById('opTitle').value.trim();
    const opType = (document.getElementById('opType') || {}).value;
    if (!title) { showToast('Title is required', 'error'); return; }
    if (!opType) { showToast('Operation type is required', 'error'); return; }
    const body = {
        title,
        operation_type: opType,
        priority: (document.getElementById('opPriority') || {}).value || 'Medium',
        planned_date: (document.getElementById('opDate') || {}).value || null,
        status: (document.getElementById('opStatus') || {}).value || 'Planned',
        field_id: (document.getElementById('opFieldId') || {}).value || null,
        notes: (document.getElementById('opNotes') || {}).value || ''
    };
    try {
        const url = id ? '/api/operations/' + id : '/api/operations';
        const method = id ? 'PUT' : 'POST';
        const res = await fetch(url, { method, headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(body) });
        const data = await res.json();
        if (!data.success) { showToast(data.errors ? data.errors.join(', ') : 'Error', 'error'); return; }
        showToast(id ? 'Operation updated' : 'Operation created', 'success');
        closeOperationModal();
        // Refresh kanban if on operations page, else reload
        if (typeof loadOperations === 'function') loadOperations();
        else setTimeout(() => location.reload(), 500);
    } catch (e) { showToast('Error: ' + e.message, 'error'); }
}

async function deleteOperation(opId) {
    if (!confirm('Delete this operation?')) return;
    try {
        const res = await fetch('/api/operations/' + opId, { method: 'DELETE' });
        const data = await res.json();
        if (data.success) {
            showToast('Operation deleted', 'success');
            if (typeof loadOperations === 'function') loadOperations();
            else setTimeout(() => location.reload(), 500);
        } else showToast('Error', 'error');
    } catch (e) { showToast('Error: ' + e.message, 'error'); }
}

async function updateOperationStatus(opId, newStatus) {
    try {
        const res = await fetch('/api/operations/' + opId, {
            method: 'PUT', headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ status: newStatus })
        });
        const data = await res.json();
        if (data.success) {
            showToast('Status updated to ' + newStatus, 'success');
            if (typeof loadOperations === 'function') loadOperations();
            else setTimeout(() => location.reload(), 500);
        } else showToast('Error', 'error');
    } catch (e) { showToast('Error: ' + e.message, 'error'); }
}

// ── Kanban Board (operations page) ──────────────────────────
async function loadOperations() {
    let url = '/api/operations?limit=500';
    const ff = document.getElementById('filterField');
    const ft = document.getElementById('filterType');
    if (ff && ff.value) url += '&field_id=' + ff.value;
    if (ft && ft.value) url += '&type=' + ft.value;
    try {
        const res = await fetch(url);
        const data = await res.json();
        if (data.success) renderKanban(data.operations, data.stats);
    } catch (e) { console.error(e); }
}

function renderKanban(ops, stats) {
    // Update stats
    const el = id => document.getElementById(id);
    if (el('statTotal')) el('statTotal').textContent = stats.total;
    if (el('statPlanned')) el('statPlanned').textContent = stats.planned;
    if (el('statInProgress')) el('statInProgress').textContent = stats.in_progress;
    if (el('statCompleted')) el('statCompleted').textContent = stats.completed;

    const groups = { 'Planned': [], 'In Progress': [], 'Completed': [], 'Overdue': [] };
    ops.forEach(op => { if (groups[op.status]) groups[op.status].push(op); });

    Object.keys(groups).forEach(status => {
        const key = status.replace(/\s+/g, '');
        const container = el('cards' + key);
        const countEl = el('count' + key);
        if (!container) return;
        if (countEl) countEl.textContent = groups[status].length;
        container.innerHTML = groups[status].length === 0
            ? '<p class="text-muted" style="text-align:center;padding:20px;font-size:13px">No operations</p>'
            : groups[status].map(op => `
                <div class="operation-card" style="border-left:3px solid ${op.priority==='High'?'#EF4444':op.priority==='Low'?'#10B981':'#F59E0B'}"
                     onclick="openOperationModal(${JSON.stringify(op).replace(/"/g,'&quot;')})">
                    <div class="operation-card-header">
                        <span class="operation-card-type">${op.operation_type}</span>
                        <span class="badge badge-sm ${op.priority==='High'?'badge-danger':op.priority==='Low'?'badge-success':'badge-warning'}">${op.priority}</span>
                    </div>
                    <div class="operation-card-title">${op.title}</div>
                    <div class="operation-card-meta">
                        ${op.field_name ? '<span><i class="fa-solid fa-location-dot"></i> '+op.field_name+'</span>' : ''}
                        ${op.planned_date ? '<span><i class="fa-regular fa-calendar"></i> '+op.planned_date+'</span>' : ''}
                    </div>
                    <div style="margin-top:8px;display:flex;gap:4px">
                        ${status!=='Completed'?'<button class="btn btn-sm btn-outline" onclick="event.stopPropagation();updateOperationStatus('+op.id+',\'Completed\')">✓</button>':''}
                        <button class="btn btn-sm btn-danger" onclick="event.stopPropagation();deleteOperation(${op.id})" style="margin-left:auto">✕</button>
                    </div>
                </div>
            `).join('');
    });
}

// ── Crop Recommendation (preserved) ─────────────────────────
document.addEventListener('DOMContentLoaded', function () {
    // Sample buttons
    document.querySelectorAll('.sample-btn').forEach(btn => {
        btn.addEventListener('click', function () {
            const set = (id, attr) => { const el = document.getElementById(id); if (el) el.value = this.dataset[attr]; };
            set('N', 'n'); set('P', 'p'); set('K', 'k');
            set('temperature', 'temp'); set('humidity', 'hum'); set('ph', 'ph'); set('rainfall', 'rain');
        });
    });

    // Prediction form
    const predForm = document.getElementById('predictionForm');
    if (predForm) {
        predForm.addEventListener('submit', async function (e) {
            e.preventDefault();
            const btn = document.getElementById('analyzeBtn');
            if (btn) { btn.classList.add('loading'); btn.disabled = true; }
            try {
                const payload = {
                    N: parseFloat(document.getElementById('N').value),
                    P: parseFloat(document.getElementById('P').value),
                    K: parseFloat(document.getElementById('K').value),
                    temperature: parseFloat(document.getElementById('temperature').value),
                    humidity: parseFloat(document.getElementById('humidity').value),
                    ph: parseFloat(document.getElementById('ph').value),
                    rainfall: parseFloat(document.getElementById('rainfall').value)
                };
                // Determine endpoint
                const fieldId = predForm.dataset.fieldId;
                const url = fieldId ? '/api/fields/' + fieldId + '/analyze' : '/api/predict';
                const result = await runWithAnalysisLoader({
                    loaderId: 'cropLoadingState',
                    initialId: 'initialState',
                    resultsId: 'resultsSection',
                    titleEn: 'Analyzing Soil & Crop Suitability...',
                    titleHi: 'फसल और मिट्टी विश्लेषण चल रहा है...',
                    stepsEn: ['Validating soil & climate inputs', 'Evaluating crop suitability across 22 crops', 'Preparing ICAR soil & nutrient guidance'],
                    stepsHi: ['मिट्टी व जलवायु मापदंडों की जांच', '22 फसलों के लिए उपयुक्तता विश्लेषण', 'ICAR मिट्टी व उर्वरक मार्गदर्शन तैयार किया जा रहा है']
                }, async () => {
                    const res = await fetch(url, { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(payload) });
                    const data = await res.json();
                    if (!data.success) throw new Error(data.errors ? data.errors.join(', ') : 'Prediction failed');
                    return data;
                });
                renderPredictionResults(result);
                const results = document.getElementById('resultsSection');
                if (results) results.classList.remove('hidden');
            } catch (err) {
                showError('formError', err.message);
            } finally {
                if (btn) { btn.classList.remove('loading'); btn.disabled = false; }
            }
        });
    }

    // Reset button
    const resetBtn = document.getElementById('resetBtn');
    if (resetBtn) {
        resetBtn.addEventListener('click', function () {
            const form = document.getElementById('predictionForm');
            if (form) form.reset();
            const init = document.getElementById('initialState');
            const results = document.getElementById('resultsSection');
            if (init) init.classList.remove('hidden');
            if (results) results.classList.add('hidden');
            window.scrollTo({ top: 0, behavior: 'smooth' });
        });
    }
});

function renderPredictionResults(result) {
    const pred = result.prediction || {};
    const expl = pred.explanation || {};

    // Crop name
    const nameEl = document.getElementById('predictedCropName');
    if (nameEl) nameEl.textContent = capitalize(pred.crop || '');

    // Confidence
    const confVal = (pred.confidence || 0).toFixed(1);
    const confValEl = document.getElementById('confidenceValue');
    const confCircle = document.getElementById('confidenceCircle');
    if (confValEl) confValEl.textContent = confVal + '%';
    if (confCircle) confCircle.style.setProperty('--percentage', confVal + '%');

    // Model info
    const modelEl = document.getElementById('modelInfoText');
    if (modelEl && pred.model_info) {
        modelEl.textContent = (pred.model_info.model_name || 'Random Forest') + ' · ' +
            ((pred.model_info.model_accuracy || 0) * 100).toFixed(1) + '% test accuracy';
    }

    // Top predictions (array of {crop, probability})
    const topList = document.getElementById('topPredictionsList');
    if (topList && pred.top_predictions) {
        topList.innerHTML = pred.top_predictions.map(p =>
            '<li style="display:flex;justify-content:space-between;padding:6px 0;border-bottom:1px solid var(--agri-border,#E2E8E5)">' +
            '<span><i class="fa-solid fa-seedling" style="color:var(--agri-primary,#1A6B3C);margin-right:8px"></i>' + capitalize(p.crop) + '</span>' +
            '<span class="badge badge-neutral">' + (p.probability || 0).toFixed(1) + '%</span></li>'
        ).join('');
    }

    // Feature analysis (array of {feature, label, input_value, status, dataset_min, dataset_max, ...})
    const featTable = document.getElementById('featureAnalysisTable');
    if (featTable && expl.feature_analysis) {
        featTable.innerHTML = expl.feature_analysis.map(info => {
            const status = info.status || 'Normal';
            const cls = status === 'Suitable' ? 'badge-success' : (status.includes('Below') || status.includes('Low') ? 'badge-danger' : (status.includes('Above') || status.includes('High') ? 'badge-warning' : 'badge-neutral'));
            const range = (info.dataset_min !== undefined && info.dataset_max !== undefined)
                ? info.dataset_min.toFixed(1) + ' – ' + info.dataset_max.toFixed(1)
                : '—';
            return '<tr><td>' + (info.label || capitalize(info.feature)) + '</td><td>' + (info.input_value !== undefined ? info.input_value : '—') + '</td>' +
                '<td>' + range + '</td><td><span class="badge ' + cls + '">' + status + '</span></td></tr>';
        }).join('');
    }

    // Feature importance (array of {feature, label, importance})
    const featImp = document.getElementById('featureImportanceContainer');
    if (featImp && expl.feature_importance) {
        const sorted = [...expl.feature_importance].sort((a, b) => b.importance - a.importance);
        featImp.innerHTML = sorted.map(item => {
            const pct = item.importance.toFixed(1);
            return '<div class="feature-bar-wrapper" style="margin-bottom:8px"><div style="display:flex;justify-content:space-between;margin-bottom:4px">' +
                '<span class="feature-bar-label">' + (item.label || capitalize(item.feature)) + '</span><span class="text-muted" style="font-size:12px">' + pct + '%</span></div>' +
                '<div class="feature-bar-bg"><div class="feature-bar-fill" style="width:0%" data-target="' + pct + '%"></div></div></div>';
        }).join('');
        setTimeout(() => {
            featImp.querySelectorAll('.feature-bar-fill').forEach(bar => { bar.style.width = bar.dataset.target; });
        }, 100);
    }

    // Soil health (at result.soil_analysis)
    window.lastCropResult = result;
    const isHiCrop = (currentLang === 'hi');
    const soil = result.soil_analysis;
    const soilBadges = document.getElementById('soilBadges');
    if (soilBadges && soil && soil.nutrients) {
        soilBadges.innerHTML = Object.entries(soil.nutrients).map(([nut, info]) => {
            const st = (info.status || '').toLowerCase();
            const cls = st === 'low' ? 'status-low' : (st === 'high' ? 'status-high' : 'status-medium');
            const stText = (isHiCrop && info.status_hi) ? info.status_hi : (info.status || '');
            return '<div class="soil-badge-item ' + cls + '" style="margin-bottom:6px;padding:8px 12px;border-left:3px solid;border-radius:4px">' +
                '<strong>' + nut.toUpperCase() + ':</strong> ' + stText + ' <span class="text-muted" style="font-size:12px">(' + (info.value || '') + ' ' + (info.unit || '') + ')</span></div>';
        }).join('');
    }

    const phEl = document.getElementById('phInterpretation');
    if (phEl && soil && soil.ph) {
        const ph = soil.ph;
        const phCat = (isHiCrop && ph.category_hi) ? ph.category_hi : (ph.category || '');
        const ovHealth = (isHiCrop && soil.overall_health_hi) ? soil.overall_health_hi : (soil.overall_health || '');
        phEl.innerHTML = '<div style="padding:8px 12px;background:var(--agri-surface-alt,#F9FAFB);border-radius:8px">' +
            '<strong>pH ' + (ph.value || '') + ':</strong> ' + phCat +
            '<div class="text-muted" style="font-size:12px;margin-top:4px">' + (ph.description || '') + '</div>' +
            '<div style="margin-top:8px"><span class="badge ' +
            (ph.class === 'optimal' ? 'badge-success' : (ph.class === 'good' ? 'badge-info' : (ph.class === 'warning' ? 'badge-warning' : 'badge-danger'))) +
            '">' + (isHiCrop ? 'समग्र: ' : 'Overall: ') + ovHealth + '</span></div></div>';
    }

    // Fertilizer (at result.fertilizer_guidance)
    const fertEl = document.getElementById('fertilizerRecommendations');
    const fr = result.fertilizer_guidance;
    if (fertEl && fr) {
        const ovSt = (isHiCrop && fr.overall_status_hi) ? fr.overall_status_hi : capitalize(fr.overall_status || '');
        const sumTxt = (isHiCrop && fr.summary_hi) ? fr.summary_hi : (fr.summary || '');
        const methodTxt = (isHiCrop && fr.method_note_hi) ? fr.method_note_hi : (fr.method_note || '');
        let html = '<div class="badge ' + (fr.overall_status === 'adequate' ? 'badge-success' : (fr.overall_status === 'deficient' ? 'badge-danger' : 'badge-warning')) + '" style="margin-bottom:12px">' + ovSt + '</div>';
        if (sumTxt) html += '<p class="text-muted" style="font-size:13px;margin-bottom:12px">' + sumTxt + '</p>';
        if (fr.recommendations && fr.recommendations.length) {
            html += fr.recommendations.map(rec =>
                '<div class="fertilizer-rec-item" style="margin-bottom:12px;padding:12px;background:var(--agri-surface-alt,#F9FAFB);border-radius:8px">' +
                '<div class="font-semibold" style="margin-bottom:4px">' + ((isHiCrop && rec.nutrient === 'N') ? 'नाइट्रोजन (N)' : (isHiCrop && rec.nutrient === 'P') ? 'फॉस्फोरस (P)' : (isHiCrop && rec.nutrient === 'K') ? 'पोटैशियम (K)' : (rec.nutrient || '')) + ' — ' + ((isHiCrop && rec.status_hi) ? rec.status_hi : (rec.status || '')) + '</div>' +
                '<div class="text-muted" style="font-size:13px">' + ((isHiCrop && rec.explanation_hi) ? rec.explanation_hi : (rec.explanation || '')) + '</div>' +
                (rec.fertilizers ? '<div style="margin-top:8px;display:flex;flex-wrap:wrap;gap:6px">' +
                    rec.fertilizers.map(f => '<span class="badge badge-neutral badge-sm">' + (f.name || f) + '</span>').join('') + '</div>' : '') +
                '</div>'
            ).join('');
        }
        if (methodTxt) html += '<div class="alert alert-info" style="margin-top:12px;font-size:12px">' + methodTxt + '</div>';
        fertEl.innerHTML = html;
    }

    // Inline RAG cultivation knowledge for the predicted crop
    if (result.predicted_crop && typeof fetchInlineRag === 'function') {
        fetchInlineRag('cropRagSection', {
            module: 'crop',
            crop: result.predicted_crop,
            soil_context: result.input_values || {}
        }, (isHiCrop ? 'दस्तावेज़-आधारित फसल मार्गदर्शन (Hybrid RAG)' : 'Supporting Cultivation Knowledge (Hybrid RAG)'));
    }
}

// ── Soil Analysis (preserved) ───────────────────────────────
document.addEventListener('DOMContentLoaded', function () {
    const soilForm = document.getElementById('soilAnalysisForm');
    if (soilForm) {
        soilForm.addEventListener('submit', async function (e) {
            e.preventDefault();
            const btn = document.getElementById('analyzeSoilBtn');
            if (btn) { btn.classList.add('loading'); btn.disabled = true; }
            try {
                const cropEl = document.getElementById('soil_crop');
                const payload = {
                    N: parseFloat(document.getElementById('soil_N').value),
                    P: parseFloat(document.getElementById('soil_P').value),
                    K: parseFloat(document.getElementById('soil_K').value),
                    ph: parseFloat(document.getElementById('soil_ph').value),
                    crop: cropEl ? cropEl.value : ''
                };
                const [data, fertData] = await runWithAnalysisLoader({
                    loaderId: 'soilLoadingState',
                    initialId: 'soilInitialState',
                    resultsId: 'soilResultsSection',
                    titleEn: 'Evaluating Soil & Nutrient Balance...',
                    titleHi: 'मिट्टी और पोषक संतुलन का मूल्यांकन...',
                    stepsEn: ['Classifying NPK levels (ICAR thresholds)', 'Analyzing soil pH range', 'Generating crop-specific fertilizer rules'],
                    stepsHi: ['NPK स्तर का वर्गीकरण (ICAR मानक)', 'मिट्टी के pH स्तर का विश्लेषण', 'फसल-विशिष्ट उर्वरक नियम तैयार करना']
                }, async () => {
                    const [soilRes, fertRes] = await Promise.all([
                        fetch('/api/soil-analysis', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(payload) }),
                        fetch('/api/fertilizer', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(payload) })
                    ]);
                    const sJson = await soilRes.json();
                    const fJson = await fertRes.json();
                    if (!sJson.success) throw new Error(sJson.errors ? sJson.errors.join(', ') : 'Analysis failed');
                    return [sJson, fJson];
                });
                renderSoilResults(data.analysis);
                if (fertData.success && fertData.recommendation) {
                    renderAdvancedFertilizer(fertData.recommendation);
                }
                const results = document.getElementById('soilResultsSection');
                if (results) results.classList.remove('hidden');
                if (typeof fetchInlineRag === 'function') {
                    fetchInlineRag('soilRagSection', {
                        module: 'soil',
                        soil_analysis: data.analysis,
                        crop: payload.crop || null
                    }, (currentLang === 'hi' ? 'मिट्टी व पोषण ज्ञान स्रोत (Hybrid RAG)' : 'Supporting Soil & Nutrient Knowledge (Hybrid RAG)'));
                }
            } catch (err) {
                showError('soilFormError', err.message);
            } finally {
                if (btn) { btn.classList.remove('loading'); btn.disabled = false; }
            }
        });
    }
});

function renderSoilResults(analysis) {
    window.lastSoilResult = analysis;
    const isHi = (currentLang === 'hi');
    const healthEl = document.getElementById('overallHealth');
    if (healthEl) {
        healthEl.textContent = (isHi && analysis.overall_health_hi) ? analysis.overall_health_hi : (analysis.overall_health || '');
        healthEl.className = 'display-health ' + ((analysis.overall_health || '').toLowerCase().includes('good') ? 'good' : (analysis.overall_health || '').toLowerCase().includes('fair') ? 'fair' : 'poor');
    }
    ['N', 'P', 'K'].forEach(nut => {
        const info = analysis.nutrients ? analysis.nutrients[nut] : null;
        if (!info) return;
        const card = document.getElementById('card_' + nut);
        const status = document.getElementById('status_' + nut);
        const stTxt = (isHi && info.status_hi) ? info.status_hi : (info.status || '');
        if (card) { card.className = 'nutrient-status-card status-' + (info.status || '').toLowerCase(); }
        if (status) { status.textContent = stTxt + (info.value ? ' (' + info.value + ')' : ''); status.className = 'status-indicator ' + (info.status || '').toLowerCase(); }
    });
    const phInfo = analysis.ph || {};
    const phCard = document.getElementById('card_ph');
    const phStatus = document.getElementById('status_ph');
    if (phCard) phCard.className = 'nutrient-status-card status-' + (phInfo.class || 'neutral');
    if (phStatus) { phStatus.textContent = (isHi && phInfo.category_hi) ? phInfo.category_hi : (phInfo.category || ''); phStatus.className = 'status-indicator ' + (phInfo.class || ''); }
    const recList = document.getElementById('soilRecommendationsList');
    const recs = (isHi && analysis.recommendations_hi) ? analysis.recommendations_hi : analysis.recommendations;
    if (recList && recs) {
        recList.innerHTML = recs.map(r => '<li style="padding:6px 0;border-bottom:1px solid var(--agri-border,#E2E8E5)">' + escHtml(r) + '</li>').join('');
    }
}

// ── Reports ─────────────────────────────────────────────────
async function generateReport(fieldId) {
    if (!fieldId) { showToast('Select a field', 'warning'); return; }
    const container = document.getElementById('reportContainer');
    if (!container) return;
    container.style.display = 'block';
    container.innerHTML = '<p class="text-muted">Generating report...</p>';
    try {
        const res = await fetch('/api/fields/' + fieldId);
        const data = await res.json();
        if (!data.success) throw new Error('Failed to load field data');
        renderReport(data, container);
        container.scrollIntoView({ behavior: 'smooth' });
    } catch (e) { container.innerHTML = '<p class="text-danger">Error: ' + e.message + '</p>'; }
}

function renderReport(data, container) {
    const f = data.field;
    const ops = data.operations || [];
    const acts = data.activities || [];
    const latest = acts.find(a => a.activity_type === 'crop_recommendation');

    let html = '<div class="report-container">';
    html += '<div class="report-header"><h2>AgriSense Field Report</h2><h3>' + f.name + '</h3><p class="text-muted">Generated: ' + new Date().toLocaleDateString() + '</p></div>';

    html += '<div class="report-section"><div class="report-section-title">Field Information</div>';
    html += '<table class="data-table"><tbody>';
    html += '<tr><td><strong>Name</strong></td><td>' + f.name + '</td></tr>';
    html += '<tr><td><strong>Area</strong></td><td>' + (f.area || 'Not specified') + '</td></tr>';
    html += '<tr><td><strong>Current Crop</strong></td><td>' + (f.current_crop || 'Not set') + '</td></tr>';
    html += '<tr><td><strong>Season</strong></td><td>' + (f.season || 'Not set') + '</td></tr>';
    html += '<tr><td><strong>Created</strong></td><td>' + fmtDate(f.created_at) + '</td></tr>';
    if (f.notes) html += '<tr><td><strong>Notes</strong></td><td>' + f.notes + '</td></tr>';
    html += '</tbody></table></div>';

    if (latest && latest.metadata) {
        const m = latest.metadata;
        html += '<div class="report-section"><div class="report-section-title">Latest Agricultural Analysis</div>';
        html += '<table class="data-table"><tbody>';
        html += '<tr><td><strong>Recommended Crop</strong></td><td>' + capitalize(m.predicted_crop || '') + '</td></tr>';
        html += '<tr><td><strong>Confidence</strong></td><td>' + (m.confidence || 0).toFixed(1) + '%</td></tr>';
        html += '<tr><td><strong>Soil Health</strong></td><td>' + (m.soil_health || 'N/A') + '</td></tr>';
        html += '<tr><td><strong>Fertilizer Status</strong></td><td>' + (m.fertilizer_status || 'N/A') + '</td></tr>';
        html += '</tbody></table></div>';
    } else {
        html += '<div class="report-section"><div class="report-section-title">Latest Agricultural Analysis</div><p class="text-muted">No analysis performed yet.</p></div>';
    }

    html += '<div class="report-section"><div class="report-section-title">Operations Summary</div>';
    if (ops.length) {
        const bySt = {}; ops.forEach(o => { bySt[o.status] = (bySt[o.status] || 0) + 1; });
        html += '<div style="display:flex;gap:16px;margin-bottom:12px">';
        Object.entries(bySt).forEach(([s, c]) => { html += '<span class="badge badge-neutral">' + s + ': ' + c + '</span>'; });
        html += '</div>';
        html += '<table class="data-table"><thead><tr><th>Type</th><th>Title</th><th>Status</th><th>Date</th></tr></thead><tbody>';
        ops.forEach(o => { html += '<tr><td>' + o.operation_type + '</td><td>' + o.title + '</td><td>' + o.status + '</td><td>' + (o.planned_date || '—') + '</td></tr>'; });
        html += '</tbody></table>';
    } else html += '<p class="text-muted">No operations recorded.</p>';
    html += '</div>';

    html += '<div class="report-section"><div class="report-section-title">Activity History</div>';
    if (acts.length) {
        html += '<table class="data-table"><thead><tr><th>Activity</th><th>Date</th></tr></thead><tbody>';
        acts.forEach(a => { html += '<tr><td>' + a.description + '</td><td>' + fmtDate(a.created_at) + '</td></tr>'; });
        html += '</tbody></table>';
    } else html += '<p class="text-muted">No activity recorded.</p>';
    html += '</div>';

    html += '<div style="margin-top:24px;text-align:center"><button class="btn btn-primary" onclick="window.print()"><i class="fa-solid fa-print"></i> Print Report</button></div>';
    html += '</div>';
    container.innerHTML = html;
}

// ============================================================
// Phase 3 & 4 — Helpers, Theme, i18n, Disease, Weather,
// Integrated Analysis, Mandi Prices, Government Schemes, PDF
// ============================================================

function escHtml(s) {
    if (s === null || s === undefined) return '';
    return String(s).replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;').replace(/"/g, '&quot;');
}

function renderAdvancedFertilizer(fr, targetId = 'fertilizerGuidanceBox') {
    const box = document.getElementById(targetId);
    if (!box || !fr) return;
    if (targetId === 'fertilizerGuidanceBox') window.lastFertResult = fr;
    const isHi = (currentLang === 'hi');
    const statusTxt = (isHi && fr.overall_status_hi) ? fr.overall_status_hi : capitalize(fr.overall_status || '');
    const summaryTxt = (isHi && fr.summary_hi) ? fr.summary_hi : fr.summary;
    const cropNoteTxt = (isHi && fr.crop_note_hi) ? fr.crop_note_hi : fr.crop_note;
    const impList = (isHi && fr.soil_improvements_hi) ? fr.soil_improvements_hi : fr.soil_improvements;
    const precList = (isHi && fr.precautions_hi) ? fr.precautions_hi : fr.precautions;
    const methodTxt = (isHi && fr.method_note_hi) ? fr.method_note_hi : fr.method_note;

    let html = '<div class="mb-3"><span class="badge ' + (fr.overall_status === 'adequate' ? 'badge-success' : (fr.overall_status === 'deficient' ? 'badge-danger' : 'badge-warning')) + '">' + escHtml(statusTxt) + '</span></div>';
    if (summaryTxt) html += '<p class="mb-3">' + escHtml(summaryTxt) + '</p>';
    if (fr.crop_guidance) {
        const cg = fr.crop_guidance;
        const cgTitle = (isHi && cg.crop_hi) ? cg.crop_hi : cg.crop;
        const cgSrc = (isHi && cg.source_hi) ? cg.source_hi : cg.source;
        html += '<div class="card mb-3" style="background:var(--agri-surface-alt);padding:16px;">';
        html += '<div class="flex flex-between items-center mb-2"><strong><i class="fa-solid fa-seedling text-primary"></i> ' + escHtml(cgTitle) + (isHi ? ' - विशिष्ट मार्गदर्शन' : '-Specific Guidance') + '</strong><span class="small text-muted">' + escHtml(cgSrc) + '</span></div>';
        html += '<p class="small mb-2"><strong>' + (isHi ? 'प्रोफाइल:' : 'Profile:') + '</strong> ' + escHtml(cg.nutrient_profile) + '</p>';
        if (cg.guidance && cg.guidance.length) {
            html += '<ul class="bullet-list mb-2">' + cg.guidance.map(g => '<li>' + escHtml(g) + '</li>').join('') + '</ul>';
        }
        html += '</div>';
    } else if (cropNoteTxt) {
        html += '<p class="small text-muted mb-3">' + escHtml(cropNoteTxt) + '</p>';
    }
    if (fr.recommendations && fr.recommendations.length) {
        html += fr.recommendations.map(rec =>
            '<div class="mb-3" style="padding:12px;background:var(--agri-surface-alt);border-radius:8px;border:1px solid var(--agri-border);">' +
            '<div class="font-semibold mb-1">' + escHtml(rec.label || rec.nutrient) + ' (' + escHtml(rec.current_value) + ' ' + escHtml(rec.unit || '') + ') — ' + escHtml((isHi && rec.status_hi) ? rec.status_hi : rec.status) + '</div>' +
            '<p class="small text-secondary mb-2">' + escHtml((isHi && rec.explanation_hi) ? rec.explanation_hi : rec.explanation) + '</p>' +
            (rec.fertilizers ? '<div style="display:flex;flex-wrap:wrap;gap:6px;">' + rec.fertilizers.map(f => '<span class="badge badge-neutral" title="' + escHtml(f.description || '') + '">' + escHtml(f.name || f) + (f.type ? ' (' + escHtml(f.type) + ')' : '') + '</span>').join('') + '</div>' : '') +
            '</div>'
        ).join('');
    }
    if (impList && impList.length) {
        html += '<h4 class="small font-semibold mt-3 mb-1">' + (isHi ? 'मिट्टी सुधार के सुझाव' : 'Soil Improvement Suggestions') + '</h4><ul class="bullet-list mb-2">' + impList.map(s => '<li>' + escHtml(s) + '</li>').join('') + '</ul>';
    }
    if (precList && precList.length) {
        html += '<h4 class="small font-semibold mt-3 mb-1">' + (isHi ? 'सावधानियां' : 'Precautions') + '</h4><ul class="bullet-list mb-3">' + precList.map(p => '<li>' + escHtml(p) + '</li>').join('') + '</ul>';
    }
    if (methodTxt) {
        html += '<div class="alert alert-info"><small>' + escHtml(methodTxt) + '</small></div>';
    }
    box.innerHTML = html;
}

// ── Theme Toggle ────────────────────────────────────────────
function updateThemeUI() {
    const isDark = document.documentElement.getAttribute('data-theme') === 'dark';
    const icon = document.getElementById('themeIcon');
    const label = document.getElementById('themeLabel');
    if (icon) icon.className = isDark ? 'fa-solid fa-sun' : 'fa-solid fa-moon';
    if (label) label.textContent = isDark ? 'Light' : 'Dark';
}

function toggleTheme() {
    const isDark = document.documentElement.getAttribute('data-theme') === 'dark';
    if (isDark) {
        document.documentElement.removeAttribute('data-theme');
        localStorage.setItem('agrisense_theme', 'light');
    } else {
        document.documentElement.setAttribute('data-theme', 'dark');
        localStorage.setItem('agrisense_theme', 'dark');
    }
    updateThemeUI();
}

// ── Language Switcher (en / hi) ─────────────────────────────
let currentLang = localStorage.getItem('agrisense_lang') || 'en';
window.agrisenseI18n = {};

function t(key, fallback) {
    const parts = key.split('.');
    let val = window.agrisenseI18n;
    for (const part of parts) {
        if (val && typeof val === 'object' && part in val) val = val[part];
        else { val = null; break; }
    }
    return (typeof val === 'string') ? val : (fallback || key);
}

async function applyLanguage(lang) {
    try {
        const res = await fetch('/api/translations/' + encodeURIComponent(lang));
        const data = await res.json();
        if (!data.success || !data.translations) return;
        const dict = data.translations;
        window.agrisenseI18n = dict;
        document.documentElement.setAttribute('lang', lang);

        document.querySelectorAll('[data-i18n]').forEach(el => {
            const val = t(el.getAttribute('data-i18n'), null);
            if (typeof val === 'string') el.textContent = val;
        });
        document.querySelectorAll('[data-i18n-placeholder]').forEach(el => {
            const val = t(el.getAttribute('data-i18n-placeholder'), null);
            if (typeof val === 'string') el.setAttribute('placeholder', val);
        });
        document.querySelectorAll('[data-i18n-title]').forEach(el => {
            const val = t(el.getAttribute('data-i18n-title'), null);
            if (typeof val === 'string') el.setAttribute('title', val);
        });

        const lbl = document.getElementById('langLabel');
        if (lbl) lbl.textContent = lang === 'hi' ? 'हिन्दी / EN' : 'EN / हिन्दी';
    } catch (e) { /* keep current text if offline */ }
}

function toggleLanguage() {
    currentLang = currentLang === 'en' ? 'hi' : 'en';
    localStorage.setItem('agrisense_lang', currentLang);
    applyLanguage(currentLang).then(() => {
        if (window.lastDiseaseResult && !document.getElementById('diseaseResultsSection')?.classList.contains('hidden')) {
            renderDiseaseResults(window.lastDiseaseResult);
        }
        if (window.lastWeatherResult && !document.getElementById('weatherResultsSection')?.classList.contains('hidden')) {
            renderWeatherResults(window.lastWeatherResult);
        }
        if (window.lastSoilResult && !document.getElementById('soilResultsSection')?.classList.contains('hidden')) {
            renderSoilResults(window.lastSoilResult);
        }
        if (window.lastFertResult && !document.getElementById('soilResultsSection')?.classList.contains('hidden')) {
            renderAdvancedFertilizer(window.lastFertResult);
        }
        if (window.lastCropResult && !document.getElementById('resultsSection')?.classList.contains('hidden')) {
            renderPredictionResults(window.lastCropResult);
        }
        if (lastIntegratedResult && !document.getElementById('integratedResultsSection')?.classList.contains('hidden')) {
            renderIntegratedResults(lastIntegratedResult);
        }
        if (document.getElementById('schemesGrid')) {
            const inp = document.getElementById('schemeSearchInput');
            loadSchemesUI(inp ? inp.value.trim() : '');
        }
        if (window.lastEligibilityResult && !document.getElementById('eligibilityResultsBox')?.classList.contains('hidden')) {
            renderEligibilityResults(window.lastEligibilityResult);
        }
    });
}

// ── Cascading Location Dropdown Helper ──────────────────────
function bindLocationCascade(stateId, districtId) {
    const stateSel = document.getElementById(stateId);
    const distSel = document.getElementById(districtId);
    if (!stateSel || !distSel) return;
    stateSel.addEventListener('change', async function () {
        const st = stateSel.value;
        distSel.innerHTML = '<option value="">Select District...</option>';
        if (!st) { distSel.disabled = true; return; }
        distSel.disabled = true;
        try {
            const res = await fetch('/api/locations/districts?state=' + encodeURIComponent(st));
            const data = await res.json();
            if (data.success && data.districts) {
                data.districts.forEach(d => {
                    const opt = document.createElement('option');
                    opt.value = d;
                    opt.textContent = d;
                    distSel.appendChild(opt);
                });
                distSel.disabled = false;
            }
        } catch (e) { distSel.disabled = false; }
    });
}

// ── History & Integrated PDF Download ───────────────────────
async function triggerPdfDownload(payload) {
    startGlobalProgress();
    try {
        const res = await fetch('/api/report/generate', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify(payload)
        });
        if (!res.ok) {
            const err = await res.json().catch(() => ({}));
            throw new Error((err.errors && err.errors.join(', ')) || 'PDF generation failed');
        }
        const blob = await res.blob();
        const url = URL.createObjectURL(blob);
        const a = document.createElement('a');
        a.href = url;
        a.download = 'AgriSense_Report.pdf';
        document.body.appendChild(a);
        a.click();
        a.remove();
        URL.revokeObjectURL(url);
    } finally {
        finishGlobalProgress();
    }
}

async function downloadHistoryPdf(analysisId) {
    try {
        await triggerPdfDownload({ analysis_id: analysisId });
        showToast('PDF report downloaded', 'success');
    } catch (e) {
        showToast(e.message, 'danger');
    }
}

let lastIntegratedResult = null;
async function downloadIntegratedPdf() {
    if (!lastIntegratedResult) { showToast('Run an integrated analysis first', 'warning'); return; }
    try {
        await triggerPdfDownload(lastIntegratedResult);
        showToast('PDF report downloaded', 'success');
    } catch (e) {
        showToast(e.message, 'danger');
    }
}

// ── Disease Detection UI ────────────────────────────────────
function initDiseaseDetectionPage() {
    const form = document.getElementById('diseaseUploadForm');
    const zone = document.getElementById('uploadZone');
    const input = document.getElementById('leafImageInput');
    if (!form || !zone || !input) return;

    function previewFile(file) {
        if (!file) return;
        const allowed = ['image/png', 'image/jpeg', 'image/webp'];
        if (allowed.length && file.type && !allowed.includes(file.type)) {
            showError('diseaseFormError', 'Unsupported format. Please select PNG, JPG, JPEG, or WEBP.');
            return;
        }
        if (file.size > 10 * 1024 * 1024) {
            showError('diseaseFormError', 'Image exceeds 10 MB size limit.');
            return;
        }
        const reader = new FileReader();
        reader.onload = function (ev) {
            document.getElementById('leafPreviewImg').src = ev.target.result;
            document.getElementById('selectedFileName').textContent = file.name + ' (' + (file.size / 1024).toFixed(1) + ' KB)';
            document.getElementById('uploadPrompt').classList.add('hidden');
            document.getElementById('imagePreviewBox').classList.remove('hidden');
        };
        reader.readAsDataURL(file);
    }

    zone.addEventListener('click', () => input.click());
    zone.addEventListener('dragover', e => { e.preventDefault(); zone.classList.add('drag-over'); });
    zone.addEventListener('dragleave', () => zone.classList.remove('drag-over'));
    zone.addEventListener('drop', e => {
        e.preventDefault();
        zone.classList.remove('drag-over');
        if (e.dataTransfer.files.length) {
            input.files = e.dataTransfer.files;
            previewFile(e.dataTransfer.files[0]);
        }
    });
    input.addEventListener('change', () => {
        if (input.files.length) previewFile(input.files[0]);
    });

    form.addEventListener('submit', async function (e) {
        e.preventDefault();
        const errBox = document.getElementById('diseaseFormError');
        if (errBox) errBox.classList.add('hidden');
        if (!input.files.length) { showError('diseaseFormError', 'Please select a leaf image first.'); return; }

        const btn = document.getElementById('analyzeDiseaseBtn');
        if (btn) { btn.classList.add('loading'); btn.disabled = true; }
        try {
            const fd = new FormData();
            fd.append('image', input.files[0]);
            const data = await runWithAnalysisLoader({
                loaderId: 'diseaseLoadingState',
                initialId: 'diseaseInitialState',
                resultsId: 'diseaseResultsSection',
                titleEn: 'Analyzing Leaf Photograph...',
                titleHi: 'पत्ते की तस्वीर का विश्लेषण चल रहा है...',
                stepsEn: ['Checking leaf image clarity & format', 'Screening leaf symptoms and visual patterns', 'Highlighting key symptomatic leaf areas', 'Loading disease management & prevention guide'],
                stepsHi: ['तस्वीर की स्पष्टता और प्रारूप की जांच', 'पत्तियों के लक्षण और पैटर्न की जांच', 'प्रभावित पत्ती क्षेत्रों को चिह्नित करना', 'रोग प्रबंधन और रोकथाम मार्गदर्शन लोड करना']
            }, async () => {
                const res = await fetch('/api/disease/predict', { method: 'POST', body: fd });
                const j = await res.json();
                if (!j.success) throw new Error(j.error || (j.errors && j.errors.join(', ')) || 'Prediction failed');
                return j;
            });
            renderDiseaseResults(data);
        } catch (err) {
            showError('diseaseFormError', err.message);
        } finally {
            if (btn) { btn.classList.remove('loading'); btn.disabled = false; }
        }
    });
}

function renderDiseaseResults(data) {
    window.lastDiseaseResult = data;
    const isHi = (currentLang === 'hi');
    document.getElementById('diseaseInitialState').classList.add('hidden');
    const sec = document.getElementById('diseaseResultsSection');
    sec.classList.remove('hidden');

    const pred = data.prediction || {};
    const info = data.disease_info || {};
    const dispName = (isHi && info.display_name_hi) ? info.display_name_hi : (info.display_name || pred.disease_name || pred.class || '--');
    const cropName = (isHi && info.crop_hi) ? info.crop_hi : (info.crop || pred.crop_type || 'Unknown');
    document.getElementById('diseaseDisplayName').textContent = dispName;
    document.getElementById('diseaseCropLabel').textContent = (isHi ? 'फसल: ' : 'Crop: ') + cropName;
    document.getElementById('diseaseConfidenceVal').textContent = (pred.confidence || 0).toFixed(1) + '%';

    const badge = document.getElementById('diseaseHealthBadge');
    if (pred.is_uncertain) {
        badge.className = 'badge badge-warning';
        badge.textContent = isHi ? 'अनिश्चित पहचान' : 'Uncertain Prediction';
    } else if (pred.is_healthy) {
        badge.className = 'badge badge-success';
        badge.textContent = isHi ? 'स्वस्थ पत्ता' : 'Healthy Leaf';
    } else {
        badge.className = 'badge badge-danger';
        badge.textContent = isHi ? 'रोग की पहचान हुई' : 'Disease Detected';
    }

    const warnBox = document.getElementById('diseaseWarningsBox');
    const warningsList = (isHi && data.warnings_hi && data.warnings_hi.length) ? data.warnings_hi : data.warnings;
    if (warningsList && warningsList.length) {
        warnBox.classList.remove('hidden');
        warnBox.innerHTML = warningsList.map(w => '<div class="alert alert-warning mb-2"><i class="fa-solid fa-triangle-exclamation"></i><span>' + escHtml(w) + '</span></div>').join('');
    } else {
        warnBox.classList.add('hidden');
    }

    const topBox = document.getElementById('diseaseTopPreds');
    topBox.innerHTML = (pred.top_predictions || []).map(tp =>
        '<div style="margin-bottom:8px;">' +
        '<div class="flex flex-between small mb-1"><span>' + escHtml(tp.class.replace(/___/g, ' — ').replace(/_/g, ' ')) + '</span><strong>' + tp.confidence_pct.toFixed(1) + '%</strong></div>' +
        '<div style="height:6px;background:var(--agri-border);border-radius:4px;overflow:hidden;"><div style="height:100%;width:' + tp.confidence_pct + '%;background:var(--agri-primary);"></div></div>' +
        '</div>'
    ).join('');

    document.getElementById('diseaseDescription').textContent = (isHi && info.description_hi) ? info.description_hi : (info.description || '');
    const fillList = (id, enArr, hiArr) => {
        const el = document.getElementById(id);
        if (!el) return;
        const chosen = (isHi && hiArr && (Array.isArray(hiArr) ? hiArr.length : hiArr)) ? hiArr : enArr;
        const items = Array.isArray(chosen) ? chosen : (chosen ? [chosen] : []);
        el.innerHTML = items.length ? items.map(x => '<li>' + escHtml(x) + '</li>').join('') : '<li class="text-muted">' + (isHi ? 'कोई विवरण नहीं' : 'None reported') + '</li>';
    };
    fillList('diseaseSymptomsList', info.symptoms, info.symptoms_hi);
    fillList('diseaseCausesList', info.causes, info.causes_hi);
    fillList('diseaseManagementList', info.management, info.management_hi);
    fillList('diseasePreventionList', info.prevention, info.prevention_hi);
    const discTxt = (isHi && data.disclaimer_hi) ? data.disclaimer_hi : data.disclaimer;
    if (discTxt) document.getElementById('diseaseDisclaimer').textContent = discTxt;

    // Grad-CAM Visual Explainability
    const gcamCard = document.getElementById('gradcamCard');
    if (gcamCard && data.image_url && data.gradcam_url) {
        gcamCard.classList.remove('hidden');
        document.getElementById('gradcamBaseImg').src = data.image_url;
        document.getElementById('gradcamOverlayImg').src = data.gradcam_url;
        setGradcamMode('overlay');
    } else if (gcamCard) {
        gcamCard.classList.add('hidden');
    }

    // One-click schedule action on Operations Board
    const schedBox = document.getElementById('diseaseScheduleBox');
    if (schedBox) {
        if (!pred.is_healthy) schedBox.classList.remove('hidden');
        else schedBox.classList.add('hidden');
    }

    // Inline RAG disease literature retrieval (distinct from CNN diagnosis)
    if (pred.disease_name && typeof fetchInlineRag === 'function') {
        fetchInlineRag('diseaseRagSection', {
            module: 'disease',
            crop: pred.crop || '',
            disease: pred.disease_name || pred.predicted_class || ''
        }, (isHi ? 'संदर्भित रोग प्रबंधन साहित्य (Hybrid RAG)' : 'Supporting Disease Reference Literature (Hybrid RAG)'));
    }
}

function updateGradcamOpacity(val) {
    const ov = document.getElementById('gradcamOverlayImg');
    const lbl = document.getElementById('gradcamOpacityVal');
    const slider = document.getElementById('gradcamOpacitySlider');
    if (ov) ov.style.opacity = (Number(val) / 100).toFixed(2);
    if (lbl) lbl.textContent = val + '%';
    if (slider && String(slider.value) !== String(val)) slider.value = val;
}

function setGradcamMode(mode) {
    const base = document.getElementById('gradcamBaseImg');
    const ov = document.getElementById('gradcamOverlayImg');
    if (!base || !ov) return;
    document.querySelectorAll('.gradcam-mode-btn').forEach(b => {
        if (b.dataset.mode === mode) { b.classList.remove('btn-outline'); b.classList.add('btn-primary'); }
        else { b.classList.remove('btn-primary'); b.classList.add('btn-outline'); }
    });
    if (mode === 'original') {
        base.style.opacity = '1';
        updateGradcamOpacity(0);
    } else if (mode === 'heatmap') {
        base.style.opacity = '0.08';
        ov.style.mixBlendMode = 'normal';
        updateGradcamOpacity(100);
    } else {
        base.style.opacity = '1';
        ov.style.mixBlendMode = 'screen';
        updateGradcamOpacity(55);
    }
}

async function scheduleOperationQuick(opType, title, priority, notes) {
    const tomorrow = new Date(Date.now() + 86400000).toISOString().slice(0, 10);
    try {
        const res = await fetch('/api/operations', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({
                operation_type: opType,
                title: title,
                priority: priority || 'High',
                status: 'Planned',
                planned_date: tomorrow,
                notes: notes || ''
            })
        });
        const data = await res.json();
        if (!data.success) throw new Error((data.errors && data.errors.join(', ')) || 'Failed to schedule');
        showToast((currentLang === 'hi' ? 'कार्य बोर्ड में जोड़ा गया: ' : 'Added to Operations Board: ') + title, 'success');
    } catch (e) {
        showToast(e.message, 'danger');
    }
}

function scheduleDiseaseOperation() {
    const d = window.lastDiseaseResult;
    if (!d) return;
    const pred = d.prediction || {};
    const info = d.disease_info || {};
    const title = 'Inspect & Treat ' + (info.crop || pred.crop_type || 'Crop') + ': ' + (info.display_name || pred.disease_name || '');
    const mgmt = (info.management || []).slice(0, 2).join(' | ');
    scheduleOperationQuick('Spraying', title, 'High', 'CNN Confidence: ' + (pred.confidence || 0).toFixed(1) + '%. ' + mgmt);
}

// ── Weather Intelligence UI ─────────────────────────────────
function initWeatherPage() {
    bindLocationCascade('weatherState', 'weatherDistrict');
    const form = document.getElementById('weatherSearchForm');
    if (!form) return;

    form.addEventListener('submit', async function (e) {
        e.preventDefault();
        const errBox = document.getElementById('weatherError');
        if (errBox) errBox.classList.add('hidden');
        const state = document.getElementById('weatherState').value;
        const district = document.getElementById('weatherDistrict').value;
        if (!state) { showError('weatherError', 'Please select a state.'); return; }

        const btn = document.getElementById('getWeatherBtn');
        if (btn) { btn.classList.add('loading'); btn.disabled = true; }
        try {
            const data = await runWithAnalysisLoader({
                loaderId: 'weatherLoadingState',
                initialId: 'weatherInitialState',
                resultsId: 'weatherResultsSection',
                titleEn: 'Fetching Weather & Generating Advisories...',
                titleHi: 'मौसम डेटा और कृषि परामर्श प्राप्त किया जा रहा है...',
                stepsEn: ['Resolving district coordinates', 'Querying Open-Meteo 7-day forecast', 'Evaluating deterministic agricultural advisories'],
                stepsHi: ['जिले के निर्देशांक प्राप्त करना', 'Open-Meteo 7-दिन का पूर्वानुमान लोड करना', 'कृषि मौसम सलाह तैयार करना']
            }, async () => {
                const res = await fetch('/api/weather', {
                    method: 'POST',
                    headers: { 'Content-Type': 'application/json' },
                    body: JSON.stringify({ state, district })
                });
                const j = await res.json();
                if (!j.success) throw new Error((j.errors && j.errors.join(', ')) || 'Weather lookup failed');
                return j;
            });
            renderWeatherResults(data);
        } catch (err) {
            showError('weatherError', err.message);
        } finally {
            if (btn) { btn.classList.remove('loading'); btn.disabled = false; }
        }
    });
}

function renderWeatherResults(data) {
    window.lastWeatherResult = data;
    const isHi = (currentLang === 'hi');
    document.getElementById('weatherInitialState').classList.add('hidden');
    const sec = document.getElementById('weatherResultsSection');
    sec.classList.remove('hidden');

    const loc = data.location || {};
    const cur = data.current || {};
    const meta = data.metadata || {};
    document.getElementById('weatherLocationHeading').textContent = (loc.district ? loc.district + ', ' : '') + (loc.state || 'Selected Location');
    document.getElementById('weatherMetaInfo').textContent = (isHi ? 'स्रोत: ' : 'Source: ') + (meta.source || 'Open-Meteo') + (isHi ? ' | अपडेट: ' : ' | Updated: ') + (cur.timestamp || meta.fetched_at || '').slice(0, 16).replace('T', ' ') + (data.from_cache ? (isHi ? ' (कैश्ड)' : ' (Cached)') : '');

    document.getElementById('curTemp').textContent = (cur.temperature !== null && cur.temperature !== undefined ? cur.temperature : '--') + ' °C';
    document.getElementById('curHumidity').textContent = (cur.humidity !== null && cur.humidity !== undefined ? cur.humidity : '--') + ' %';
    document.getElementById('curPrecip').textContent = (cur.precipitation !== null && cur.precipitation !== undefined ? cur.precipitation : 0) + ' mm';
    document.getElementById('curWind').textContent = (cur.wind_speed !== null && cur.wind_speed !== undefined ? cur.wind_speed : '--') + ' km/h';

    const advEl = document.getElementById('weatherAdvisoriesList');
    advEl.innerHTML = (data.advisories || []).map((a, idx) => {
        const aTitle = (isHi && a.title_hi) ? a.title_hi : (a.title || a.type);
        const aMsg = (isHi && a.message_hi) ? a.message_hi : a.message;
        const aRecs = (isHi && a.recommendations_hi) ? a.recommendations_hi : a.recommendations;
        const canSched = a.type && a.type !== 'favorable';
        const opType = (a.type || '').includes('dry') ? 'Irrigation' : ((a.type || '').includes('disease') || (a.type || '').includes('humidity') ? 'Field Scouting' : 'Maintenance');
        const prio = a.severity === 'high' ? 'High' : 'Medium';
        return '<div class="advisory-card severity-' + escHtml(a.severity || 'info') + '">' +
        '<div class="flex flex-between items-center mb-1"><strong>' + escHtml(aTitle) + '</strong><span class="badge badge-neutral">' + escHtml(capitalize(a.severity || 'info')) + '</span></div>' +
        '<p class="small mb-2">' + escHtml(aMsg) + '</p>' +
        (aRecs ? '<ul class="bullet-list small mb-2">' + aRecs.map(r => '<li>' + escHtml(r) + '</li>').join('') + '</ul>' : '') +
        (canSched ? '<button type="button" class="btn btn-sm btn-outline mt-1 weather-sched-btn" data-idx="' + idx + '" data-op="' + escHtml(opType) + '" data-prio="' + escHtml(prio) + '"><i class="fa-solid fa-calendar-plus"></i> ' + (isHi ? 'कार्य बोर्ड में जोड़ें' : 'Schedule Action') + '</button>' : '') +
        '</div>';
    }).join('');
    advEl.querySelectorAll('.weather-sched-btn').forEach(btn => {
        btn.addEventListener('click', () => {
            const adv = (data.advisories || [])[Number(btn.dataset.idx)];
            if (adv) scheduleOperationQuick(btn.dataset.op, adv.title || adv.type, btn.dataset.prio, adv.message);
        });
    });

    const fcEl = document.getElementById('weatherForecastGrid');
    fcEl.innerHTML = (data.forecast || []).map(d =>
        '<div class="forecast-day-card">' +
        '<div class="font-semibold small mb-1">' + escHtml(d.date) + '</div>' +
        '<div class="small text-secondary mb-2">' + escHtml((isHi && d.weather_description_hi) ? d.weather_description_hi : (d.weather_description || '')) + '</div>' +
        '<div class="font-bold">' + (d.temperature_max ?? '--') + '° / ' + (d.temperature_min ?? '--') + '°C</div>' +
        '<div class="small text-muted mt-1"><i class="fa-solid fa-droplet"></i> ' + (d.precipitation ?? 0) + ' mm</div>' +
        '</div>'
    ).join('');

    if (typeof fetchInlineRag === 'function') {
        fetchInlineRag('weatherRagSection', {
            module: 'weather',
            weather: data
        }, (isHi ? 'मौसम जोखिम और बचाव ज्ञान (Hybrid RAG)' : 'Supporting Weather Precautions (Hybrid RAG)'));
    }
}

// ── Integrated Analysis UI ──────────────────────────────────
function initIntegratedAnalysisPage() {
    bindLocationCascade('int_state', 'int_district');
    document.querySelectorAll('.integrated-sample-btn').forEach(btn => {
        btn.addEventListener('click', () => {
            document.getElementById('int_N').value = btn.dataset.n;
            document.getElementById('int_P').value = btn.dataset.p;
            document.getElementById('int_K').value = btn.dataset.k;
            document.getElementById('int_temp').value = btn.dataset.temp;
            document.getElementById('int_hum').value = btn.dataset.hum;
            document.getElementById('int_ph').value = btn.dataset.ph;
            document.getElementById('int_rain').value = btn.dataset.rain;
        });
    });

    const form = document.getElementById('integratedAnalysisForm');
    if (!form) return;
    form.addEventListener('submit', async function (e) {
        e.preventDefault();
        const errBox = document.getElementById('integratedError');
        if (errBox) errBox.classList.add('hidden');
        const btn = document.getElementById('runIntegratedBtn');
        if (btn) { btn.classList.add('loading'); btn.disabled = true; }
        try {
            const fd = new FormData(form);
            const data = await runWithAnalysisLoader({
                loaderId: 'integratedLoadingState',
                initialId: 'integratedInitialState',
                resultsId: 'integratedResultsSection',
                titleEn: 'Running Unified Multi-Module Analysis...',
                titleHi: 'समग्र बहु-मॉड्यूल विश्लेषण चल रहा है...',
                stepsEn: ['Running ML Crop Recommendation', 'Analyzing Soil NPK & Fertilizer Rules', 'Screening Leaf Image & Fetching Weather'],
                stepsHi: ['एमएल फसल सिफारिश चलाना', 'मिट्टी NPK और उर्वरक नियमों का विश्लेषण', 'पत्ती जांच और मौसम डेटा प्राप्त करना']
            }, async () => {
                const res = await fetch('/api/integrated-analysis', { method: 'POST', body: fd });
                const j = await res.json();
                if (!j.success) throw new Error((j.errors && j.errors.join(', ')) || 'Integrated analysis failed');
                return j;
            });
            lastIntegratedResult = data;
            renderIntegratedResults(data);
        } catch (err) {
            showError('integratedError', err.message);
        } finally {
            if (btn) { btn.classList.remove('loading'); btn.disabled = false; }
        }
    });
}

function renderIntegratedResults(data) {
    const isHi = (currentLang === 'hi');
    document.getElementById('integratedInitialState').classList.add('hidden');
    const sec = document.getElementById('integratedResultsSection');
    sec.classList.remove('hidden');
    const m = data.modules || {};

    // Crop
    const cropBox = document.getElementById('intCropOutput');
    if (m.crop_recommendation && m.crop_recommendation.available) {
        const c = m.crop_recommendation.data;
        cropBox.innerHTML = '<h2 class="text-primary mb-1">' + escHtml(capitalize(c.crop || '')) + '</h2>' +
            '<p class="small text-muted mb-2">' + (isHi ? 'मॉडल विश्वास स्तर: ' : 'Model Confidence: ') + '<strong>' + (c.confidence || 0).toFixed(1) + '%</strong></p>' +
            (c.top_predictions ? '<div class="small">' + c.top_predictions.slice(0, 3).map(tp => escHtml(capitalize(tp.crop)) + ' (' + tp.probability.toFixed(1) + '%)').join(' · ') + '</div>' : '');
    } else {
        cropBox.innerHTML = '<p class="text-muted small">' + escHtml((m.crop_recommendation && m.crop_recommendation.reason) || (isHi ? 'उपलब्ध नहीं' : 'Unavailable')) + '</p>';
    }

    // Soil
    const soilBox = document.getElementById('intSoilOutput');
    if (m.soil_analysis && m.soil_analysis.available) {
        const s = m.soil_analysis.data;
        const sHealth = (isHi && s.overall_health_hi) ? s.overall_health_hi : s.overall_health;
        const sPhCat = (isHi && s.ph && s.ph.category_hi) ? s.ph.category_hi : (s.ph && s.ph.category);
        const sRecs = (isHi && s.recommendations_hi) ? s.recommendations_hi : s.recommendations;
        soilBox.innerHTML = '<h3 class="mb-2">' + escHtml(sHealth) + '</h3>' +
            '<div class="flex gap-2 mb-2" style="flex-wrap:wrap;">' +
            ['N', 'P', 'K'].map(k => '<span class="badge badge-neutral">' + k + ': ' + escHtml((isHi && s.nutrients[k].status_hi) ? s.nutrients[k].status_hi : s.nutrients[k].status) + '</span>').join('') +
            '<span class="badge badge-neutral">pH: ' + escHtml(sPhCat) + '</span></div>' +
            '<p class="small text-secondary">' + escHtml((sRecs || [])[0] || '') + '</p>';
    } else {
        soilBox.innerHTML = '<p class="text-muted small">' + (isHi ? 'उपलब्ध नहीं' : 'Unavailable') + '</p>';
    }

    // Fertilizer
    if (m.fertilizer_guidance && m.fertilizer_guidance.available) {
        renderAdvancedFertilizer(m.fertilizer_guidance.data, 'intFertOutput');
    } else {
        document.getElementById('intFertOutput').innerHTML = '<p class="text-muted small">' + (isHi ? 'उपलब्ध नहीं' : 'Unavailable') + '</p>';
    }

    // Disease
    const disBox = document.getElementById('intDiseaseOutput');
    if (m.disease_detection && m.disease_detection.available) {
        const d = m.disease_detection.data;
        const p = d.prediction || {};
        const dInfo = d.disease_info || {};
        const dTitle = (isHi && dInfo.display_name_hi) ? dInfo.display_name_hi : (dInfo.display_name || p.class);
        const dDesc = (isHi && dInfo.description_hi) ? dInfo.description_hi : (dInfo.description || '');
        disBox.innerHTML = '<h4 class="mb-1">' + escHtml(dTitle) + '</h4>' +
            '<p class="small mb-2">' + (isHi ? 'विश्वास स्तर: ' : 'Confidence: ') + '<strong>' + (p.confidence || 0).toFixed(1) + '%</strong></p>' +
            '<p class="small text-secondary">' + escHtml(dDesc) + '</p>';
    } else {
        disBox.innerHTML = '<p class="text-muted small">' + escHtml(isHi ? 'वैकल्पिक — शामिल करने के लिए पत्ते की तस्वीर अपलोड करें।' : ((m.disease_detection && m.disease_detection.reason) || 'Not included')) + '</p>';
    }

    // Weather
    const wBox = document.getElementById('intWeatherOutput');
    if (m.weather && m.weather.available) {
        const w = m.weather.data;
        const cur = w.current || {};
        wBox.innerHTML = '<p class="mb-2"><strong>' + (cur.temperature ?? '--') + '°C</strong> · ' + (isHi ? 'आर्द्रता ' : 'Humidity ') + (cur.humidity ?? '--') + '% · ' + (isHi ? 'वर्षा ' : 'Precip ') + (cur.precipitation ?? 0) + 'mm</p>' +
            (w.advisories ? '<ul class="bullet-list small">' + w.advisories.slice(0, 3).map(a => '<li><strong>' + escHtml((isHi && a.title_hi) ? a.title_hi : (a.title || '')) + ':</strong> ' + escHtml((isHi && a.message_hi) ? a.message_hi : (a.message || '')) + '</li>').join('') + '</ul>' : '');
    } else {
        wBox.innerHTML = '<p class="text-muted small">' + escHtml(isHi ? 'चयनित नहीं — मौसम सलाह के लिए राज्य/जिला चुनें।' : ((m.weather && m.weather.reason) || 'Not selected')) + '</p>';
    }

    const discHi = "यह समग्र सारांश प्रत्येक मॉड्यूल के परिणाम उसके स्रोत के साथ अलग-अलग दिखाता है। एमएल/डीएल भविष्यवाणियां संभाव्य अनुमान हैं और मौसम डेटा Open-Meteo से लिया गया है।";
    document.getElementById('intDisclaimer').textContent = isHi ? discHi : (data.disclaimer || '');
}

// ── Mandi Prices UI ─────────────────────────────────────────
async function initMandiPage() {
    const form = document.getElementById('mandiFilterForm');
    if (!form) return;

    const stateSel = document.getElementById('mandiState');
    const distSel = document.getElementById('mandiDistrict');
    const commSel = document.getElementById('mandiCommodity');

    try {
        const [stRes, coRes] = await Promise.all([fetch('/api/mandi/states'), fetch('/api/mandi/commodities')]);
        const stData = await stRes.json();
        const coData = await coRes.json();
        if (stData.success) stData.states.forEach(s => { const o = document.createElement('option'); o.value = s; o.textContent = s; stateSel.appendChild(o); });
        if (coData.success) coData.commodities.forEach(c => { const o = document.createElement('option'); o.value = c; o.textContent = c; commSel.appendChild(o); });
    } catch (e) {}

    stateSel.addEventListener('change', async () => {
        distSel.innerHTML = '<option value="">All Districts</option>';
        if (!stateSel.value) return;
        const r = await fetch('/api/mandi/districts?state=' + encodeURIComponent(stateSel.value));
        const d = await r.json();
        if (d.success) d.districts.forEach(dist => { const o = document.createElement('option'); o.value = dist; o.textContent = dist; distSel.appendChild(o); });
    });

    async function loadMandi() {
        startGlobalProgress();
        try {
            const qs = new URLSearchParams({
                state: stateSel.value,
                district: distSel.value,
                commodity: commSel.value
            }).toString();
            const res = await fetch('/api/mandi/prices?' + qs);
            const data = await res.json();
            if (!data.success) return;

        const stats = data.stats || {};
        document.getElementById('mandiCount').textContent = stats.count ?? 0;
        document.getElementById('mandiAvgPrice').textContent = stats.avg_price ? '₹' + stats.avg_price : '--';
        document.getElementById('mandiMinPrice').textContent = stats.min_price ? '₹' + stats.min_price : '--';
        document.getElementById('mandiMaxPrice').textContent = stats.max_price ? '₹' + stats.max_price : '--';
        document.getElementById('mandiMetaFooter').textContent = 'Unit: ' + (data.unit || '₹/Quintal') + ' | Source: ' + (data.data_source || 'Sample') + ' | Last Updated: ' + (data.last_updated || '');

        const tbody = document.getElementById('mandiTableBody');
        if (!data.prices || !data.prices.length) {
            tbody.innerHTML = '<tr><td colspan="9" class="text-center text-muted">No matching mandi records found.</td></tr>';
        } else {
            tbody.innerHTML = data.prices.map(p =>
                '<tr>' +
                '<td>' + escHtml(p.date) + '</td>' +
                '<td>' + escHtml(p.state) + '</td>' +
                '<td>' + escHtml(p.district) + '</td>' +
                '<td>' + escHtml(p.market) + '</td>' +
                '<td class="font-semibold">' + escHtml(p.commodity) + '</td>' +
                '<td>' + escHtml(p.variety) + '</td>' +
                '<td>₹' + escHtml(p.min_price) + '</td>' +
                '<td>₹' + escHtml(p.max_price) + '</td>' +
                '<td class="font-bold text-primary">₹' + escHtml(p.modal_price) + '</td>' +
                '</tr>'
            ).join('');
        }

        // Load trend if commodity selected
        const trendCard = document.getElementById('mandiTrendCard');
        if (commSel.value) {
            const tRes = await fetch('/api/mandi/trends?commodity=' + encodeURIComponent(commSel.value) + '&state=' + encodeURIComponent(stateSel.value));
            const tData = await tRes.json();
            if (tData.success && tData.trend && tData.trend.length) {
                trendCard.classList.remove('hidden');
                document.getElementById('mandiTrendSubtitle').textContent = commSel.value + (stateSel.value ? ' — ' + stateSel.value : ' (All States)') + ' | Sample Data';
                const maxP = Math.max(...tData.trend.map(x => x.avg_price), 1);
                document.getElementById('mandiTrendBars').innerHTML = tData.trend.slice(-20).map(pt => {
                    const h = Math.max(10, Math.round((pt.avg_price / maxP) * 120));
                    return '<div class="trend-bar-col" title="' + escHtml(pt.date) + ': ₹' + pt.avg_price + '/qtl">' +
                        '<div class="trend-bar-fill" style="height:' + h + 'px;"></div>' +
                        '<div class="trend-bar-label">' + escHtml(pt.date.slice(5)) + '</div>' +
                        '</div>';
                }).join('');
            } else {
                trendCard.classList.add('hidden');
            }
        } else {
            trendCard.classList.add('hidden');
        }
        } finally {
            finishGlobalProgress();
        }
    }

    form.addEventListener('submit', e => { e.preventDefault(); loadMandi(); });
    loadMandi();
}

// ── Government Schemes UI ───────────────────────────────────
async function loadSchemesUI(query) {
    const grid = document.getElementById('schemesGrid');
    if (!grid) return;
    const url = query ? '/api/schemes?q=' + encodeURIComponent(query) : '/api/schemes';
    try {
        const res = await fetch(url);
        const data = await res.json();
        if (!data.success || !data.schemes || !data.schemes.length) {
            grid.innerHTML = '<div class="card text-center text-muted" style="grid-column:1/-1;">No matching government schemes found.</div>';
            return;
        }
        const isHi = (currentLang === 'hi');
        const portalLbl = t('schemes.official_portal', 'Official Portal');
        grid.innerHTML = data.schemes.map(s => {
            const sName = (isHi && s.name_hi) ? s.name_hi : s.name;
            const sMin = (isHi && s.ministry_hi) ? s.ministry_hi : s.ministry;
            const sPurpose = (isHi && s.purpose_hi) ? s.purpose_hi : s.purpose;
            const sBenefits = (isHi && s.benefits_hi && s.benefits_hi.length) ? s.benefits_hi : (s.benefits || []);
            const sElig = (isHi && s.eligibility_criteria_hi && s.eligibility_criteria_hi.length) ? s.eligibility_criteria_hi : (s.eligibility_criteria || []);
            return '<div class="card scheme-card">' +
            '<div>' +
            '<div class="flex flex-between items-start gap-2 mb-2"><h3 style="font-size:16px;">' + escHtml(sName) + '</h3></div>' +
            '<p class="small text-muted mb-2">' + escHtml(sMin) + '</p>' +
            '<p class="small mb-3">' + escHtml(sPurpose) + '</p>' +
            '<h4 class="small font-semibold mb-1">' + (isHi ? 'प्रमुख लाभ' : 'Key Benefits') + '</h4>' +
            '<ul class="bullet-list small mb-3">' + sBenefits.slice(0, 3).map(b => '<li>' + escHtml(b) + '</li>').join('') + '</ul>' +
            '<h4 class="small font-semibold mb-1">' + (isHi ? 'मुख्य पात्रता बिंदु' : 'Eligibility Highlights') + '</h4>' +
            '<ul class="bullet-list small mb-3">' + sElig.slice(0, 3).map(c => '<li>' + escHtml(c) + '</li>').join('') + '</ul>' +
            '</div>' +
            '<div style="border-top:1px solid var(--agri-border);padding-top:10px;" class="flex flex-between items-center">' +
            '<small class="text-muted">' + (isHi ? 'सत्यापित: ' : 'Verified: ') + escHtml(s.last_verified_date || '2024') + '</small>' +
            (s.official_url ? '<a href="' + escHtml(s.official_url) + '" target="_blank" rel="noopener" class="btn btn-sm btn-outline">' + escHtml(portalLbl) + ' <i class="fa-solid fa-arrow-up-right-from-square"></i></a>' : '') +
            '</div>' +
            '</div>';
        }).join('');
    } catch (e) {
        grid.innerHTML = '<div class="alert alert-danger">Failed to load government schemes.</div>';
    }
}

function searchSchemesUI() {
    const inp = document.getElementById('schemeSearchInput');
    loadSchemesUI(inp ? inp.value.trim() : '');
}

function renderEligibilityResults(data) {
    window.lastEligibilityResult = data;
    const isHi = (currentLang === 'hi');
    const box = document.getElementById('eligibilityResultsBox');
    const list = document.getElementById('eligibilityResultsList');
    if (!box || !list) return;
    box.classList.remove('hidden');
    list.innerHTML = (data.assessments || []).map(a => {
        const isOk = a.overall === 'potentially_eligible';
        const sName = (isHi && a.scheme_name_hi) ? a.scheme_name_hi : a.scheme_name;
        const unmet = (isHi && a.unmet_criteria_hi && a.unmet_criteria_hi.length) ? a.unmet_criteria_hi[0] : (a.unmet_criteria && a.unmet_criteria[0]);
        const met = (isHi && a.met_criteria_hi && a.met_criteria_hi.length) ? a.met_criteria_hi[0] : (a.met_criteria && a.met_criteria[0]);
        const sumTxt = (isHi && a.summary_hi) ? a.summary_hi : a.summary;
        const okBadge = isHi ? 'संभावित रूप से पात्र' : 'Potentially Eligible';
        const noBadge = isHi ? 'मानदंड पूरे नहीं' : 'May Not Meet Criteria';
        return '<div class="elig-item ' + (isOk ? 'eligible' : 'not-eligible') + '">' +
            '<div class="flex flex-between items-center mb-1"><strong class="small">' + escHtml(sName) + '</strong>' +
            '<span class="badge ' + (isOk ? 'badge-success' : 'badge-warning') + '">' + (isOk ? okBadge : noBadge) + '</span></div>' +
            '<p class="small text-muted">' + escHtml(unmet || met || sumTxt) + '</p>' +
            '</div>';
    }).join('');
}

function initSchemesPage() {
    if (!document.getElementById('schemesGrid')) return;
    loadSchemesUI('');

    const searchInp = document.getElementById('schemeSearchInput');
    if (searchInp) {
        searchInp.addEventListener('keydown', e => { if (e.key === 'Enter') { e.preventDefault(); searchSchemesUI(); } });
    }

    const form = document.getElementById('eligibilityCheckForm');
    if (form) {
        form.addEventListener('submit', async function (e) {
            e.preventDefault();
            startGlobalProgress();
            try {
                const payload = {
                    is_farmer: document.getElementById('elig_is_farmer').value === 'true',
                    land_holding_hectares: parseFloat(document.getElementById('elig_land').value || 0),
                    age: parseInt(document.getElementById('elig_age').value || 30, 10)
                };
                const res = await fetch('/api/schemes/check-eligibility', {
                    method: 'POST',
                    headers: { 'Content-Type': 'application/json' },
                    body: JSON.stringify(payload)
                });
                const data = await res.json();
                if (!data.success) return;
                renderEligibilityResults(data);
            } finally {
                finishGlobalProgress();
            }
        });
    }
}

function initWhatIfSimulator() {
    const card = document.getElementById('whatIfSimulatorCard');
    if (!card) return;
    const sliders = card.querySelectorAll('.whatif-slider');
    if (!sliders.length) return;

    let timer = null;
    const unitMap = { N: '', P: '', K: '', temperature: '°C', humidity: '%', ph: '', rainfall: ' mm' };

    async function runSim() {
        const payload = {};
        sliders.forEach(s => { payload[s.dataset.feat] = parseFloat(s.value); });
        try {
            const res = await fetch('/api/predict/simulate', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify(payload)
            });
            const data = await res.json();
            if (!data.success) return;
            document.getElementById('simCropName').textContent = capitalize(data.predicted_crop || '--');
            document.getElementById('simConfVal').textContent = (data.confidence || 0).toFixed(1) + '%';
            const barsEl = document.getElementById('simTop3Bars');
            if (barsEl && data.top_predictions) {
                barsEl.innerHTML = data.top_predictions.slice(0, 3).map(tp =>
                    '<div style="margin-bottom:6px;">' +
                    '<div class="flex flex-between small mb-1"><span>' + escHtml(capitalize(tp.crop)) + '</span><strong>' + (tp.probability || 0).toFixed(1) + '%</strong></div>' +
                    '<div style="height:6px;background:var(--agri-border);border-radius:4px;overflow:hidden;"><div style="height:100%;width:' + (tp.probability || 0) + '%;background:var(--agri-primary);"></div></div>' +
                    '</div>'
                ).join('');
            }
        } catch (e) {}
    }

    sliders.forEach(s => {
        s.addEventListener('input', () => {
            const feat = s.dataset.feat;
            const lbl = document.getElementById('sim_val_' + feat);
            if (lbl) lbl.textContent = s.value + (unitMap[feat] || '');
            clearTimeout(timer);
            timer = setTimeout(runSim, 120);
        });
    });

    // Sync sliders when sample data buttons on crop_recommendation are clicked
    document.querySelectorAll('.sample-btn').forEach(btn => {
        btn.addEventListener('click', () => {
            const map = { N: btn.dataset.n, P: btn.dataset.p, K: btn.dataset.k, temperature: btn.dataset.temp, humidity: btn.dataset.hum, ph: btn.dataset.ph, rainfall: btn.dataset.rain };
            sliders.forEach(s => {
                const f = s.dataset.feat;
                if (map[f] !== undefined) {
                    s.value = map[f];
                    const lbl = document.getElementById('sim_val_' + f);
                    if (lbl) lbl.textContent = map[f] + (unitMap[f] || '');
                }
            });
            clearTimeout(timer);
            timer = setTimeout(runSim, 80);
        });
    });

    runSim();
}

// ── Agricultural Knowledge Assistant UI ──────────────────
async function fetchInlineRag(sectionId, contextPayload, headingText) {
    const el = document.getElementById(sectionId);
    if (!el) return;
    el.classList.remove('hidden');
    el.innerHTML = '<div class="small text-muted"><i class="fa-solid fa-spinner fa-spin"></i> Finding related agricultural publications...</div>';
    try {
        const res = await fetch('/api/knowledge/context', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify(contextPayload)
        });
        const data = await res.json();
        if (!data.success || data.insufficient_evidence) {
            el.innerHTML = '<div class="flex flex-between items-center mb-2">' +
                '<h4 class="mb-0"><i class="fa-solid fa-book-open-reader text-primary"></i> ' + escHtml(headingText) + '</h4>' +
                '<span class="source-badge source-rule">Curated Knowledge Library</span></div>' +
                '<p class="small text-muted mb-0">' + escHtml(data.answer_text || 'No sufficiently relevant information was found.') + '</p>';
            return;
        }
        const sourcesHtml = (data.sources || []).slice(0, 3).map(s =>
            '<span class="badge badge-neutral" title="' + escHtml(s.organization) + '">[' + s.source_num + '] ' +
            escHtml(s.title) + ' (' + escHtml(s.pages) + ')</span>'
        ).join(' ');
        const bullets = ((data.practices && data.practices.length) ? data.practices : (data.direct_points || [])).slice(0, 3)
            .map(p => '<li>' + escHtml(p.text) + ' <span class="badge badge-info badge-sm">' + escHtml(p.citation) + '</span></li>').join('');

        el.innerHTML =
            '<div class="flex flex-between items-center mb-2" style="flex-wrap:wrap;gap:8px;">' +
                '<h4 class="mb-0"><i class="fa-solid fa-book-open-reader text-primary"></i> ' + escHtml(headingText) + '</h4>' +
                '<span class="source-badge source-rule">Sources &amp; References</span>' +
            '</div>' +
            (data.context_note ? '<div class="alert alert-info mb-2" style="padding:10px 14px;font-size:12px;"><i class="fa-solid fa-shield-halved"></i><span>' + escHtml(data.context_note) + '</span></div>' : '') +
            '<p class="small mb-2">' + escHtml(data.answer_text || '') + '</p>' +
            (bullets ? '<ul class="bullet-list small mb-3">' + bullets + '</ul>' : '') +
            '<div class="flex gap-1 mb-2" style="flex-wrap:wrap;">' + sourcesHtml + '</div>' +
            '<a href="/knowledge-assistant" class="btn btn-sm btn-outline"><i class="fa-solid fa-arrow-up-right-from-square"></i> Explore Full Guidance in Knowledge Assistant</a>';
    } catch (e) {
        el.classList.add('hidden');
    }
}

function initKnowledgeAssistantPage() {
    const form = document.getElementById('ragAskForm');
    if (!form) return;

    async function runRagQuery(queryText) {
        const q = (queryText || '').trim();
        if (!q) return;
        const errBox = document.getElementById('ragErrorBox');
        const btn = document.getElementById('ragAskBtn');
        if (errBox) errBox.classList.add('hidden');
        if (btn) { btn.classList.add('loading'); btn.disabled = true; }

        const filters = {};
        const cat = (document.getElementById('ragCategory') || {}).value;
        const crop = (document.getElementById('ragCrop') || {}).value;
        const reg = (document.getElementById('ragRegion') || {}).value;
        const mode = (document.getElementById('ragMode') || {}).value || 'hybrid';
        if (cat && cat !== 'all') filters.category = cat;
        if (crop && crop.trim()) filters.crop = crop.trim();
        if (reg && reg.trim()) filters.region = reg.trim();

        try {
            const data = await runWithAnalysisLoader({
                loaderId: 'ragLoadingState',
                hideIds: ['ragInitialState', 'ragResultsContainer'],
                titleEn: 'Searching Agricultural Knowledge Library...',
                titleHi: 'कृषि ज्ञान पुस्तकालय में खोज जारी है...',
                stepsEn: [
                    'Understanding your agricultural question',
                    'Searching agricultural manuals & government guides',
                    'Selecting best-matching guidance',
                    'Organizing practices, precautions & citations'
                ],
                stepsHi: [
                    'आपके कृषि प्रश्न को समझा जा रहा है',
                    'कृषि पुस्तिकाओं और सरकारी योजनाओं में खोज',
                    'सबसे उपयुक्त जानकारी का चयन',
                    'सिफारिशें, सावधानियाँ और संदर्भ तैयार करना'
                ]
            }, async () => {
                const res = await fetch('/api/knowledge/ask', {
                    method: 'POST',
                    headers: { 'Content-Type': 'application/json' },
                    body: JSON.stringify({ query: q, mode: mode, filters: filters, top_k: 5 })
                });
                const json = await res.json();
                if (!res.ok) throw new Error((json.errors && json.errors.join(', ')) || 'Retrieval failed');
                return json;
            });
            renderKnowledgeAnswer(data);
        } catch (err) {
            if (errBox) { errBox.textContent = err.message; errBox.classList.remove('hidden'); }
        } finally {
            if (btn) { btn.classList.remove('loading'); btn.disabled = false; }
        }
    }

    form.addEventListener('submit', e => {
        e.preventDefault();
        runRagQuery(document.getElementById('ragQueryInput').value);
    });

    document.querySelectorAll('.rag-sample-btn').forEach(b => {
        b.addEventListener('click', () => {
            const q = b.dataset.q;
            document.getElementById('ragQueryInput').value = q;
            runRagQuery(q);
        });
    });

    const uploadForm = document.getElementById('kbUploadForm');
    if (uploadForm) {
        uploadForm.addEventListener('submit', async e => {
            e.preventDefault();
            const btn = document.getElementById('kbUploadBtn');
            const alertBox = document.getElementById('kbUploadAlert');
            if (alertBox) alertBox.classList.add('hidden');
            if (btn) { btn.classList.add('loading'); btn.disabled = true; }
            startGlobalProgress();
            try {
                const fd = new FormData(uploadForm);
                const res = await fetch('/api/knowledge/upload', { method: 'POST', body: fd });
                const data = await res.json();
                if (!data.success) throw new Error(data.error || (data.errors && data.errors.join(', ')) || 'Upload failed');
                if (alertBox) {
                    alertBox.className = 'alert alert-success mt-3';
                    alertBox.textContent = 'Indexed successfully: ' + (data.result?.chunks || 0) + ' passages across ' + (data.result?.pages || 1) + ' page(s).';
                    alertBox.classList.remove('hidden');
                }
                uploadForm.reset();
                loadKnowledgeDocsUI();
            } catch (err) {
                if (alertBox) {
                    alertBox.className = 'alert alert-danger mt-3';
                    alertBox.textContent = err.message;
                    alertBox.classList.remove('hidden');
                }
            } finally {
                finishGlobalProgress();
                if (btn) { btn.classList.remove('loading'); btn.disabled = false; }
            }
        });
    }
}

function renderKnowledgeAnswer(data) {
    const container = document.getElementById('ragResultsContainer');
    const insAlert = document.getElementById('ragInsufficientAlert');
    const ansCard = document.getElementById('ragAnswerCard');
    const srcCard = document.getElementById('ragSourcesCard');
    const passCard = document.getElementById('ragPassagesCard');
    if (!container) return;
    container.classList.remove('hidden');

    if (data.insufficient_evidence) {
        insAlert.classList.remove('hidden');
        document.getElementById('ragInsufficientText').textContent = data.answer_text;
        document.getElementById('ragInsufficientNote').textContent = data.system_note || '';
        ansCard.classList.add('hidden');
        srcCard.classList.add('hidden');
        passCard.classList.add('hidden');
        return;
    }

    insAlert.classList.add('hidden');
    ansCard.classList.remove('hidden');
    srcCard.classList.remove('hidden');
    passCard.classList.remove('hidden');

    const badgesEl = document.getElementById('ragMetaBadges');
    const sig = data.signals || {};
    let badges = '<span class="badge badge-info">Mode: ' + escHtml((data.mode || 'hybrid').toUpperCase()) + '</span>';
    (sig.crops || []).forEach(c => { badges += '<span class="badge badge-success">Crop: ' + escHtml(capitalize(c)) + '</span>'; });
    (sig.diseases || []).forEach(d => { badges += '<span class="badge badge-warning">Disease: ' + escHtml(capitalize(d)) + '</span>'; });
    badgesEl.innerHTML = badges;

    document.getElementById('ragAnswerText').textContent = data.answer_text || '';
    document.getElementById('ragSystemNote').textContent = data.system_note || '';

    const prEl = document.getElementById('ragPracticesList');
    const prList = (data.practices && data.practices.length) ? data.practices : (data.direct_points || []);
    prEl.innerHTML = prList.length
        ? prList.map(i => '<li>' + escHtml(i.text) + ' <span class="badge badge-neutral badge-sm">' + escHtml(i.citation) + '</span></li>').join('')
        : '<li class="text-muted">Refer to supporting passages below.</li>';

    const pcEl = document.getElementById('ragPrecautionsList');
    pcEl.innerHTML = (data.precautions && data.precautions.length)
        ? data.precautions.map(i => '<li>' + escHtml(i.text) + ' <span class="badge badge-warning badge-sm">' + escHtml(i.citation) + '</span></li>').join('')
        : '<li class="text-muted">No specific warnings flagged in retrieved chunks; verify with local KVK guidance.</li>';

    document.getElementById('ragSourceDistinction').textContent = (data.source_distinction || []).join(' • ');
    document.getElementById('ragSourcesList').innerHTML = (data.sources || []).map(s =>
        '<div style="padding:12px 14px;background:var(--agri-surface-alt);border:1px solid var(--agri-border);border-radius:10px;">' +
        '<div class="flex flex-between items-center mb-1" style="gap:6px;">' +
            '<span class="badge badge-success">Source [' + s.source_num + '] · ' + escHtml(s.pages) + '</span>' +
            '<span class="badge badge-neutral badge-sm">' + escHtml(s.source_type_label) + '</span>' +
        '</div>' +
        '<div class="font-semibold small mb-1">' + escHtml(s.title) + '</div>' +
        '<div class="small text-muted">' + escHtml(s.organization) + (s.publication_date ? ' (' + escHtml(s.publication_date) + ')' : '') + '</div>' +
        (s.source_url ? '<a href="' + escHtml(s.source_url) + '" target="_blank" rel="noopener" class="small"><i class="fa-solid fa-link"></i> Original Reference</a>' : '') +
        '</div>'
    ).join('');

    document.getElementById('ragPassagesList').innerHTML = (data.passages || []).map(p =>
        '<details style="background:var(--agri-surface-alt);border:1px solid var(--agri-border);border-radius:10px;padding:10px 14px;">' +
            '<summary style="cursor:pointer;display:flex;justify-content:space-between;align-items:center;gap:8px;flex-wrap:wrap;font-weight:600;font-size:13px;">' +
                '<span>[' + p.source_num + '] ' + escHtml(p.title) + ' — ' + escHtml(p.page_label) + ' · ' + escHtml(p.section_heading) + '</span>' +
                '<span class="flex gap-1">' +
                    '<span class="badge badge-success badge-sm">Relevance: ' + p.hybrid_score + '</span>' +
                    '<span class="badge badge-info badge-sm">Topic: ' + p.semantic_score + '</span>' +
                    '<span class="badge badge-neutral badge-sm">Term: ' + p.bm25_score + '</span>' +
                '</span>' +
            '</summary>' +
            '<p class="small mt-2 mb-0" style="white-space:pre-line;line-height:1.55;">' + escHtml(p.text) + '</p>' +
        '</details>'
    ).join('');
}

async function loadKnowledgeDocsUI() {
    const tbody = document.getElementById('kbDocsTableBody');
    const logsBody = document.getElementById('kbLogsTableBody');
    if (!tbody) return;
    try {
        const res = await fetch('/api/knowledge/documents');
        const data = await res.json();
        if (!data.success) return;
        const st = data.stats || {};
        const pill = document.getElementById('kbStatPill');
        if (pill) pill.textContent = (st.total_documents || 0) + ' Publications · ' + (st.total_passages || 0) + ' Reference Sections';

        tbody.innerHTML = (data.documents || []).map(d =>
            '<tr>' +
            '<td><div class="font-semibold">' + escHtml(d.title) + '</div><div class="small text-muted">' + escHtml(d.document_name) + ' · ' + escHtml(d.organization) + '</div></td>' +
            '<td><span class="badge badge-neutral">' + escHtml(d.category) + '</span></td>' +
            '<td class="small">' + escHtml(d.source_type_label || d.source_type) + '</td>' +
            '<td>' + (d.total_pages || 1) + '</td>' +
            '<td>' + (d.chunk_count || 0) + '</td>' +
            '<td><span class="badge ' + (d.status === 'indexed' ? 'badge-success' : 'badge-danger') + '">' + escHtml(d.status) + '</span></td>' +
            '<td><button class="btn btn-danger btn-sm" onclick="deleteKnowledgeDocUI(\'' + escHtml(d.doc_id) + '\')"><i class="fa-solid fa-trash"></i></button></td>' +
            '</tr>'
        ).join('') || '<tr><td colspan="7" class="text-center text-muted">No documents indexed yet.</td></tr>';

        if (logsBody) {
            logsBody.innerHTML = (data.logs || []).map(l =>
                '<tr><td class="small text-muted">' + escHtml(l.created_at) + '</td><td>' + escHtml(l.document_name) + '</td>' +
                '<td><span class="badge ' + (l.status === 'indexed' ? 'badge-success' : l.status === 'deleted' ? 'badge-neutral' : 'badge-danger') + '">' + escHtml(l.status) + '</span></td>' +
                '<td>' + (l.chunks_created || 0) + '</td><td class="small">' + escHtml(l.message || '') + '</td></tr>'
            ).join('');
        }
    } catch (e) {}
}

async function reindexKnowledgeUI(force) {
    startGlobalProgress();
    try {
        const res = await fetch('/api/knowledge/reindex', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ force: !!force })
        });
        const data = await res.json();
        if (data.success) {
            showToast(force ? 'Full index rebuild completed.' : 'Incremental re-index completed.', 'success');
            loadKnowledgeDocsUI();
        }
    } finally {
        finishGlobalProgress();
    }
}

async function deleteKnowledgeDocUI(docId) {
    if (!confirm('Remove document "' + docId + '" from the knowledge base index?')) return;
    startGlobalProgress();
    try {
        const res = await fetch('/api/knowledge/documents/' + encodeURIComponent(docId), { method: 'DELETE' });
        const data = await res.json();
        if (data.success) {
            showToast('Document removed and index updated.', 'success');
            loadKnowledgeDocsUI();
        } else {
            showToast(data.error || 'Failed to delete document', 'error');
        }
    } finally {
        finishGlobalProgress();
    }
}

async function loadKnowledgeEvalUI() {
    const tbody = document.getElementById('ragEvalTableBody');
    if (!tbody) return;
    try {
        const res = await fetch('/api/knowledge/evaluation');
        const data = await res.json();
        if (!data.success || !data.report) {
            tbody.innerHTML = '<tr><td colspan="7" class="text-center text-muted">Run evaluation script to populate metrics.</td></tr>';
            return;
        }
        const modes = data.report.modes || {};
        tbody.innerHTML = ['semantic', 'keyword', 'hybrid'].map(m => {
            const v = modes[m];
            if (!v) return '';
            const label = m === 'hybrid' ? 'Smart Search (Combined)' : (m === 'semantic' ? 'Topic & Meaning Search' : 'Exact Term Search');
            return '<tr>' +
                '<td class="font-semibold">' + label + '</td>' +
                '<td>' + (v.precision_at_1 ?? 0).toFixed(3) + '</td>' +
                '<td>' + (v.precision_at_3 ?? 0).toFixed(3) + '</td>' +
                '<td>' + (v.recall_at_3 ?? 0).toFixed(3) + '</td>' +
                '<td>' + (v.recall_at_5 ?? 0).toFixed(3) + '</td>' +
                '<td class="font-bold text-primary">' + (v.mrr ?? 0).toFixed(3) + '</td>' +
                '<td>' + (v.no_result_refusal_accuracy ?? 0).toFixed(3) + '</td>' +
                '</tr>';
        }).join('');
    } catch (e) {}
}

document.addEventListener('DOMContentLoaded', function () {
    updateThemeUI();
    if (currentLang && currentLang !== 'en') applyLanguage(currentLang);
    initDiseaseDetectionPage();
    initWeatherPage();
    initIntegratedAnalysisPage();
    initMandiPage();
    initSchemesPage();
    initWhatIfSimulator();
});
