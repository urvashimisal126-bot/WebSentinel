from flask import Flask, request, jsonify, render_template, send_from_directory, make_response
from database import SessionLocal, init_db
from models import Site, Baseline, ScanLog, Incident, AuditEvent
from scheduler import start_scheduler, add_site_job, remove_site_job, scan_site
import diff
from screenshotter import screenshot_sync, get_page_html_sync

import os
import hashlib
import datetime
import io
import logging
from sqlalchemy import desc

# Set up logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Try importing reportlab for PDF generation
try:
    from reportlab.lib.pagesizes import letter
    from reportlab.pdfgen import canvas
    REPORTLAB_AVAILABLE = True
except ImportError:
    REPORTLAB_AVAILABLE = False

app = Flask(
    __name__,
    template_folder="templates",
    static_folder="static"
)

# Custom route to serve the styles directory
@app.route('/styles/<path:filename>')
def serve_styles(filename):
    return send_from_directory('styles', filename)

# Custom route to serve screenshots
@app.route('/screenshots/<path:filename>')
def serve_screenshots(filename):
    return send_from_directory('screenshots', filename)

# Endpoint to host mock sites locally for defacement and recovery demonstration
@app.route('/mock_site/<int:site_id>')
def serve_mock_site(site_id):
    """
    Serves a local mock site page.
    Reads screenshots/live_site_{site_id}.html if it exists, otherwise falls back
    to the baseline HTML from DB or a default template.
    """
    path = f"screenshots/live_site_{site_id}.html"
    if not os.path.exists(path):
        db = SessionLocal()
        try:
            baseline = db.query(Baseline).filter(Baseline.site_id == site_id).first()
            if baseline:
                os.makedirs('screenshots', exist_ok=True)
                with open(path, "w", encoding="utf-8") as f:
                    f.write(baseline.html_content)
            else:
                # Return standard clean placeholder
                return """<!DOCTYPE html>
<html>
<head>
    <meta charset="UTF-8">
    <title>Mock Target</title>
    <style>
        body { background: #050505; color: #fff; font-family: sans-serif; text-align: center; padding: 100px; }
        .box { border: 1px solid #222; background: #0a0a0a; padding: 40px; display: inline-block; border-radius: 10px; }
        h1 { color: #FF8A00; }
    </style>
</head>
<body>
    <div class="box">
        <h1>Secure Corporate Portal</h1>
        <p>This page represents a local website monitored by WebSentinel.</p>
        <p>Status: Active and Secure</p>
    </div>
</body>
</html>"""
        finally:
            db.close()
            
    with open(path, "r", encoding="utf-8") as f:
        content = f.read()
    return content

# ================= PAGE ROUTES =================

@app.route('/')
def index_page():
    return render_template('index.html')

@app.route('/dashboard')
def dashboard_page():
    return render_template('dashboard.html')

@app.route('/sites/<int:site_id>')
def site_detail_page(site_id):
    return render_template('site_detail.html', site_id=site_id)

@app.route('/add')
def add_site_page():
    return render_template('add_site.html')

@app.route('/log')
def audit_log_page():
    return render_template('audit_log.html')

# ================= API JSON ENDPOINTS =================

@app.route('/api/sites', methods=['POST'])
def register_site():
    """
    Registers a new site, captures its baseline HTML and screenshot, and adds it to scheduler.
    Works with any real-world URL including JS-heavy SPAs (Paytm, Flipkart, etc.).
    """
    data = request.json or {}
    url = data.get('url', '').strip()
    label = data.get('label', '').strip()
    scan_interval = data.get('scan_interval', 60)
    threshold = data.get('threshold', 30.0)  # Input is usually in % (e.g. 30%)
    
    # Store threshold as float (e.g. 0.30 representing 30%)
    threshold_float = float(threshold) / 100.0 if float(threshold) > 1.0 else float(threshold)

    if not label:
        return jsonify({"success": False, "data": None, "error": "Site label is required"}), 400

    # --- Normalize URL: auto-prepend https:// if missing ---
    if url and url.lower() not in ('mock',) and 'mock_site' not in url.lower():
        if not url.startswith('http://') and not url.startswith('https://'):
            url = 'https://' + url

    db = SessionLocal()
    try:
        # Create site record (if mock, url starts as placeholder)
        is_mock = not url or url.lower() == 'mock' or 'mock_site' in url.lower()
        
        site = Site(
            url=url if not is_mock else "http://127.0.0.1:5000/mock_site/placeholder",
            label=label,
            scan_interval=int(scan_interval),
            threshold=threshold_float,
            email=None,
            status='scanning'  # Set scanning initially while baseline is generated
        )
        db.add(site)
        db.commit()

        # Generate mock site URL and content if requested
        if is_mock:
            site.url = f"http://127.0.0.1:5000/mock_site/{site.id}"
            db.commit()
            
            # Default HTML for local mock site
            baseline_html = f"""<!DOCTYPE html>
<html>
<head>
    <meta charset="UTF-8">
    <title>{label} - Secure Area</title>
    <style>
        body {{
            background-color: #050505;
            color: #ffffff;
            font-family: 'Segoe UI', Tahoma, Geneva, Verdana, sans-serif;
            text-align: center;
            padding: 80px 20px;
            margin: 0;
        }}
        .wrapper {{
            max-width: 600px;
            margin: 0 auto;
            background: rgba(255, 255, 255, 0.02);
            border: 1px solid rgba(255, 255, 255, 0.05);
            border-radius: 16px;
            padding: 45px;
            box-shadow: 0 4px 30px rgba(0, 0, 0, 0.7);
        }}
        h1 {{
            color: #FF8A00;
            font-size: 36px;
            margin-top: 0;
            margin-bottom: 15px;
            font-weight: 800;
        }}
        p {{
            color: #CFCFCF;
            font-size: 16px;
            line-height: 1.6;
            margin-bottom: 25px;
        }}
        .badge-secure {{
            display: inline-block;
            background: rgba(14, 159, 110, 0.12);
            color: #0E9F6E;
            border: 1px solid rgba(14, 159, 110, 0.3);
            padding: 6px 18px;
            border-radius: 999px;
            font-size: 12px;
            font-weight: bold;
            text-transform: uppercase;
            letter-spacing: 0.05em;
        }}
    </style>
</head>
<body>
    <div class="wrapper">
        <h1>{label}</h1>
        <p>This is a local security demonstrator site. WebSentinel is actively monitoring its integrity and visual layout.</p>
        <div class="badge-secure">System Integrity Verified</div>
    </div>
</body>
</html>"""
            os.makedirs('screenshots', exist_ok=True)
            with open(f"screenshots/live_site_{site.id}.html", "w", encoding="utf-8") as f:
                f.write(baseline_html)
                
            # Perform playwright screenshot on the local file
            baseline_screenshot_path = f"screenshots/baseline_{site.id}.png"
            file_abs_path = os.path.abspath(f"screenshots/live_site_{site.id}.html")
            ok = screenshot_sync(f"file:///{file_abs_path}", baseline_screenshot_path)
            
            if not ok or not os.path.exists(baseline_screenshot_path):
                db.delete(site)
                db.commit()
                return jsonify({"success": False, "data": None, "error": "Playwright failed to capture local baseline screenshot"}), 500
        else:
            # --- External website registration ---
            # Step 1: Use Playwright to get fully-rendered HTML.
            # This works for SPAs (React/Angular/Next.js) and JS-heavy sites
            # like Paytm, Flipkart, etc. that return almost nothing from requests.get().
            logger.info(f"Fetching baseline HTML via Playwright for: {site.url}")
            baseline_html = get_page_html_sync(site.url)

            # If Playwright returns empty, try a lightweight requests fallback
            if not baseline_html:
                logger.warning(f"Playwright HTML fetch returned empty for {site.url}. Trying requests fallback.")
                try:
                    real_browser_ua = (
                        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
                        "AppleWebKit/537.36 (KHTML, like Gecko) "
                        "Chrome/125.0.0.0 Safari/537.36"
                    )
                    headers = {
                        'User-Agent': real_browser_ua,
                        'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8',
                        'Accept-Language': 'en-US,en;q=0.9',
                    }
                    response = requests.get(
                        site.url, headers=headers,
                        timeout=20,
                        allow_redirects=True  # Follow 301/302 redirects automatically
                    )
                    # Accept any successful response (2xx) or even some 3xx
                    if response.status_code < 400:
                        baseline_html = response.text
                    else:
                        logger.warning(f"requests fallback returned HTTP {response.status_code} for {site.url}")
                        baseline_html = f"<!-- WebSentinel: HTTP {response.status_code} -->"
                except Exception as req_err:
                    logger.warning(f"requests fallback also failed for {site.url}: {req_err}")
                    baseline_html = f"<!-- WebSentinel: Could not fetch {site.url} -->"

            # Step 2: Playwright screenshot
            baseline_screenshot_path = f"screenshots/baseline_{site.id}.png"
            ok = screenshot_sync(site.url, baseline_screenshot_path)
            if not ok or not os.path.exists(baseline_screenshot_path):
                # Screenshot failed - still allow registration but log a warning.
                # The site will be monitored using HTML-only diff until screenshot succeeds.
                logger.warning(f"Playwright screenshot failed for {site.url}. Registering with HTML-only baseline.")
                baseline_screenshot_path = ""  # Will be handled as missing in diff engine

        # Save baseline to DB
        content_hash = hashlib.sha256(baseline_html.encode('utf-8')).hexdigest()
        baseline = Baseline(
            site_id=site.id,
            html_content=baseline_html,
            screenshot_path=baseline_screenshot_path,
            content_hash=content_hash,
            captured_at=datetime.datetime.utcnow()
        )
        db.add(baseline)
        
        # Reset site status to safe after successful baseline setup
        site.status = 'safe'
        db.commit()

        # Log AuditEvent — site registered
        db.add(AuditEvent(
            site_id=site.id,
            event_type='register',
            message=f"Site '{label}' registered for monitoring. URL: {site.url}. Interval: {scan_interval}s, Threshold: {threshold}%.",
            created_at=datetime.datetime.utcnow()
        ))
        # Log AuditEvent — baseline captured
        db.add(AuditEvent(
            site_id=site.id,
            event_type='baseline',
            message=f"Baseline captured for '{label}'. HTML hash: {content_hash[:12]}... Screenshot: {'OK' if baseline_screenshot_path else 'Failed'}.",
            created_at=datetime.datetime.utcnow()
        ))
        db.commit()

        # Add scanning job to scheduler
        add_site_job(site.id, site.scan_interval)

        return jsonify({"success": True, "data": site.to_dict(), "error": None}), 201

    except Exception as e:
        db.rollback()
        logger.error(f"Error registering site: {e}", exc_info=True)
        return jsonify({"success": False, "data": None, "error": str(e)}), 500
    finally:
        db.close()

@app.route('/api/sites', methods=['GET'])
def list_sites():
    """
    Lists all monitored sites with their latest scan logs.
    """
    db = SessionLocal()
    try:
        sites = db.query(Site).all()
        sites_data = []
        active_alerts = 0
        for site in sites:
            site_dict = site.to_dict()
            # Fetch latest scan log
            latest_log = db.query(ScanLog).filter(ScanLog.site_id == site.id).order_by(desc(ScanLog.scanned_at)).first()
            site_dict["latest_scan"] = latest_log.to_dict() if latest_log else None
            sites_data.append(site_dict)
            if site.status == 'alert':
                active_alerts += 1
                
        # Calculate scans today (in UTC date)
        today_start = datetime.datetime.utcnow().replace(hour=0, minute=0, second=0, microsecond=0)
        scans_today = db.query(ScanLog).filter(ScanLog.scanned_at >= today_start).count()
        resolved_incidents = db.query(Incident).filter(Incident.is_resolved == True).count()
        
        data = {
            "sites": sites_data,
            "summary": {
                "total_sites": len(sites),
                "active_alerts": active_alerts,
                "scans_today": scans_today,
                "resolved_incidents": resolved_incidents
            }
        }
        return jsonify({"success": True, "data": data, "error": None})
    except Exception as e:
        return jsonify({"success": False, "data": None, "error": str(e)}), 500
    finally:
        db.close()

@app.route('/api/sites/<int:site_id>', methods=['GET'])
def get_site(site_id):
    """
    Retrieves details of a single monitored site.
    """
    db = SessionLocal()
    try:
        site = db.query(Site).filter(Site.id == site_id).first()
        if not site:
            return jsonify({"success": False, "data": None, "error": "Site not found"}), 404
            
        site_dict = site.to_dict()
        baseline = db.query(Baseline).filter(Baseline.site_id == site_id).first()
        site_dict["baseline"] = {
            "captured_at": baseline.captured_at.isoformat() if baseline else None,
            "screenshot_path": f"/screenshots/baseline_{site_id}.png" if baseline else None
        }
        return jsonify({"success": True, "data": site_dict, "error": None})
    except Exception as e:
        return jsonify({"success": False, "data": None, "error": str(e)}), 500
    finally:
        db.close()

@app.route('/api/sites/<int:site_id>', methods=['DELETE'])
def delete_site(site_id):
    """
    Removes a site, deletes associated scan jobs, and cleans up local site files.
    """
    db = SessionLocal()
    try:
        site = db.query(Site).filter(Site.id == site_id).first()
        if not site:
            return jsonify({"success": False, "data": None, "error": "Site not found"}), 404
            
        # Stop background scan jobs
        remove_site_job(site_id)
        
        # Clean up files from screenshots directory
        for filename in [f"baseline_{site_id}.png", f"live_{site_id}.png", f"live_{site_id}.html", f"live_site_{site_id}.html", f"simulated_defaced_{site_id}.html"]:
            filepath = os.path.join("screenshots", filename)
            if os.path.exists(filepath):
                try:
                    os.remove(filepath)
                except Exception as ex:
                    logger.warning(f"Could not delete file {filepath}: {ex}")

        db.delete(site)
        db.commit()
        return jsonify({"success": True, "data": "Site deleted successfully", "error": None})
    except Exception as e:
        db.rollback()
        return jsonify({"success": False, "data": None, "error": str(e)}), 500
    finally:
        db.close()

@app.route('/api/sites/<int:site_id>/update', methods=['POST'])
def update_site(site_id):
    """
    Updates the settings (label, scan_interval, threshold) of a monitored site.
    """
    data = request.json or {}
    label = data.get('label', '').strip()
    scan_interval = data.get('scan_interval')
    threshold = data.get('threshold')
    
    db = SessionLocal()
    try:
        site = db.query(Site).filter(Site.id == site_id).first()
        if not site:
            return jsonify({"success": False, "data": None, "error": "Site not found"}), 404
            
        if label:
            site.label = label
        if scan_interval is not None:
            site.scan_interval = int(scan_interval)
            # Update the scheduler background job with new interval
            add_site_job(site.id, site.scan_interval)
        if threshold is not None:
            threshold_float = float(threshold)
            site.threshold = threshold_float / 100.0 if threshold_float > 1.0 else threshold_float
            
        db.commit()
        return jsonify({"success": True, "data": site.to_dict(), "error": None})
    except Exception as e:
        db.rollback()
        return jsonify({"success": False, "data": None, "error": str(e)}), 500
    finally:
        db.close()

@app.route('/api/sites/<int:site_id>/scan', methods=['POST'])
def trigger_scan(site_id):
    """
    Triggers an immediate scan for a site and returns the scan result.
    """
    db = SessionLocal()
    try:
        site = db.query(Site).filter(Site.id == site_id).first()
        if not site:
            return jsonify({"success": False, "data": None, "error": "Site not found"}), 404
            
        # Run scan_site synchronously for immediate reporting
        scan_site(site_id)
        
        # Refresh models
        db.refresh(site)
        latest_log = db.query(ScanLog).filter(ScanLog.site_id == site_id).order_by(desc(ScanLog.scanned_at)).first()

        # Log AuditEvent — manual scan triggered
        db.add(AuditEvent(
            site_id=site_id,
            event_type='scan',
            message=f"Manual scan triggered for '{site.label}'. Result: {latest_log.status.upper() if latest_log else 'N/A'}, Tamper: {latest_log.tamper_score if latest_log else 'N/A'}%.",
            created_at=datetime.datetime.utcnow()
        ))
        db.commit()
        
        data = {
            "site": site.to_dict(),
            "latest_log": latest_log.to_dict() if latest_log else None
        }
        return jsonify({"success": True, "data": data, "error": None})
    except Exception as e:
        return jsonify({"success": False, "data": None, "error": str(e)}), 500
    finally:
        db.close()

@app.route('/api/sites/<int:site_id>/restore', methods=['POST'])
def restore_site(site_id):
    """
    Restores the mock site's live HTML from the baseline database, deletes simulated defacement files,
    clears open incidents, and sets the status to 'restored'.
    """
    db = SessionLocal()
    try:
        site = db.query(Site).filter(Site.id == site_id).first()
        if not site:
            return jsonify({"success": False, "data": None, "error": "Site not found"}), 404
            
        baseline = db.query(Baseline).filter(Baseline.site_id == site_id).first()
        if not baseline:
            return jsonify({"success": False, "data": None, "error": "Baseline HTML not found"}), 404

        # 1. Revert HTML back to the mock live website file
        mock_site_file = f"screenshots/live_site_{site_id}.html"
        with open(mock_site_file, "w", encoding="utf-8") as f:
            f.write(baseline.html_content)

        # 2. Delete the simulated defacement file if it exists
        simulated_file = f"screenshots/simulated_defaced_{site_id}.html"
        if os.path.exists(simulated_file):
            try:
                os.remove(simulated_file)
            except Exception:
                pass

        # 3. Resolve any active incidents
        active_incidents = db.query(Incident).filter(
            Incident.site_id == site_id,
            Incident.is_resolved == False
        ).all()
        
        for inc in active_incidents:
            inc.is_resolved = True
            inc.resolved_at = datetime.datetime.utcnow()
            inc.action_taken = "Defacement recovered and baseline restored via WebSentinel Admin Panel."

        site.status = 'restored'

        # 4. Log AuditEvent — restore action
        db.add(AuditEvent(
            site_id=site_id,
            event_type='restore',
            message=(
                f"Site '{site.label}' restored to baseline. "
                f"{len(active_incidents)} active incident(s) resolved. "
                f"Baseline hash: {baseline.content_hash[:12]}..."
            ),
            created_at=datetime.datetime.utcnow()
        ))
        db.commit()
        
        return jsonify({"success": True, "data": site.to_dict(), "error": None})
    except Exception as e:
        db.rollback()
        return jsonify({"success": False, "data": None, "error": str(e)}), 500
    finally:
        db.close()

@app.route('/api/sites/<int:site_id>/diff', methods=['GET'])
def get_diff(site_id):
    """
    Returns diff data containing baseline & live screenshot paths, latest scan statistics, and HTML diff codes.
    """
    db = SessionLocal()
    try:
        site = db.query(Site).filter(Site.id == site_id).first()
        if not site:
            return jsonify({"success": False, "data": None, "error": "Site not found"}), 404

        baseline = db.query(Baseline).filter(Baseline.site_id == site_id).first()
        latest_log = db.query(ScanLog).filter(ScanLog.site_id == site_id).order_by(desc(ScanLog.scanned_at)).first()

        # Read live html from file
        live_html_path = f"screenshots/live_{site_id}.html"
        live_html = ""
        if os.path.exists(live_html_path):
            with open(live_html_path, "r", encoding="utf-8") as f:
                live_html = f.read()
                
        # Read baseline html
        baseline_html = baseline.html_content if baseline else ""

        # Compute line-by-line diff opcodes
        baseline_lines = baseline_html.splitlines()
        live_lines = live_html.splitlines()
        matcher = difflib_matcher = diff.difflib.SequenceMatcher(None, baseline_lines, live_lines)
        opcodes = matcher.get_opcodes()

        # Screenshots URLs
        baseline_screenshot = f"/screenshots/baseline_{site_id}.png" if baseline else None
        live_screenshot_path = f"screenshots/live_{site_id}.png"
        live_screenshot = f"/screenshots/live_{site_id}.png" if os.path.exists(live_screenshot_path) else None

        data = {
            "site": site.to_dict(),
            "latest_log": latest_log.to_dict() if latest_log else None,
            "baseline_screenshot": baseline_screenshot,
            "live_screenshot": live_screenshot,
            "baseline_html": baseline_html,
            "live_html": live_html,
            "opcodes": opcodes
        }
        return jsonify({"success": True, "data": data, "error": None})
    except Exception as e:
        return jsonify({"success": False, "data": None, "error": str(e)}), 500
    finally:
        db.close()

@app.route('/api/sites/<int:site_id>/log', methods=['GET'])
def get_site_incidents(site_id):
    """
    Returns incident history for a specific site.
    """
    db = SessionLocal()
    try:
        incidents = db.query(Incident).filter(Incident.site_id == site_id).order_by(desc(Incident.detected_at)).all()
        data = [inc.to_dict() for inc in incidents]
        return jsonify({"success": True, "data": data, "error": None})
    except Exception as e:
        return jsonify({"success": False, "data": None, "error": str(e)}), 500
    finally:
        db.close()


@app.route('/api/incidents/<int:incident_id>', methods=['DELETE'])
def delete_incident(incident_id):
    """
    Permanently deletes a single incident record by ID.
    Logs the deletion to the audit trail.
    """
    db = SessionLocal()
    try:
        incident = db.query(Incident).filter(Incident.id == incident_id).first()
        if not incident:
            return jsonify({"success": False, "data": None, "error": "Incident not found"}), 404

        site_label = incident.site.label if incident.site else f"Site #{incident.site_id}"
        site_id    = incident.site_id
        score      = incident.tamper_score

        db.delete(incident)

        # Log to audit trail
        db.add(AuditEvent(
            site_id=site_id,
            event_type='delete',
            message=(
                f"Incident #{incident_id} deleted for '{site_label}'. "
                f"Tamper score was: {score}%."
            ),
            created_at=datetime.datetime.utcnow()
        ))
        db.commit()
        return jsonify({"success": True, "data": f"Incident #{incident_id} deleted.", "error": None})
    except Exception as e:
        db.rollback()
        return jsonify({"success": False, "data": None, "error": str(e)}), 500
    finally:
        db.close()


@app.route('/api/incidents/bulk-delete', methods=['POST'])
def bulk_delete_incidents():
    """
    Bulk-deletes incidents by IDs (JSON body: {"ids": [1, 2, 3]}).
    Also supports deleting ALL resolved incidents with {"scope": "resolved"}.
    Logs the bulk deletion to the audit trail.
    """
    data = request.json or {}
    scope = data.get('scope')
    ids   = data.get('ids', [])

    db = SessionLocal()
    try:
        if scope == 'resolved':
            incidents = db.query(Incident).filter(Incident.is_resolved == True).all()
        elif ids:
            incidents = db.query(Incident).filter(Incident.id.in_(ids)).all()
        else:
            return jsonify({"success": False, "data": None, "error": "Provide 'ids' list or 'scope': 'resolved'"}), 400

        count = len(incidents)
        affected_sites = set()
        for inc in incidents:
            affected_sites.add((inc.site_id, inc.site.label if inc.site else f"Site #{inc.site_id}"))
            db.delete(inc)

        # Log one audit event per affected site
        for (sid, slabel) in affected_sites:
            db.add(AuditEvent(
                site_id=sid,
                event_type='delete',
                message=f"Bulk incident deletion for '{slabel}': {count} incident(s) removed.",
                created_at=datetime.datetime.utcnow()
            ))

        db.commit()
        return jsonify({"success": True, "data": f"{count} incident(s) deleted.", "error": None})
    except Exception as e:
        db.rollback()
        return jsonify({"success": False, "data": None, "error": str(e)}), 500
    finally:
        db.close()


@app.route('/api/audit', methods=['GET'])
def get_audit_log():
    """
    Returns all incidents across all sites. Supports filter by active/resolved, pagination, and PDF export.
    """

    db = SessionLocal()
    try:
        status_filter = request.args.get('status', 'all').lower()
        page = int(request.args.get('page', 1))
        limit = int(request.args.get('limit', 50))

        query = db.query(Incident).join(Site)
        if status_filter == 'active':
            query = query.filter(Incident.is_resolved == False)
        elif status_filter == 'resolved':
            query = query.filter(Incident.is_resolved == True)

        # Handle PDF Export
        if request.args.get('export') == 'pdf':
            incidents = query.order_by(desc(Incident.detected_at)).all()
            if REPORTLAB_AVAILABLE:
                buffer = io.BytesIO()
                p = canvas.Canvas(buffer, pagesize=letter)
                width, height = letter
                
                p.setFont("Helvetica-Bold", 16)
                p.drawString(50, height - 50, "WebSentinel — Security Incident Audit Log")
                p.setFont("Helvetica", 9)
                p.drawString(50, height - 68, f"Generated At: {datetime.datetime.utcnow().strftime('%Y-%m-%d %H:%M:%S UTC')}")
                p.drawString(50, height - 80, f"Total incidents: {len(incidents)}")
                
                # Draw table headers
                p.line(50, height - 92, width - 50, height - 92)
                p.setFont("Helvetica-Bold", 9)
                p.drawString(50, height - 105, "ID")
                p.drawString(80, height - 105, "Site Name")
                p.drawString(220, height - 105, "Detected Time")
                p.drawString(330, height - 105, "Resolved Time")
                p.drawString(440, height - 105, "Score")
                p.drawString(480, height - 105, "Status")
                p.line(50, height - 112, width - 50, height - 112)
                
                p.setFont("Helvetica", 8)
                y = height - 130
                for inc in incidents:
                    if y < 50:
                        p.showPage()
                        p.setFont("Helvetica-Bold", 10)
                        p.drawString(50, height - 50, "WebSentinel — Incident Audit Log (Continued)")
                        p.line(50, height - 60, width - 50, height - 60)
                        y = height - 80
                        p.setFont("Helvetica", 8)
                        
                    p.drawString(50, y, str(inc.id))
                    p.drawString(80, y, inc.site.label[:25])
                    p.drawString(220, y, inc.detected_at.strftime('%Y-%m-%d %H:%M UTC'))
                    resolved_str = inc.resolved_at.strftime('%Y-%m-%d %H:%M UTC') if inc.resolved_at else "Active Alert"
                    p.drawString(330, y, resolved_str)
                    p.drawString(440, y, f"{inc.tamper_score}%")
                    p.drawString(480, y, "RESOLVED" if inc.is_resolved else "ACTIVE")
                    y -= 18
                    
                p.save()
                buffer.seek(0)
                
                response = make_response(buffer.getvalue())
                response.headers['Content-Type'] = 'application/pdf'
                response.headers['Content-Disposition'] = 'attachment; filename=websentinel_audit_log.pdf'
                return response
            else:
                # Fallback CSV/HTML if reportlab is not installed
                html_out = "<h1>WebSentinel Incident Audit Log</h1><table border='1'><tr><th>ID</th><th>Site</th><th>Detected At</th><th>Resolved At</th><th>Tamper Score</th><th>Status</th></tr>"
                for inc in incidents:
                    resolved_str = inc.resolved_at.strftime('%Y-%m-%d %H:%M UTC') if inc.resolved_at else "Active"
                    html_out += f"<tr><td>{inc.id}</td><td>{inc.site.label}</td><td>{inc.detected_at}</td><td>{resolved_str}</td><td>{inc.tamper_score}%</td><td>{'Resolved' if inc.is_resolved else 'Active'}</td></tr>"
                html_out += "</table>"
                response = make_response(html_out)
                response.headers['Content-Type'] = 'text/html'
                response.headers['Content-Disposition'] = 'attachment; filename=websentinel_audit_log.html'
                return response

        # Standard paginated JSON response
        total = query.count()
        incidents = query.order_by(desc(Incident.detected_at)).offset((page - 1) * limit).limit(limit).all()
        
        inc_list = []
        for inc in incidents:
            d = inc.to_dict()
            d["site_label"] = inc.site.label
            d["site_url"] = inc.site.url
            d["site_status"] = inc.site.status
            inc_list.append(d)
            
        data = {
            "incidents": inc_list,
            "total": total,
            "page": page,
            "limit": limit,
            "pages": (total + limit - 1) // limit
        }
        return jsonify({"success": True, "data": data, "error": None})
    except Exception as e:
        return jsonify({"success": False, "data": None, "error": str(e)}), 500
    finally:
        db.close()


@app.route('/api/scan-logs', methods=['GET'])
def get_scan_logs():
    """
    Returns paginated ScanLog entries across all sites.
    Supports optional ?site_id=X filter and pagination.
    """
    db = SessionLocal()
    try:
        site_id_filter = request.args.get('site_id')
        page = int(request.args.get('page', 1))
        limit = int(request.args.get('limit', 50))

        query = db.query(ScanLog).join(Site)
        if site_id_filter:
            query = query.filter(ScanLog.site_id == int(site_id_filter))

        total = query.count()
        logs = query.order_by(desc(ScanLog.scanned_at)).offset((page - 1) * limit).limit(limit).all()

        log_list = []
        for log in logs:
            d = log.to_dict()
            d["site_label"] = log.site.label
            d["site_url"] = log.site.url
            log_list.append(d)

        data = {
            "logs": log_list,
            "total": total,
            "page": page,
            "limit": limit,
            "pages": (total + limit - 1) // limit
        }
        return jsonify({"success": True, "data": data, "error": None})
    except Exception as e:
        return jsonify({"success": False, "data": None, "error": str(e)}), 500
    finally:
        db.close()


@app.route('/api/audit-events', methods=['GET'])
def get_audit_events():
    """
    Returns paginated AuditEvent entries (system-level actions).
    Supports optional ?event_type=X, ?site_id=X filters, and pagination.
    """
    db = SessionLocal()
    try:
        event_type_filter = request.args.get('event_type', 'all').lower()
        site_id_filter = request.args.get('site_id')
        page = int(request.args.get('page', 1))
        limit = int(request.args.get('limit', 50))

        query = db.query(AuditEvent).join(Site)
        if event_type_filter and event_type_filter != 'all':
            query = query.filter(AuditEvent.event_type == event_type_filter)
        if site_id_filter:
            query = query.filter(AuditEvent.site_id == int(site_id_filter))

        total = query.count()
        events = query.order_by(desc(AuditEvent.created_at)).offset((page - 1) * limit).limit(limit).all()

        data = {
            "events": [e.to_dict() for e in events],
            "total": total,
            "page": page,
            "limit": limit,
            "pages": (total + limit - 1) // limit
        }
        return jsonify({"success": True, "data": data, "error": None})
    except Exception as e:
        return jsonify({"success": False, "data": None, "error": str(e)}), 500
    finally:
        db.close()

@app.route('/api/scan-logs/clear', methods=['DELETE'])
def clear_scan_logs():
    """Deletes all ScanLog entries from the database."""
    db = SessionLocal()
    try:
        count = db.query(ScanLog).delete()
        db.commit()
        return jsonify({"success": True, "data": {"deleted": count}, "error": None})
    except Exception as e:
        db.rollback()
        return jsonify({"success": False, "data": None, "error": str(e)}), 500
    finally:
        db.close()


@app.route('/api/audit-events/clear', methods=['DELETE'])
def clear_audit_events():
    """Deletes all AuditEvent entries from the database."""
    db = SessionLocal()
    try:
        count = db.query(AuditEvent).delete()
        db.commit()
        return jsonify({"success": True, "data": {"deleted": count}, "error": None})
    except Exception as e:
        db.rollback()
        return jsonify({"success": False, "data": None, "error": str(e)}), 500
    finally:
        db.close()


# ================= APP STARTUP =================

if __name__ == '__main__':
    # Initialize the SQLite tables
    init_db()
    
    # Ensure screens folder exists
    os.makedirs('screenshots', exist_ok=True)
    
    # Start the scanning scheduler background thread
    start_scheduler(app)
    
    # Run the server on localhost port 5000
    app.run(host='0.0.0.0', port=5000, debug=True)
