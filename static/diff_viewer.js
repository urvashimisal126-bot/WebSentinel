// WebSentinel Detail and Diff Controller

let pendingDetailModalAction = null;

document.addEventListener('DOMContentLoaded', () => {
    loadSiteDetails();
    loadDiffData();
    loadSiteScanLogs();
});

// Settings accordion toggle
function toggleSettings() {
    const content = document.getElementById('settings-content');
    const caret = document.getElementById('settings-caret');
    if (content.style.display === 'none') {
        content.style.display = 'block';
        caret.innerHTML = '<svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><polyline points="18 15 12 9 6 15"/></svg>';
    } else {
        content.style.display = 'none';
        caret.innerHTML = '<svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><polyline points="6 9 12 15 18 9"/></svg>';
    }
}

function loadSiteDetails() {
    fetch(`/api/sites/${CURRENT_SITE_ID}`)
        .then(response => response.json())
        .then(res => {
            if (res.success && res.data) {
                const site = res.data;
                document.getElementById('site-label-title').innerText = site.label;
                document.getElementById('meta-url').innerHTML = `<a href="${site.url}" target="_blank">${site.url}</a>`;
                document.getElementById('meta-interval').innerText = `${site.scan_interval} seconds`;
                document.getElementById('meta-threshold').innerText = `${Math.round(site.threshold * 100)}%`;
                
                const baselineTime = site.baseline && site.baseline.captured_at 
                    ? new Date(site.baseline.captured_at + 'Z').toLocaleString() 
                    : 'N/A';
                document.getElementById('meta-baseline-time').innerText = baselineTime;

                // Load status badge
                let badge = '';
                if (site.status === 'safe') {
                    badge = '<span class="badge badge-safe">Safe</span>';
                } else if (site.status === 'alert') {
                    badge = '<span class="badge badge-alert">Defaced</span>';
                } else if (site.status === 'scanning') {
                    badge = '<span class="badge badge-scan">Scanning</span>';
                } else if (site.status === 'restored') {
                    badge = '<span class="badge badge-restore">Restored</span>';
                }
                document.getElementById('site-status-badge').innerHTML = badge;

                // Populate settings form inputs
                document.getElementById('input-label').value = site.label;
                document.getElementById('input-interval').value = site.scan_interval;
                document.getElementById('input-threshold').value = Math.round(site.threshold * 100);
            }
        })
        .catch(err => console.error("Error loading site details:", err));

    // Fetch threat counts and table data
    fetch(`/api/sites/${CURRENT_SITE_ID}/log`)
        .then(response => response.json())
        .then(res => {
            if (res.success && res.data) {
                const incidents = res.data;
                document.getElementById('meta-incidents-count').innerText = incidents.length;
                renderIncidentsTable(incidents);
            }
        })
        .catch(err => console.error("Error loading incidents log:", err));
}

function loadDiffData() {
    fetch(`/api/sites/${CURRENT_SITE_ID}/diff`)
        .then(response => response.json())
        .then(res => {
            if (res.success && res.data) {
                const data = res.data;
                
                if (data.latest_log) {
                    document.getElementById('val-tamper-percent').innerText = `${data.latest_log.tamper_score}%`;
                    if (data.latest_log.tamper_score > (data.site.threshold * 100)) {
                        document.getElementById('val-tamper-percent').style.color = 'var(--status-alert)';
                    } else {
                        document.getElementById('val-tamper-percent').style.color = 'var(--status-safe)';
                    }
                }

                if (data.live_screenshot) {
                    document.getElementById('visual-diff-workspace').style.display = 'block';
                    document.getElementById('visual-empty-state').style.display = 'none';
                    document.getElementById('heatmap-toggle-wrapper').style.display = 'flex';

                    const imgBaseline = document.getElementById('img-baseline');
                    const imgLive = document.getElementById('img-live');

                    // Add cache-busters to screenshots to ensure fresh images load after scan
                    imgBaseline.src = `${data.baseline_screenshot}?t=${Date.now()}`;
                    imgLive.src = `${data.live_screenshot}?t=${Date.now()}`;

                    // Set up pixel diff canvas overlay
                    Promise.all([
                        loadImage(imgBaseline.src),
                        loadImage(imgLive.src)
                    ]).then(([bImg, lImg]) => {
                        computePixelDifference(bImg, lImg);
                    }).catch(err => console.error("Failed to load screenshots for canvas diff:", err));
                } else {
                    document.getElementById('visual-diff-workspace').style.display = 'none';
                    document.getElementById('visual-empty-state').style.display = 'block';
                    document.getElementById('heatmap-toggle-wrapper').style.display = 'none';
                }

                // Render HTML diff side-by-side
                renderHtmlDiff(data.baseline_html, data.live_html, data.opcodes);
            }
        })
        .catch(err => console.error("Error loading diff details:", err));
}

// Promisify Image loading
function loadImage(src) {
    return new Promise((resolve, reject) => {
        const img = new Image();
        img.crossOrigin = "anonymous";
        img.onload = () => resolve(img);
        img.onerror = reject;
        img.src = src;
    });
}

function computePixelDifference(baselineImg, liveImg) {
    const canvas = document.getElementById('diff-canvas');
    if (!canvas) return;

    const ctx = canvas.getContext('2d');
    const width = liveImg.naturalWidth || 1280;
    const height = liveImg.naturalHeight || 800;

    canvas.width = width;
    canvas.height = height;

    // Create offscreen canvas for comparison
    const offCanvasB = document.createElement('canvas');
    offCanvasB.width = width;
    offCanvasB.height = height;
    const ctxB = offCanvasB.getContext('2d');
    ctxB.drawImage(baselineImg, 0, 0, width, height);
    const dataB = ctxB.getImageData(0, 0, width, height).data;

    const offCanvasL = document.createElement('canvas');
    offCanvasL.width = width;
    offCanvasL.height = height;
    const ctxL = offCanvasL.getContext('2d');
    ctxL.drawImage(liveImg, 0, 0, width, height);
    const dataL = ctxL.getImageData(0, 0, width, height).data;

    // Create output diff image data
    const diffImgData = ctx.createImageData(width, height);
    const dataD = diffImgData.data;

    for (let i = 0; i < dataB.length; i += 4) {
        const r1 = dataB[i], g1 = dataB[i+1], b1 = dataB[i+2];
        const r2 = dataL[i], g2 = dataL[i+1], b2 = dataL[i+2];

        // If RGB values differ by more than 30 perceptually
        if (Math.abs(r1 - r2) > 30 || Math.abs(g1 - g2) > 30 || Math.abs(b1 - b2) > 30) {
            dataD[i]   = 255;  // Red
            dataD[i+1] = 0;    // Green
            dataD[i+2] = 122;  // Blue (Pink accent)
            dataD[i+3] = 153;  // Alpha (60% opacity)
        } else {
            dataD[i]   = 0;
            dataD[i+1] = 0;
            dataD[i+2] = 0;
            dataD[i+3] = 0;    // Transparent
        }
    }

    ctx.putImageData(diffImgData, 0, 0);
}

function toggleHeatmap(show) {
    const canvas = document.getElementById('diff-canvas');
    if (canvas) {
        canvas.style.opacity = show ? '1' : '0';
    }
}

// Side-by-side aligned diff rendering
function renderHtmlDiff(baselineHtml, liveHtml, opcodes) {
    const paneBaseline = document.getElementById('pane-baseline');
    const paneLive = document.getElementById('pane-live');
    if (!paneBaseline || !paneLive) return;

    if (!baselineHtml && !liveHtml) {
        paneBaseline.innerHTML = '<div style="color: var(--text-muted); padding: 20px;">No baseline HTML.</div>';
        paneLive.innerHTML = '<div style="color: var(--text-muted); padding: 20px;">No live HTML.</div>';
        return;
    }

    const baselineLines = baselineHtml.split('\n');
    const liveLines = liveHtml.split('\n');

    let baseHtml = '';
    let liveHtmlOut = '';

    opcodes.forEach(opcode => {
        const [tag, i1, i2, j1, j2] = opcode;
        const len1 = i2 - i1;
        const len2 = j2 - j1;
        const maxLen = Math.max(len1, len2);

        for (let offset = 0; offset < maxLen; offset++) {
            let line1 = offset < len1 ? baselineLines[i1 + offset] : null;
            let line2 = offset < len2 ? liveLines[j1 + offset] : null;

            let class1 = 'diff-line';
            let class2 = 'diff-line';

            if (tag === 'replace') {
                if (line1 !== null) class1 += ' deleted';
                if (line2 !== null) class2 += ' added';
            } else if (tag === 'delete') {
                class1 += ' deleted';
            } else if (tag === 'insert') {
                class2 += ' added';
            }

            const val1 = line1 !== null ? escapeHtml(line1) : '';
            const val2 = line2 !== null ? escapeHtml(line2) : '';

            // Add code lines
            baseHtml += `<div class="${class1}">${val1 || '&nbsp;'}</div>`;
            liveHtmlOut += `<div class="${class2}">${val2 || '&nbsp;'}</div>`;
        }
    });

    paneBaseline.innerHTML = baseHtml;
    paneLive.innerHTML = liveHtmlOut;
}

function renderIncidentsTable(incidents) {
    const tbody = document.getElementById('incidents-history-tbody');
    if (!tbody) return;

    if (!incidents || incidents.length === 0) {
        tbody.innerHTML = `
            <tr>
                <td colspan="4" class="empty-state">No recorded threats for this site.</td>
            </tr>
        `;
        return;
    }

    let html = '';
    incidents.forEach(inc => {
        const detected = new Date(inc.detected_at + 'Z').toLocaleString();
        const resolved = inc.resolved_at 
            ? new Date(inc.resolved_at + 'Z').toLocaleString() 
            : '<span class="badge badge-alert">Active Threat</span>';
        
        const action = inc.action_taken ? escapeHtml(inc.action_taken) : '<span style="color: var(--text-muted);">Unresolved</span>';

        html += `
            <tr>
                <td>${detected}</td>
                <td style="color: var(--status-alert); font-weight: bold;">${inc.tamper_score}%</td>
                <td>${resolved}</td>
                <td>${action}</td>
            </tr>
        `;
    });

    tbody.innerHTML = html;
}

// Action Operations

function triggerImmediateScan() {
    const btn = document.getElementById('btn-scan');
    btn.disabled = true;
    btn.innerText = 'Scanning...';

    fetch(`/api/sites/${CURRENT_SITE_ID}/scan`, { method: 'POST' })
        .then(response => response.json())
        .then(res => {
            if (res.success) {
                openDetailModal(
                    '✅', 'restore',
                    'Scan Complete',
                    `Scan finished. Tamper score: <strong>${res.data?.latest_log?.tamper_score ?? 'N/A'}%</strong> — Status: <strong>${res.data?.latest_log?.status?.toUpperCase() ?? 'N/A'}</strong>.`,
                    null, null
                );
            } else {
                openDetailModal('❌', 'danger', 'Scan Failed', res.error || 'Unknown scan error.', null, null);
            }
            loadSiteDetails();
            loadDiffData();
            loadSiteScanLogs();
            btn.disabled = false;
            btn.innerText = 'Scan Now';
        })
        .catch(err => {
            console.error("Scan error:", err);
            openDetailModal('❌', 'danger', 'Connection Error', 'Failed to connect to scan API.', null, null);
            btn.disabled = false;
            btn.innerText = 'Scan Now';
        });
}

function triggerRestore() {
    openDetailModal(
        '🔄', 'restore',
        'Restore to Baseline',
        'This will overwrite the live HTML with the clean baseline and resolve all active incidents. This action is logged to the audit trail.',
        'Confirm Restore',
        'var(--status-restore)',
        () => {
            closeDetailModal();
            fetch(`/api/sites/${CURRENT_SITE_ID}/restore`, { method: 'POST' })
                .then(response => response.json())
                .then(res => {
                    if (res.success) {
                        openDetailModal('✅', 'restore', 'Restore Successful', 'Baseline restored. All active incidents have been resolved.', null, null);
                        loadSiteDetails();
                        loadDiffData();
                        loadSiteScanLogs();
                    } else {
                        openDetailModal('❌', 'danger', 'Restore Failed', res.error || 'Unknown error.', null, null);
                    }
                })
                .catch(err => {
                    console.error("Restore error:", err);
                    openDetailModal('❌', 'danger', 'Network Error', 'Error connecting to restore API.', null, null);
                });
        }
    );
}

function saveSiteSettings(event) {
    event.preventDefault();
    const label = document.getElementById('input-label').value.strip ? document.getElementById('input-label').value.strip() : document.getElementById('input-label').value;
    const interval = document.getElementById('input-interval').value;
    const threshold = document.getElementById('input-threshold').value;

    fetch(`/api/sites/${CURRENT_SITE_ID}/update`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
            label: label,
            scan_interval: parseInt(interval),
            threshold: parseFloat(threshold)
        })
    })
    .then(response => response.json())
    .then(res => {
        if (res.success) {
            alert("Settings updated successfully!");
            loadSiteDetails();
        } else {
            alert("Update failed: " + res.error);
        }
    })
    .catch(err => {
        console.error("Settings save error:", err);
        alert("Error saving settings.");
    });
}

function deleteMonitoredSite() {
    openDetailModal(
        '🗑️', 'danger',
        'Delete Site Mapping',
        '⚠️ This will permanently stop monitoring this site and delete all historical scan logs and incidents. This cannot be undone.',
        'Yes, Delete Site',
        'var(--status-alert)',
        () => {
            closeDetailModal();
            fetch(`/api/sites/${CURRENT_SITE_ID}`, { method: 'DELETE' })
                .then(response => response.json())
                .then(res => {
                    if (res.success) {
                        window.location.href = '/dashboard';
                    } else {
                        openDetailModal('❌', 'danger', 'Delete Failed', res.error || 'Deletion failed.', null, null);
                    }
                })
                .catch(err => {
                    console.error("Delete site error:", err);
                    openDetailModal('❌', 'danger', 'Network Error', 'Error connecting to server.', null, null);
                });
        }
    );
}

// ── Scan Log History ────────────────────────────────────────────
function loadSiteScanLogs() {
    fetch(`/api/scan-logs?site_id=${CURRENT_SITE_ID}&limit=20`)
        .then(r => r.json())
        .then(res => {
            if (res.success && res.data) {
                renderScanLogTable(res.data.logs);
            }
        })
        .catch(err => console.error('Error loading scan logs:', err));
}

function renderScanLogTable(logs) {
    const tbody = document.getElementById('scan-log-tbody');
    if (!tbody) return;

    if (!logs || logs.length === 0) {
        tbody.innerHTML = '<tr><td colspan="5" class="empty-state" style="padding:30px 20px;">No scan logs yet. Trigger a scan to begin.</td></tr>';
        return;
    }

    let html = '';
    logs.forEach(log => {
        const ts = new Date(log.scanned_at + 'Z').toLocaleString();
        const statusCls = log.status === 'alert' ? 'scan-alert' : 'scan-safe';
        const statusLabel = log.status === 'alert' ? '⚠ Defaced' : '✓ Safe';
        const tamperColor = log.status === 'alert' ? 'var(--status-alert)' : 'var(--status-safe)';
        html += `<tr>
            <td>${ts}</td>
            <td style="color:${tamperColor};font-weight:bold;">${log.tamper_score}%</td>
            <td>${log.html_score}%</td>
            <td>${log.image_score}%</td>
            <td><span class="${statusCls}">${statusLabel}</span></td>
        </tr>`;
    });
    tbody.innerHTML = html;
}

// ── Modal System for site_detail page ──────────────────────────
function openDetailModal(iconEmoji, iconClass, title, bodyHtml, confirmLabel, confirmColor, onConfirm) {
    document.getElementById('modal-icon').className = `ws-modal-icon ${iconClass}`;
    document.getElementById('modal-icon').textContent = iconEmoji;
    document.getElementById('modal-title').textContent = title;
    document.getElementById('modal-body').innerHTML = bodyHtml;

    const confirmBtn = document.getElementById('modal-confirm-btn');
    if (confirmLabel && onConfirm) {
        confirmBtn.textContent = confirmLabel;
        confirmBtn.style.background = confirmColor || 'var(--accent-pink)';
        confirmBtn.style.boxShadow = 'none';
        confirmBtn.style.display = 'block';
        pendingDetailModalAction = onConfirm;
    } else {
        // Info-only modal — hide confirm button
        confirmBtn.style.display = 'none';
        pendingDetailModalAction = null;
    }

    document.getElementById('ws-overlay').classList.add('open');
}

function closeDetailModal() {
    document.getElementById('ws-overlay').classList.remove('open');
    // Re-show confirm btn for next use
    document.getElementById('modal-confirm-btn').style.display = 'block';
    pendingDetailModalAction = null;
}

function confirmDetailModal() {
    if (pendingDetailModalAction) {
        pendingDetailModalAction();
        pendingDetailModalAction = null;
    }
}

// Helpers
function escapeHtml(str) {
    if (!str) return '';
    return str.replace(/&/g, "&amp;")
              .replace(/</g, "&lt;")
              .replace(/>/g, "&gt;")
              .replace(/"/g, "&quot;")
              .replace(/'/g, "&#039;");
}
