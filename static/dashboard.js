// ═══════════════════════════════════════════════════════════════
// WebSentinel Dashboard Controller
// Implements: Live countdown timers, real-time alert toasts,
// styled modal dialogs, dashboard polling & stat cards.
// ═══════════════════════════════════════════════════════════════

// ── State ──────────────────────────────────────────────────────
let latestScanTime = null;
let scanTimerInterval = null;
let prevSiteStatuses = {};       // tracks status per site for change detection
let countdownTimers = {};        // { siteId: { interval, lastScanAt, scanInterval } }
let pendingModalAction = null;   // function reference for modal confirm

// ── Init ───────────────────────────────────────────────────────
document.addEventListener('DOMContentLoaded', () => {
    fetchDashboardData();
    fetchRecentIncidents();

    // Poll every 30 seconds for live updates
    setInterval(() => {
        fetchDashboardData();
        fetchRecentIncidents();
    }, 30000);

    // Subtitle relative timer updater (every 1 second)
    scanTimerInterval = setInterval(updateRelativeScanTimer, 1000);
});

// ── Data Fetching ──────────────────────────────────────────────
function fetchDashboardData() {
    fetch('/api/sites')
        .then(response => response.json())
        .then(res => {
            if (res.success && res.data) {
                detectAlertChanges(res.data.sites);
                renderSitesTable(res.data.sites);
                updateStatsCards(res.data.summary);
                updateScanTimestamp(res.data.sites);
                setupCountdownTimers(res.data.sites);
                // Show scheduler badge once we have sites
                if (res.data.sites.length > 0) {
                    const badge = document.getElementById('scheduler-badge');
                    if (badge) badge.style.display = 'inline-flex';
                }
            } else {
                console.error("Failed to load sites:", res.error);
            }
        })
        .catch(err => console.error("Error fetching sites:", err));
}

function fetchRecentIncidents() {
    fetch('/api/audit?limit=5')
        .then(response => response.json())
        .then(res => {
            if (res.success && res.data) {
                renderRecentIncidents(res.data.incidents);
            }
        })
        .catch(err => console.error("Error fetching incidents:", err));
}

// ── Alert Change Detection (fires toasts) ─────────────────────
function detectAlertChanges(sites) {
    sites.forEach(site => {
        const prevStatus = prevSiteStatuses[site.id];
        const newStatus = site.status;

        // Fire toast when status NEWLY becomes 'alert'
        if (prevStatus && prevStatus !== 'alert' && newStatus === 'alert') {
            const score = site.latest_scan ? site.latest_scan.tamper_score : '?';
            showToast(
                '🚨 Defacement Detected',
                `<strong>${escapeHtml(site.label)}</strong> has been tampered with.<br>Tamper score: <strong style="color:#FF2E63">${score}%</strong>`,
                `/sites/${site.id}`,
                'View Incident →'
            );
        }
        prevSiteStatuses[site.id] = newStatus;
    });
}

// ── Render Sites Table ─────────────────────────────────────────
function renderSitesTable(sites) {
    const tbody = document.getElementById('sites-table-body');
    if (!tbody) return;

    if (!sites || sites.length === 0) {
        tbody.innerHTML = `
            <tr>
                <td colspan="7" class="empty-state">
                    <p>No websites are currently being monitored by WebSentinel.</p>
                    <a href="/add" class="btn-primary">Add Your First Site &rarr;</a>
                </td>
            </tr>
        `;
        return;
    }

    let html = '';
    sites.forEach(site => {
        let statusBadge = '';
        let rowClass = '';

        if (site.status === 'safe') {
            statusBadge = '<span class="badge badge-safe">Safe</span>';
        } else if (site.status === 'alert') {
            statusBadge = '<span class="badge badge-alert">Defaced</span>';
            rowClass = 'alert-pulse';
        } else if (site.status === 'scanning') {
            statusBadge = '<span class="badge badge-scan">Scanning</span>';
        } else if (site.status === 'restored') {
            statusBadge = '<span class="badge badge-restore">Restored</span>';
        }

        const tamperScore = site.latest_scan ? `${site.latest_scan.tamper_score}%` : 'N/A';
        const tamperClass = site.status === 'alert' ? 'style="color: var(--accent-pink); font-weight: bold;"' : '';

        let lastScanned = 'Never';
        if (site.latest_scan && site.latest_scan.scanned_at) {
            const date = new Date(site.latest_scan.scanned_at + 'Z');
            lastScanned = date.toLocaleTimeString();
        }

        const isScanning = site.status === 'scanning';

        html += `
            <tr class="${rowClass}" id="site-row-${site.id}">
                <td style="font-weight: 700;">${escapeHtml(site.label)}</td>
                <td><a href="${site.url}" target="_blank" style="color: var(--text-secondary); opacity: 0.8; font-family: monospace;">${escapeHtml(site.url)}</a></td>
                <td>${statusBadge}</td>
                <td ${tamperClass}>${tamperScore}</td>
                <td>${lastScanned}</td>
                <td class="countdown-cell" id="countdown-${site.id}"><span class="countdown-chip">–</span></td>
                <td>
                    <div class="action-group">
                        <button class="btn-ghost btn-sm" id="btn-scan-${site.id}" onclick="scanSite(${site.id})" ${isScanning ? 'disabled' : ''}>
                            ${isScanning ? 'Scanning...' : 'Scan Now'}
                        </button>
                        <button class="btn-primary btn-sm" style="background: var(--status-restore); box-shadow: none;" onclick="restoreSiteConfirm(${site.id}, '${escapeHtml(site.label)}')">
                            Restore
                        </button>
                        <a href="/sites/${site.id}" class="btn-ghost btn-sm">
                            Details &rarr;
                        </a>
                        <button class="btn-ghost btn-sm" onclick="deleteSiteConfirm(${site.id}, '${escapeHtml(site.label)}')"
                            title="Delete site" style="color:var(--status-alert); padding:4px 8px; min-width:0; border-color:rgba(255,46,99,0.2);">
                            <svg width="13" height="13" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
                                <polyline points="3 6 5 6 21 6"/>
                                <path d="M19 6l-1 14a2 2 0 0 1-2 2H8a2 2 0 0 1-2-2L5 6"/>
                                <path d="M10 11v6"/><path d="M14 11v6"/><path d="M9 6V4h6v2"/>
                            </svg>
                        </button>
                    </div>
                </td>
            </tr>
        `;
    });

    tbody.innerHTML = html;
}

// ── Countdown Timers ───────────────────────────────────────────
function setupCountdownTimers(sites) {
    // Clear old intervals
    Object.values(countdownTimers).forEach(t => clearInterval(t.interval));
    countdownTimers = {};

    sites.forEach(site => {
        if (!site.latest_scan || !site.latest_scan.scanned_at) return;

        const lastScanAt = new Date(site.latest_scan.scanned_at + 'Z');
        const scanInterval = site.scan_interval; // seconds

        const timer = {
            lastScanAt,
            scanInterval,
            interval: setInterval(() => {
                updateCountdownCell(site.id, lastScanAt, scanInterval);
            }, 1000)
        };

        countdownTimers[site.id] = timer;
        updateCountdownCell(site.id, lastScanAt, scanInterval); // immediate render
    });
}

function updateCountdownCell(siteId, lastScanAt, scanInterval) {
    const cell = document.getElementById(`countdown-${siteId}`);
    if (!cell) return;

    const now = new Date();
    const elapsed = Math.floor((now - lastScanAt) / 1000);
    const remaining = scanInterval - (elapsed % scanInterval);

    const isImminent = remaining <= 10;
    const mins = Math.floor(remaining / 60);
    const secs = remaining % 60;
    const label = mins > 0
        ? `${mins}m ${String(secs).padStart(2, '0')}s`
        : `${secs}s`;

    cell.innerHTML = `<span class="countdown-chip ${isImminent ? 'imminent' : ''}">
        <svg width="10" height="10" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.5"><circle cx="12" cy="12" r="10"/><polyline points="12 6 12 12 16 14"/></svg>
        ${label}
    </span>`;
}

// ── Stats & Timer ──────────────────────────────────────────────
function updateStatsCards(summary) {
    if (!summary) return;
    document.getElementById('val-total-sites').innerText = summary.total_sites || 0;
    document.getElementById('val-active-alerts').innerText = summary.active_alerts || 0;
    document.getElementById('val-scans-today').innerText = summary.scans_today || 0;
    document.getElementById('val-resolved-incidents').innerText = summary.resolved_incidents || 0;
}

function updateScanTimestamp(sites) {
    latestScanTime = null;
    sites.forEach(site => {
        if (site.latest_scan && site.latest_scan.scanned_at) {
            const t = new Date(site.latest_scan.scanned_at + 'Z');
            if (!latestScanTime || t > latestScanTime) latestScanTime = t;
        }
    });
    updateRelativeScanTimer();
}

function updateRelativeScanTimer() {
    const subtitle = document.getElementById('dashboard-subtitle');
    if (!subtitle) return;
    if (!latestScanTime) {
        subtitle.innerText = "No scans completed yet. Add a site to get started.";
        return;
    }
    const elapsed = Math.round((new Date() - latestScanTime) / 1000);
    subtitle.innerText = `Monitoring active — Last scan: ${elapsed >= 0 ? elapsed : 0}s ago`;
}

// ── Render Incidents Table ─────────────────────────────────────
function renderRecentIncidents(incidents) {
    const tbody = document.getElementById('incidents-table-body');
    if (!tbody) return;

    if (!incidents || incidents.length === 0) {
        tbody.innerHTML = `
            <tr>
                <td colspan="5" class="empty-state" style="padding: 30px 20px;">
                    No security incidents logged yet. System is safe.
                </td>
            </tr>
        `;
        return;
    }

    let html = '';
    incidents.forEach(inc => {
        const date = new Date(inc.detected_at + 'Z');
        const formattedDate = date.toLocaleString();

        const statusBadge = inc.is_resolved
            ? '<span class="badge badge-safe">Resolved</span>'
            : '<span class="badge badge-alert">Active Threat</span>';

        const actionText = inc.action_taken
            ? escapeHtml(inc.action_taken)
            : '<span style="color: var(--text-muted);">Awaiting Recovery</span>';

        // Use site_label from to_dict() (now included)
        const siteLabel = inc.site_label || inc.site_url || `Site #${inc.site_id}`;

        html += `
            <tr>
                <td style="font-weight: 700;">${escapeHtml(siteLabel)}</td>
                <td>${formattedDate}</td>
                <td style="color: var(--status-alert); font-weight: bold;">${inc.tamper_score}%</td>
                <td>${statusBadge}</td>
                <td>${actionText}</td>
            </tr>
        `;
    });

    tbody.innerHTML = html;
}

// ═══════════════════════════════════════════════════════════════
// ACTIONS
// ═══════════════════════════════════════════════════════════════

function scanSite(siteId) {
    const btn = document.getElementById(`btn-scan-${siteId}`);
    if (btn) { btn.disabled = true; btn.innerText = 'Scanning...'; }

    const row = document.getElementById(`site-row-${siteId}`);
    if (row) {
        const badgeCell = row.cells[2];
        if (badgeCell) badgeCell.innerHTML = '<span class="badge badge-scan">Scanning</span>';
    }

    fetch(`/api/sites/${siteId}/scan`, { method: 'POST' })
        .then(response => response.json())
        .then(res => {
            fetchDashboardData();
            fetchRecentIncidents();
        })
        .catch(err => {
            console.error("Scan error:", err);
            fetchDashboardData();
        });
}

function scanAllSites() {
    const btn = document.getElementById('btn-scan-all');
    if (btn) { btn.disabled = true; btn.innerHTML = 'Scanning All...'; }

    fetch('/api/sites')
        .then(response => response.json())
        .then(res => {
            if (res.success && res.data && res.data.sites) {
                const promises = res.data.sites.map(site =>
                    fetch(`/api/sites/${site.id}/scan`, { method: 'POST' })
                );

                Promise.all(promises)
                    .then(() => {
                        fetchDashboardData();
                        fetchRecentIncidents();
                        if (btn) {
                            btn.disabled = false;
                            btn.innerHTML = `
                                <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M21.5 2v6h-6M21.34 15.57a10 10 0 1 1-.57-8.38l5.67-5.67"/></svg>
                                Scan All Sites
                            `;
                        }
                    })
                    .catch(err => {
                        console.error("Scan all error:", err);
                        fetchDashboardData();
                        if (btn) { btn.disabled = false; btn.innerHTML = 'Scan All Sites'; }
                    });
            }
        });
}

// ── Delete Site with themed modal ──────────────────────────────
function deleteSiteConfirm(siteId, siteLabel) {
    openModal(
        '🗑️',
        'danger',
        'Remove Site from Monitoring',
        `This will permanently stop monitoring <strong>${escapeHtml(siteLabel)}</strong> and delete all associated scan logs, baselines, and incident history.<br><br>
         <span style="color:var(--status-alert);font-size:13px;font-weight:600;">⚠ This action cannot be undone.</span>`,
        'Yes, Delete Site',
        'var(--status-alert)',
        () => executeSiteDelete(siteId, siteLabel)
    );
}

function executeSiteDelete(siteId, siteLabel) {
    closeModal();

    // Animate the row out first for instant feedback
    const row = document.getElementById(`site-row-${siteId}`);
    if (row) {
        row.style.transition = 'opacity 0.35s ease, transform 0.35s ease';
        row.style.opacity = '0';
        row.style.transform = 'translateX(40px)';
    }

    fetch(`/api/sites/${siteId}`, { method: 'DELETE' })
        .then(r => r.json())
        .then(res => {
            if (res.success) {
                showToast(
                    '🗑️ Site Removed',
                    `<strong>${escapeHtml(siteLabel)}</strong> has been removed from WebSentinel monitoring.`,
                    null, null, 'error'
                );
                // Clear its countdown timer
                if (countdownTimers[siteId]) {
                    clearInterval(countdownTimers[siteId].interval);
                    delete countdownTimers[siteId];
                }
                setTimeout(() => fetchDashboardData(), 400);
            } else {
                // Undo animation if failed
                if (row) { row.style.opacity = '1'; row.style.transform = 'none'; }
                showToast('❌ Delete Failed', res.error || 'Could not remove site.', null, null, 'error');
            }
        })
        .catch(err => {
            console.error('Delete site error:', err);
            if (row) { row.style.opacity = '1'; row.style.transform = 'none'; }
            showToast('❌ Network Error', 'Could not connect to server.', null, null, 'error');
        });
}

function restoreSiteConfirm(siteId, siteLabel) {
    openModal(
        '🔄',
        'restore',
        'Restore to Baseline',
        `This will overwrite the live HTML of <strong>${escapeHtml(siteLabel)}</strong> with the clean baseline. All active defacement incidents will be resolved. This action is logged to the audit trail.`,
        'Confirm Restore',
        'var(--status-restore)',
        () => executeSiteRestore(siteId)
    );
}

function executeSiteRestore(siteId) {
    closeModal();
    fetch(`/api/sites/${siteId}/restore`, { method: 'POST' })
        .then(response => response.json())
        .then(res => {
            if (res.success) {
                showToast(
                    '✅ Site Restored',
                    'Baseline HTML successfully restored. All active incidents resolved.',
                    `/sites/${siteId}`,
                    'View Details →',
                    'safe'
                );
                fetchDashboardData();
                fetchRecentIncidents();
            } else {
                showToast('❌ Restore Failed', res.error || 'Unknown error during restore.', null, null, 'error');
            }
        })
        .catch(err => {
            console.error("Restore error:", err);
            showToast('❌ Network Error', 'Could not connect to the restore API.', null, null, 'error');
        });
}

// ═══════════════════════════════════════════════════════════════
// MODAL SYSTEM
// ═══════════════════════════════════════════════════════════════

function openModal(iconEmoji, iconClass, title, bodyHtml, confirmLabel, confirmColor, onConfirm) {
    document.getElementById('modal-icon').className = `ws-modal-icon ${iconClass}`;
    document.getElementById('modal-icon').textContent = iconEmoji;
    document.getElementById('modal-title').textContent = title;
    document.getElementById('modal-body').innerHTML = bodyHtml;

    const confirmBtn = document.getElementById('modal-confirm-btn');
    confirmBtn.textContent = confirmLabel;
    confirmBtn.style.background = confirmColor || 'var(--accent-pink)';
    confirmBtn.style.boxShadow = 'none';

    pendingModalAction = onConfirm;
    document.getElementById('ws-overlay').classList.add('open');
}

function closeModal() {
    document.getElementById('ws-overlay').classList.remove('open');
    pendingModalAction = null;
}

function confirmModalAction() {
    if (pendingModalAction) {
        pendingModalAction();
        pendingModalAction = null;
    }
}

// ═══════════════════════════════════════════════════════════════
// TOAST SYSTEM
// ═══════════════════════════════════════════════════════════════

function showToast(title, bodyHtml, linkHref, linkText, type = 'alert') {
    const container = document.getElementById('toast-container');
    if (!container) return;

    const borderColor = type === 'safe'
        ? 'rgba(14, 159, 110, 0.45)'
        : type === 'error'
        ? 'rgba(255,100,50,0.45)'
        : 'rgba(255, 46, 99, 0.45)';
    const iconBg = type === 'safe'
        ? 'rgba(14,159,110,0.15)'
        : type === 'error'
        ? 'rgba(255,100,50,0.15)'
        : 'rgba(255,46,99,0.15)';
    const iconBorder = type === 'safe'
        ? 'rgba(14,159,110,0.35)'
        : type === 'error'
        ? 'rgba(255,100,50,0.35)'
        : 'rgba(255,46,99,0.35)';

    const toast = document.createElement('div');
    toast.className = 'toast';
    toast.style.borderColor = borderColor;
    toast.innerHTML = `
        <div class="toast-icon" style="background:${iconBg}; border-color:${iconBorder};">
            <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.5">
                <path d="M10.29 3.86L1.82 18a2 2 0 0 0 1.71 3h16.94a2 2 0 0 0 1.71-3L13.71 3.86a2 2 0 0 0-3.42 0z"/>
                <line x1="12" y1="9" x2="12" y2="13"/><line x1="12" y1="17" x2="12.01" y2="17"/>
            </svg>
        </div>
        <div class="toast-body">
            <div class="toast-title">${title}</div>
            <div class="toast-msg">${bodyHtml}</div>
            ${linkHref ? `<a href="${linkHref}" class="toast-link">${linkText}</a>` : ''}
        </div>
        <button class="toast-close" onclick="dismissToast(this.parentElement)">×</button>
    `;

    container.appendChild(toast);

    // Auto-dismiss after 8 seconds
    setTimeout(() => dismissToast(toast), 8000);
}

function dismissToast(toast) {
    if (!toast || !toast.parentElement) return;
    toast.classList.add('toast-exit');
    setTimeout(() => toast.remove(), 350);
}

// ═══════════════════════════════════════════════════════════════
// HELPERS
// ═══════════════════════════════════════════════════════════════

function escapeHtml(str) {
    if (!str) return '';
    return str.replace(/&/g, "&amp;")
              .replace(/</g, "&lt;")
              .replace(/>/g, "&gt;")
              .replace(/"/g, "&quot;")
              .replace(/'/g, "&#039;");
}
