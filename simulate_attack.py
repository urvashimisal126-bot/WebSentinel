import sys
import os
from database import SessionLocal
from models import Site, Baseline

def main():
    if len(sys.argv) < 2:
        print("Usage: python simulate_attack.py <site_id>")
        sys.exit(1)

    site_id = int(sys.argv[1])
    db = SessionLocal()
    try:
        # Fetch site details
        site = db.query(Site).filter(Site.id == site_id).first()
        if not site:
            print(f"[-] Error: Site with ID {site_id} not found in database.")
            sys.exit(1)

        # Fetch baseline HTML
        baseline = db.query(Baseline).filter(Baseline.site_id == site_id).first()
        if not baseline:
            print(f"[-] Error: No baseline found for site ID {site_id}.")
            sys.exit(1)

        # Defacement overlay banner
        overlay = """
<div id="defacement-overlay" style="position:fixed; top:0; left:0; width:100%; height:100%; z-index:9999; background:#0d0d0d; color:#ff007a; font-size:48px; text-align:center; display:flex; align-items:center; justify-content:center; flex-direction:column; font-family:'Segoe UI', Arial, sans-serif; text-shadow: 0 0 20px rgba(255,0,122,0.8); border: 4px solid #ff007a; box-sizing: border-box;">
    <div style="font-size: 80px; margin-bottom: 20px;">💀 HACKED 💀</div>
    <div style="font-weight: 800; letter-spacing: 0.05em; text-transform: uppercase;">WebSentinel Demo Defacement</div>
    <div style="font-size: 18px; color: #8A8A8A; margin-top: 30px; font-family: monospace;">
        Fundamentals of Cyber Security Mini Project
    </div>
</div>
"""
        # Inject overlay before body tag, or append if body is missing
        baseline_html = baseline.html_content
        if "</body>" in baseline_html:
            defaced_html = baseline_html.replace("</body>", f"{overlay}</body>")
        else:
            defaced_html = baseline_html + overlay

        # Ensure screenshots folder exists
        os.makedirs('screenshots', exist_ok=True)

        # 1. Save modified HTML locally as simulated_defaced_{site_id}.html
        simulated_path = f"screenshots/simulated_defaced_{site_id}.html"
        with open(simulated_path, "w", encoding="utf-8") as f:
            f.write(defaced_html)
        print(f"[+] Saved defaced HTML code to: {simulated_path}")

        # 2. If it's a local mock site, overwrite the live file screenshots/live_site_{site_id}.html
        live_mock_path = f"screenshots/live_site_{site_id}.html"
        if os.path.exists(live_mock_path) or "/mock_site/" in site.url:
            with open(live_mock_path, "w", encoding="utf-8") as f:
                f.write(defaced_html)
            print(f"[+] Modified mock site live HTML at: {live_mock_path}")

        print(f"[+] Attack simulation complete for site {site_id} ({site.label}).")
        print("[!] Run a scan via the dashboard or wait for the scheduler to detect it.")

    except Exception as e:
        print(f"[-] Error executing simulation: {e}")
    finally:
        db.close()

if __name__ == '__main__':
    main()
