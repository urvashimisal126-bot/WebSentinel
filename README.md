# WebSentinel

WebSentinel is a real-time web defacement detection and automated recovery system. It monitors your websites 24/7, computes visual & structural integrity scores, and restores modified systems back to their baseline structure with one click.

- **Stack:** Python 3.11/3.14 + Flask + APScheduler + SQLite (WAL Mode) + SQLAlchemy + Playwright + Pillow + difflib + imagehash + reportlab
- **Design Aesthetic:** Dark cybersecurity console (Darktrace-style) featuring glassmorphism, responsive canvas background particles, and visual status glow indicators.
- **Author:** Urvashi — AITR Indore, CSE AI/ML, Fundamentals of Cyber Security Mini Project.

---

## Installation & Setup

1. **Clone or Navigate to the Directory**
   Ensure you are in the workspace directory containing the files.

2. **Install Python Dependencies**
   It is recommended to run in a virtual environment. Install packages using the updated requirements file:
   ```bash
   pip install -r requirements.txt
   ```

3. **Install Playwright Headless Browser**
   Deploy the Playwright headless Chromium engine:
   ```bash
   python -m playwright install chromium
   ```

4. **Run the Application**
   Launch the Flask server:
   ```bash
   python app.py
   ```
   Open your browser and navigate to: `http://localhost:5000`

---

## Demo Defacement & Recovery Walkthrough

WebSentinel contains built-in targets allowing a complete local demonstration without editing external servers.

1. **Register a Target Site**
   - Click **Add Site** in the navigation bar.
   - Enter a site name (e.g., `Secure Financial System`).
   - Check the **Generate Local Mock Target (Defacement Demo)** checkbox. This automatically configures a local mock page hosted at `http://127.0.0.1:5000/mock_site/<site_id>`.
   - Click **Start Monitoring**. The system captures the baseline HTML code and Playwright visual screenshot.

2. **Verify Baseline State**
   - The site status should show as **Safe**.
   - Click **Details** to see the side-by-side baseline and live screenshots (which will match perfectly) and code comparison views.

3. **Simulate a Defacement Attack**
   - Open your command line and run the simulation tool, passing the ID of your registered site (typically `1` for the first site):
     ```bash
     python simulate_attack.py 1
     ```
   - This overlays a huge `"HACKED BY WebSentinel Demo 💀"` banner on your live mock site.

4. **Trigger Scan & Detect Intrusion**
   - Wait 60 seconds for the automatic scanner to run, or click **Scan Now** in the dashboard.
   - The site status immediately shifts to **Defaced** (flashing a pulsing red warning outline).
   - In the **Details** page, check the **Overlay Diff Heatmap** checkbox. A pink highlighter will overlay the screenshot showing exactly where the canvas defacement occurred. The code comparison panel will highlight the injected hacker HTML in pink.

5. **Execute Restoration Recovery**
   - Click **Restore** on the row, or inside the detail view settings.
   - The system copies the baseline HTML back into the mock server, deletes the simulated threat, sets status to **Restored**, and marks the security incident log as resolved.
   - Click **Scan Now** again to verify the site is back to **Safe**.

6. **Examine Audit History**
   - Navigate to the **Incident Log** to see the timeline of defacements and resolutions, and click **Download PDF Report** to save a PDF report.
