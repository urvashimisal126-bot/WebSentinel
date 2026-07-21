# 🛡️ WebSentinel — Real-Time Web Defacement Detection & Automated Recovery System

[![Python Version](https://img.shields.io/badge/python-3.11%20%7C%203.12%20%7C%203.14-3776AB?style=for-the-badge&logo=python&logoColor=white)](https://python.org)
[![Framework](https://img.shields.io/badge/Flask-3.0.3-000000?style=for-the-badge&logo=flask&logoColor=white)](https://flask.palletsprojects.com/)
[![Engine](https://img.shields.io/badge/Playwright-Chromium-45BA4B?style=for-the-badge&logo=playwright&logoColor=white)](https://playwright.dev/)
[![Database](https://img.shields.io/badge/SQLite-WAL%20Mode-003B57?style=for-the-badge&logo=sqlite&logoColor=white)](https://www.sqlite.org/)
[![License](https://img.shields.io/badge/License-MIT-green.svg?style=for-the-badge)](LICENSE)

**WebSentinel** is a full-stack cybersecurity monitoring application designed to detect web defacement attacks in real-time, alert administrators, and perform automated baseline rollbacks with a single click.

It combines **perceptual image diffing (ImageHash + Pillow)** and **structural HTML comparison (`difflib`)** with headless browser snapshots via **Playwright** to continuously audit web application integrity.

---

## ✨ Key Features

- 👁️ **24/7 Automated Integrity Audits**: Scheduled background scanning powered by **APScheduler** captures DOM structures and visual screenshots at configurable intervals.
- 🎨 **Perceptual Visual Diffing & Heatmaps**: Detects visual defacements (banners, defacement graphics, layout changes) by computing Hamming distance between image hashes, rendering an interactive **Pink Diff Heatmap**.
- 🧬 **Structural HTML Diffing**: Line-by-line DOM auditing highlights injected scripts, malicious tags, deleted elements, or altered content.
- ⚡ **Instant Automated Restoration**: Restores defaced target applications to their clean baseline state directly from saved structural baselines with one click.
- 🧪 **Built-in Mock Target & Defacement Simulator**: Built-in interactive mock targets and a `simulate_attack.py` CLI script to test attack scenarios without modifying production web servers.
- 📊 **Incident Management & PDF Reports**: Track security incident timelines, status changes, and generate executive PDF security audit reports using **ReportLab**.
- 🌌 **Dark Cyber Console UI**: Darktrace-style glassmorphism interface featuring dynamic canvas particle backgrounds, glowing status indicators, and responsive analytics widgets.

---

## 🏗️ System Architecture & Workflow

```
 ┌────────────────┐      APScheduler      ┌──────────────────┐
 │ Target Website │ ◄───────────────────► │  Playwright Headless │
 └───────┬────────┘                       └────────┬─────────┘
         │                                         │ Screenshot & DOM
         │                                         ▼
 ┌───────▼────────┐                       ┌──────────────────┐
 │ Baseline Snapshot│                       │  Diff Engine     │
 └───────┬────────┘                       │ (Perceptual + DOM)│
         │                                └────────┬─────────┘
         ▼                                         │
 ┌─────────────────────────────────────────────────▼─────────┐
 │                  WebSentinel Control Console              │
 │  • Dashboard Alerts   • Overlay Heatmap   • 1-Click Restore │
 └───────────────────────────────────────────────────────────┘
```

---

## 🛠️ Technology Stack

| Layer | Technology |
| :--- | :--- |
| **Backend Framework** | Python 3.11+ / Flask 3.0.3 |
| **Database & ORM** | SQLite (WAL Mode) + SQLAlchemy 2.0 |
| **Task Scheduling** | APScheduler (Advanced Python Scheduler) |
| **Browser Automation** | Playwright (Headless Chromium) |
| **Image Analysis** | Pillow (PIL) + ImageHash (Perceptual Hashing) |
| **Diff Algorithms** | Python `difflib` + NumPy array operations |
| **Report Generator** | ReportLab |
| **Frontend Console** | HTML5, CSS3 Tokens (Glassmorphism), Vanilla JavaScript, Chart.js |

---

## 🚀 Quick Start Guide

### Prerequisites

Ensure you have **Python 3.11+** installed on your system.

### 1. Clone Repository & Setup Virtual Environment

```bash
git clone https://github.com/urvashimisal126-bot/WebSentinel.git
cd WebSentinel

# Create & activate virtual environment (Windows)
python -m venv .venv
.venv\Scripts\activate

# Create & activate virtual environment (Linux/macOS)
python3 -m venv .venv
source .venv/bin/activate
```

### 2. Install Dependencies

```bash
pip install -r requirements.txt
python -m playwright install chromium
```

### 3. Run the Server

```bash
python app.py
```

Open your browser and navigate to **`http://localhost:5000`**.

---

## 🧪 Demo: Attack & Recovery Walkthrough

WebSentinel includes built-in mock targets so you can demonstrate real-time attack detection and recovery out of the box:

1. **Register a Target Site**
   - Click **Add Site** in the navigation bar.
   - Enter a site name (e.g., `Secure Financial Portal`).
   - Check **Generate Local Mock Target (Defacement Demo)**.
   - Click **Start Monitoring**. WebSentinel automatically captures the clean baseline HTML and screenshot.

2. **Inspect Baseline**
   - Verify status shows **Safe** (Green indicator).
   - Click **Details** to view the baseline screenshot and DOM structure.

3. **Simulate a Defacement Attack**
   - Open a terminal and run the attack simulator with your Site ID (default `1`):
     ```bash
     python simulate_attack.py 1
     ```
   - This injects a defacement banner (`"HACKED BY WebSentinel Demo 💀"`) into the target.

4. **Trigger Defacement Detection**
   - Click **Scan Now** in the WebSentinel Dashboard (or wait for automatic background scanning).
   - The status immediately transitions to **Defaced** with glowing red warning indicators.
   - View **Details** and enable **Overlay Diff Heatmap** to visually locate the defaced area highlighted in pink.

5. **One-Click Automated Restoration**
   - Click **Restore Site**.
   - WebSentinel reverts the target's DOM to the verified baseline state and updates incident logs.
   - Click **Scan Now** to confirm the target site returns to **Safe** state.

6. **Generate Incident PDF Report**
   - Navigate to **Incident Logs** and click **Download PDF Report** to export the security summary report.

---

## 📂 Project Directory Structure

```
WebSentinel/
├── app.py              # Flask server routes, REST APIs, mock targets & report generation
├── models.py           # SQLAlchemy database models (MonitoredSite, ScanResult, Incident)
├── database.py         # DB connection management & WAL mode configuration
├── scheduler.py        # APScheduler background periodic scanning tasks
├── screenshotter.py    # Playwright async screenshot capture engine
├── diff.py             # Image hash comparison, diff heatmaps & HTML text diffs
├── simulate_attack.py  # CLI script for simulating defacement attacks
├── requirements.txt    # Python package dependencies
├── README.md           # Project documentation
├── static/             # Stylesheets, JS scripts, icons, canvas particles
├── templates/          # Jinja2 HTML templates for WebSentinel UI console
└── screenshots/        # Local storage for site baselines, live scans & diff heatmaps
```

---

## 📝 License

Distributed under the MIT License. See `LICENSE` for more details.

---

## 👩‍💻 Author

**Urvashi**  
*AITR Indore — CSE (AI/ML)*  
*Fundamentals of Cybersecurity Project*
