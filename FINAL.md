# WebSentinel — Master Build Prompt
**Execute this prompt in Cursor / Claude Code. Work phase by phase. Do not skip ahead.**

---

## CONTEXT

You are building **WebSentinel** — a real-time web defacement detection and automated recovery system.

- **Stack:** Python 3.11 + Flask + APScheduler + SQLite + SQLAlchemy + Playwright + Pillow + difflib
- **Frontend:** Vanilla HTML + CSS + JS (no framework). Dark cybersecurity aesthetic (Darktrace-style).
- **Runs:** 100% localhost. No cloud. No Docker required.
- **Author:** Urvashi — AITR Indore, CSE AI/ML, Fundamentals of Cyber Security Mini Project.

---

## DESIGN SYSTEM (apply to every HTML file — no exceptions)

```css
/* paste into styles/tokens.css — import in every page */
:root {
  /* Colors */
  --bg-base:        #000000;
  --bg-deep:        #050505;
  --bg-card:        rgba(255,255,255,0.02);
  --border-card:    rgba(255,255,255,0.05);
  --border-hover:   rgba(255,255,255,0.12);
  --accent-pink:    #FF007A;
  --accent-orange:  #FF6B00;
  --accent-warm:    #FF8A00;
  --text-primary:   #FFFFFF;
  --text-secondary: #CFCFCF;
  --text-muted:     #8A8A8A;
  --status-safe:    #0E9F6E;
  --status-alert:   #FF2E63;
  --status-scan:    #FF8A00;
  --status-restore: #818CF8;

  /* Typography */
  --font-main: 'Inter', sans-serif;
  --fs-hero:   72px;
  --fs-h1:     48px;
  --fs-h2:     32px;
  --fs-h3:     20px;
  --fs-body:   16px;
  --fs-small:  14px;
  --fs-label:  12px;
  --fw-bold:   800;
  --fw-semi:   700;
  --fw-reg:    400;
  --lh-tight:  1.0;
  --ls-label:  0.12em;

  /* Radii */
  --radius-btn:  999px;
  --radius-card: 20px;
  --radius-sm:   8px;

  /* Shadows / Glows */
  --glow-pink:   0 0 40px rgba(255,0,122,0.45);
  --glow-orange: 0 0 60px rgba(255,107,0,0.35);
  --glow-card:   0 0 30px rgba(255,0,122,0.15);

  /* Spacing */
  --section-pad: 160px;
  --card-pad:    28px;
}

/* Gradient button */
.btn-primary {
  background: linear-gradient(90deg, #FF007A, #FF6B00);
  border-radius: var(--radius-btn);
  color: #fff;
  font-weight: var(--fw-semi);
  font-size: 14px;
  padding: 12px 28px;
  border: none;
  cursor: pointer;
  box-shadow: var(--glow-pink);
  transition: transform 300ms ease-out, box-shadow 300ms ease-out;
}
.btn-primary:hover {
  transform: scale(1.04);
  box-shadow: 0 0 60px rgba(255,0,122,0.65);
}

/* Ghost button */
.btn-ghost {
  background: transparent;
  border: 1px solid rgba(255,255,255,0.15);
  border-radius: var(--radius-btn);
  color: #fff;
  font-size: 14px;
  padding: 12px 28px;
  cursor: pointer;
  transition: border-color 300ms ease-out, background 300ms ease-out;
}
.btn-ghost:hover { border-color: rgba(255,255,255,0.4); background: rgba(255,255,255,0.04); }

/* Card */
.card {
  background: var(--bg-card);
  border: 1px solid var(--border-card);
  border-radius: var(--radius-card);
  padding: var(--card-pad);
  transition: transform 300ms ease-out, border-color 300ms ease-out, box-shadow 300ms ease-out;
}
.card:hover {
  transform: translateY(-4px);
  border-color: var(--border-hover);
  box-shadow: var(--glow-card);
}

/* Label pill */
.label-pill {
  display: inline-block;
  border: 1px solid rgba(255,255,255,0.12);
  border-radius: 999px;
  font-size: var(--fs-label);
  letter-spacing: var(--ls-label);
  text-transform: uppercase;
  padding: 5px 14px;
  color: var(--text-muted);
  margin-bottom: 20px;
}

/* Status badge */
.badge { border-radius: 999px; font-size: 11px; font-weight: 700; padding: 3px 10px; letter-spacing: 0.05em; text-transform: uppercase; }
.badge-safe    { background: rgba(14,159,110,0.15);  color: var(--status-safe); }
.badge-alert   { background: rgba(255,46,99,0.15);   color: var(--status-alert); }
.badge-scan    { background: rgba(255,138,0,0.15);   color: var(--status-scan); }
.badge-restore { background: rgba(129,140,248,0.15); color: var(--status-restore); }

/* Particle canvas — always full-page, z-index 0 */
#particle-canvas { position:fixed; inset:0; z-index:0; pointer-events:none; }

/* Hero ambient glow */
.hero-glow {
  position: absolute;
  width: 600px; height: 300px;
  background: radial-gradient(ellipse, rgba(255,107,0,0.35) 0%, transparent 70%);
  filter: blur(60px);
  left: 50%; top: 60%;
  transform: translate(-50%, -50%);
  pointer-events: none;
  z-index: 0;
}
```

### Particle animation (copy into every page's `<script>`)
```js
// Particles — paste once per page before closing </body>
(function(){
  const c = document.getElementById('particle-canvas');
  if (!c) return;
  const ctx = c.getContext('2d');
  let W, H, pts = [];
  function resize(){ W = c.width = innerWidth; H = c.height = innerHeight; }
  function init(){
    pts = Array.from({length: 80}, () => ({
      x: Math.random()*W, y: Math.random()*H,
      r: Math.random()*1.2+0.3,
      vx: (Math.random()-0.5)*0.18, vy: (Math.random()-0.5)*0.18,
      o: Math.random()*0.5+0.1
    }));
  }
  function draw(){
    ctx.clearRect(0,0,W,H);
    pts.forEach(p => {
      ctx.beginPath();
      ctx.arc(p.x, p.y, p.r, 0, Math.PI*2);
      ctx.fillStyle = `rgba(255,255,255,${p.o})`;
      ctx.fill();
      p.x += p.vx; p.y += p.vy;
      if(p.x<0||p.x>W) p.vx*=-1;
      if(p.y<0||p.y>H) p.vy*=-1;
    });
    requestAnimationFrame(draw);
  }
  resize(); init(); draw();
  addEventListener('resize', ()=>{ resize(); init(); });
})();
```

---

## PROJECT STRUCTURE

Generate this exact file tree — do not deviate:

```
websentinel/
├── app.py                   # Flask app + API routes
├── scheduler.py             # APScheduler scan jobs
├── diff.py                  # HTML + image diff engine
├── screenshotter.py         # Playwright screenshot
├── models.py                # SQLAlchemy models
├── database.py              # DB init + session
├── email_alert.py           # SMTP alert (optional)
├── simulate_attack.py       # Demo defacement script
├── requirements.txt
├── styles/
│   └── tokens.css           # Design system (above)
├── templates/
│   ├── base.html            # Nav + particle canvas + glow
│   ├── index.html           # Landing page (marketing)
│   ├── dashboard.html       # Main monitoring dashboard
│   ├── site_detail.html     # Per-site detail + diff view
│   ├── add_site.html        # Register new site form
│   ├── audit_log.html       # Full incident log table
│   └── login.html           # Auth page (optional)
├── static/
│   ├── dashboard.js         # Dashboard polling + actions
│   ├── diff_viewer.js       # Visual diff side-by-side
│   └── particles.js         # (optional extract)
└── screenshots/             # Stored baseline + live PNGs
```

---

## PHASE 1 — Backend Core

### `requirements.txt`
```
flask==3.0.3
apscheduler==3.10.4
sqlalchemy==2.0.30
playwright==1.44.0
pillow==10.3.0
imagehash==4.3.1
requests==2.32.2
```

### `models.py`
Create 4 SQLAlchemy models:

```python
# Site: id, url, label, scan_interval(int, default=60),
#       threshold(float, default=0.30), status(str: safe/alert/scanning/restored),
#       created_at(datetime)
#
# Baseline: id, site_id(FK→Site), html_content(Text), screenshot_path(str),
#           content_hash(str), captured_at(datetime)
#
# ScanLog: id, site_id(FK→Site), scanned_at(datetime), tamper_score(float),
#          html_score(float), image_score(float), status(str)
#
# Incident: id, site_id(FK→Site), detected_at(datetime), resolved_at(datetime, nullable),
#           tamper_score(float), action_taken(str, nullable), is_resolved(bool, default=False)
```

### `database.py`
```python
# SQLite + SQLAlchemy session factory
# DB file: websentinel.db
# Expose: engine, SessionLocal, Base, init_db()
```

### `diff.py`
```python
# html_diff(baseline_html: str, live_html: str) -> float  [0.0–1.0]
#   Use difflib.SequenceMatcher(None, baseline, live).ratio()
#   Return 1.0 - ratio  (higher = more different)
#
# image_diff(path_a: str, path_b: str) -> float  [0.0–1.0]
#   Use imagehash.phash on both images via Pillow
#   Hamming distance / 64  (normalized)
#
# combined_score(html_score, image_score, w_html=0.5, w_img=0.5) -> float
#   Weighted average. Return round(score * 100, 2)  → tamper %
```

### `screenshotter.py`
```python
# async take_screenshot(url: str, save_path: str) -> bool
#   Use playwright async API, headless Chromium
#   viewport: 1280x800
#   wait_until: 'networkidle'
#   full_page: True
#   On error: return False, log the exception
#
# Sync wrapper: screenshot_sync(url, save_path) using asyncio.run()
```

### `scheduler.py`
```python
# scan_site(site_id) — main job function:
#   1. Fetch site from DB. Set status = 'scanning'.
#   2. Fetch live HTML via requests (UA: 'WebSentinel/1.0').
#   3. Take screenshot → screenshots/live_{site_id}.png
#   4. Run diff.html_diff + diff.image_diff → combined score
#   5. Create ScanLog entry.
#   6. If score > site.threshold:
#        Create Incident. Set site.status = 'alert'.
#   7. Else: site.status = 'safe'.
#   8. Commit DB.
#
# start_scheduler(app):
#   BackgroundScheduler. On startup, add job per site from DB.
#   Expose: add_site_job(site_id, interval), remove_site_job(site_id)
```

### `app.py`
```python
# Flask app. Import all models, scheduler, diff, screenshotter.
# Call init_db() on startup. Call start_scheduler(app).
#
# ROUTES (all JSON API under /api/):
#
# POST   /api/sites          → register site, capture baseline, add scheduler job
#                              Body: {url, label, scan_interval, threshold}
#                              Returns: site dict
#
# GET    /api/sites          → list all sites with latest scan_log
#
# GET    /api/sites/<id>     → single site detail
#
# DELETE /api/sites/<id>     → remove site + scheduler job
#
# POST   /api/sites/<id>/scan    → trigger immediate scan_site(id)
#
# POST   /api/sites/<id>/restore → copy baseline HTML back, set status='restored',
#                                  resolve open Incident
#
# GET    /api/sites/<id>/diff    → return latest ScanLog + baseline/live screenshot paths
#
# GET    /api/sites/<id>/log     → return all Incidents for site
#
# GET    /api/audit             → return all Incidents across all sites (paginated, limit=50)
#
# PAGE ROUTES (return templates):
# GET /              → index.html
# GET /dashboard     → dashboard.html
# GET /sites/<id>    → site_detail.html
# GET /add           → add_site.html
# GET /log           → audit_log.html
```

### `email_alert.py`
```python
# send_alert(to_email, site_label, url, tamper_score, detected_at)
#   SMTP via smtplib + ssl. Reads SMTP config from env vars:
#   SMTP_HOST, SMTP_PORT, SMTP_USER, SMTP_PASS, ALERT_EMAIL
#   HTML email body: dark themed, shows site, score, timestamp.
#   Fail silently with a logged warning if SMTP not configured.
```

### `simulate_attack.py`
```python
# Standalone script — run manually for demo.
# Usage: python simulate_attack.py <site_id>
# Action: Fetches baseline HTML from DB. Injects a <div> overlay:
#   position:fixed; top:0; left:0; width:100%; height:100%; z-index:9999;
#   background:#0d0d0d; color:#ff007a; font-size:48px; text-align:center;
#   content: "HACKED BY WebSentinel Demo 💀"
# Saves modified HTML as screenshots/simulated_defaced_{site_id}.html
# Prints: "Attack simulated. Run a scan to detect it."
# NOTE: Never modifies external live sites. Local only.
```

---

## PHASE 2 — Frontend Pages

All pages extend `base.html`. Apply full design system. Use Inter from Google Fonts.

### `base.html`
```
- <canvas id="particle-canvas"></canvas>  (fixed, full screen, z-0)
- Navbar: left = "WS WebSentinel" (logo); center = Dashboard | Sites | Log; right = "Add Site" btn-primary
- Navbar: position sticky, backdrop-filter: blur(12px), background: rgba(0,0,0,0.7), border-bottom: 1px solid rgba(255,255,255,0.05)
- Hero glow div (only on index.html, conditionally)
- Inject particles.js at bottom
- Fade-in animation on <main>: opacity 0→1, 400ms ease-out
```

### `index.html` (Landing / Marketing page)
```
HERO SECTION:
- Label pill: "REAL-TIME PROTECTION"
- H1 (72px, weight 800, lh 1.0): "Detect. Alert.\nRestore."
  → Gradient text on "Restore": background-clip text, gradient(90deg, #FF007A, #FF6B00)
- Subheading (18px, #CFCFCF): "WebSentinel monitors your websites 24/7 and restores them before anyone notices."
- Two buttons: [Start Monitoring →] btn-primary  |  [How It Works] btn-ghost
- Orange ambient glow behind hero (radial-gradient, blur 80px)
- Floating particles canvas

STATS ROW (4 cards, horizontal):
- "60s" / Default scan interval
- "Dual-layer" / HTML + Visual diff
- "1-click" / Instant restore
- "100%" / Audit coverage

HOW IT WORKS (3 steps, horizontal cards):
- Step 01: Shield icon — "Snapshot" — Register your site. We capture the baseline HTML and screenshot.
- Step 02: Eye icon — "Monitor" — Our engine scans every 60 seconds. Tamper score computed instantly.
- Step 03: Zap icon — "Restore" — One click reverts your site to the clean baseline.

FEATURE GRID (6 cards, 3×2):
- Real-Time Detection / Visual Diff View / One-Click Restore / Audit Log / Email Alerts / Attack Simulation

CTA BANNER:
- "Your Sites Are Being Watched Right Now"
- [Open Dashboard →] btn-primary centered
```

### `dashboard.html` (Main admin screen)
```
TOP BAR:
- "Dashboard" H1 (32px)
- Subtitle: "Monitoring N sites — Last scan: Xs ago"
- Right: [+ Add Site] btn-primary | [Scan All] btn-ghost

STAT CARDS ROW (4, auto-poll via JS every 30s):
- Total Sites | Active Alerts | Scans Today | Incidents Resolved

SITES TABLE (card wrapper, dark):
Columns: Site Label | URL | Status Badge | Tamper Score | Last Scanned | Actions
- Status badge: Safe (green) / Alert (red pulsing) / Scanning (orange spin) / Restored (purple)
- Alert rows: card border flashes rgba(255,46,99,0.3) — CSS animation: alert-pulse 2s infinite
- Actions per row: [Scan Now] [Restore] [View Details] — all buttons inline, small
- Empty state: centered, muted text "No sites monitored yet", [Add your first site →] btn-primary

RECENT INCIDENTS (bottom, card):
- Last 5 incidents table: Site | Detected | Tamper % | Status | Action
```

### `site_detail.html` (Per-site page)
```
HEADER:
- Back arrow ← | Site label (H1) | Status badge | [Scan Now] [Restore] buttons

METADATA CARDS ROW:
- URL | Scan Interval | Threshold | Baseline Captured | Total Incidents

VISUAL DIFF VIEWER (card, full width):
- Two side-by-side screenshot iframes/images
- Left: "Baseline" label | Right: "Live" label
- Tamper score shown large (e.g. "87.3%" in accent-pink if alert)
- Pixel diff heatmap overlay toggle (checkbox)
- "No diff yet — trigger a scan first" empty state

HTML DIFF PANEL (card, below):
- Two <pre> blocks side-by-side, syntax highlighted minimally
- Changed lines highlighted: rgba(255,0,122,0.15) background

INCIDENT HISTORY TABLE (card):
- Columns: Detected At | Tamper Score | Resolved At | Action Taken
- Paginated, 10 per page

SETTINGS PANEL (card, collapsible):
- Editable: scan_interval, threshold, label
- [Save Changes] btn-primary | [Delete Site] btn-ghost (red border on hover)
```

### `add_site.html` (Register site form)
```
- Centered card (max-width 560px), dark glass
- Label pill: "NEW SITE"
- H1: "Monitor a Website"
- Fields (all dark input styling — bg: rgba(255,255,255,0.04), border: rgba(255,255,255,0.08), radius: 10px, color: white):
    - Site Label (text)
    - Website URL (url, placeholder: https://...)
    - Scan Interval in seconds (number, default 60, min 30)
    - Tamper Threshold % (number, default 30, min 5, max 95)
    - Email Alert (email, optional)
- [Start Monitoring →] btn-primary full-width
- On submit: POST /api/sites → redirect to dashboard
- Loading state on button: spinner + "Capturing baseline..."
```

### `audit_log.html` (Full incident log)
```
- H1: "Incident Audit Log"
- Filter bar: [All] [Active] [Resolved] pill toggles + date range input
- Full-width table (card):
  ID | Site | Detected | Tamper % | Resolved | Action Taken | Status badge
- Export button top-right: [Download PDF Report] — triggers /api/audit?export=pdf
- Pagination: 20 per page, prev/next buttons
```

---

## PHASE 3 — JavaScript

### `static/dashboard.js`
```js
// 1. On load: GET /api/sites → render sites table
// 2. Poll every 30s: re-fetch and update status badges + tamper scores in-place (no full reload)
// 3. "Scan Now" button: POST /api/sites/<id>/scan → show spinner → refresh row
// 4. "Restore" button: confirm dialog → POST /api/sites/<id>/restore → update badge to Restored
// 5. Alert badge: if status==='alert', add CSS class 'alert-pulse' to row
// 6. Update subtitle "Last scan: Xs ago" using last ScanLog timestamp
// 7. Stat cards: compute totals from sites array client-side
```

### `static/diff_viewer.js`
```js
// On site_detail.html:
// 1. GET /api/sites/<id>/diff → load baseline_screenshot + live_screenshot into two <img>
// 2. Show tamper_score prominently
// 3. Pixel diff toggle: draw diff overlay on <canvas> using getImageData comparison
//    (pixel-by-pixel: if R/G/B differs > 30, mark pixel rgba(255,0,122,0.6))
// 4. HTML diff: fetch diff data, render two <pre> blocks, highlight changed lines
// 5. "Last scanned X minutes ago" timestamp
```

---

## PHASE 4 — CSS Animations

Add to `styles/tokens.css`:

```css
/* Alert pulse on defaced site row */
@keyframes alert-pulse {
  0%, 100% { border-color: rgba(255,46,99,0.1); box-shadow: none; }
  50%       { border-color: rgba(255,46,99,0.5); box-shadow: 0 0 20px rgba(255,46,99,0.2); }
}
.alert-pulse { animation: alert-pulse 2s ease-in-out infinite; }

/* Scanning spinner on badge */
@keyframes spin { to { transform: rotate(360deg); } }
.badge-scan::before {
  content: ''; display: inline-block; width: 8px; height: 8px;
  border: 1.5px solid var(--status-scan); border-top-color: transparent;
  border-radius: 50%; animation: spin 0.8s linear infinite; margin-right: 6px;
  vertical-align: middle;
}

/* Fade in for page load */
@keyframes fadeIn { from { opacity:0; transform: translateY(8px); } to { opacity:1; transform: none; } }
.fade-in { animation: fadeIn 400ms ease-out forwards; }

/* Gradient text */
.gradient-text {
  background: linear-gradient(90deg, #FF007A, #FF6B00);
  -webkit-background-clip: text; -webkit-text-fill-color: transparent;
  background-clip: text;
}

/* Glow pulse on stat cards */
@keyframes glow-pulse {
  0%, 100% { box-shadow: 0 0 0 rgba(255,0,122,0); }
  50%       { box-shadow: 0 0 24px rgba(255,0,122,0.2); }
}
.glow-pulse { animation: glow-pulse 3s ease-in-out infinite; }
```

---

## PHASE 5 — Run & Demo

### `README.md` (generate this too)
```
# WebSentinel

## Setup
pip install -r requirements.txt
playwright install chromium
python app.py

## Demo flow
1. Open http://localhost:5000
2. Go to Dashboard → Add Site → enter any public URL
3. Wait 60s for first scan OR click "Scan Now"
4. Run: python simulate_attack.py <site_id>
5. Click "Scan Now" → watch status change to Alert
6. Click "Restore" → status returns to Safe
7. View Audit Log for full timeline

## Environment vars (optional, for email alerts)
SMTP_HOST=smtp.gmail.com
SMTP_PORT=587
SMTP_USER=you@gmail.com
SMTP_PASS=app-password
ALERT_EMAIL=admin@yoursite.com
```

---

## CONSTRAINTS — DO NOT VIOLATE

1. Every HTML page must include `<canvas id="particle-canvas">` and the particle JS.
2. Every HTML page must import `styles/tokens.css` as the first stylesheet.
3. All colors must come from CSS variables — no hardcoded hex in HTML/JS.
4. Status badges must use `.badge .badge-safe/alert/scan/restore` classes only.
5. No external UI libraries (no Bootstrap, Tailwind, MUI). Tokens.css only.
6. `simulate_attack.py` must never make HTTP requests to external URLs.
7. All API responses must be JSON with shape `{success: bool, data: ..., error: str|null}`.
8. SQLite WAL mode: `PRAGMA journal_mode=WAL;` on every connection.
9. Screenshots saved to `screenshots/` directory. Create if not exists.
10. `app.py` must call `init_db()` before `start_scheduler()` before `app.run()`.

---

## WHAT TO BUILD — EXECUTION ORDER

```
Phase 1:  models.py → database.py → diff.py → screenshotter.py
Phase 2:  scheduler.py → email_alert.py → app.py (API routes only)
Phase 3:  styles/tokens.css → base.html → index.html
Phase 4:  dashboard.html → dashboard.js
Phase 5:  site_detail.html → diff_viewer.js
Phase 6:  add_site.html → audit_log.html
Phase 7:  simulate_attack.py → README.md
Phase 8:  Test full flow end-to-end. Fix errors. Do not add new features.
```

Execute each phase fully before moving to the next.
After Phase 8, the project is submission-ready.

---

*WebSentinel v1.0 — Urvashi, AITR Indore — Fundamentals of Cyber Security*
