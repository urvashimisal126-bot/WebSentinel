import datetime
import os
import requests
import logging
from database import SessionLocal
from models import Site, Baseline, ScanLog, Incident, AuditEvent
import diff
from screenshotter import screenshot_sync, get_page_html_sync

from apscheduler.schedulers.background import BackgroundScheduler
from apscheduler.executors.pool import ThreadPoolExecutor

# Set up logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Configure thread pool executor for scheduler jobs
executors = {
    'default': ThreadPoolExecutor(max_workers=4)
}
scheduler = BackgroundScheduler(executors=executors)

def scan_site(site_id: int):
    """
    Main job function executed by APScheduler.
    Performs live HTML fetching, takes a screenshot, runs the diff engine,
    updates site status and records scan logs and incidents.
    """
    db = SessionLocal()
    try:
        site = db.query(Site).filter(Site.id == site_id).first()
        if not site:
            logger.error(f"Scan failed: Site with ID {site_id} not found in database.")
            return

        # 1. Update status to 'scanning'
        site.status = 'scanning'
        db.commit()

        # Fetch baseline info
        baseline = db.query(Baseline).filter(Baseline.site_id == site_id).first()
        if not baseline:
            logger.error(f"Scan failed: No baseline registered for site {site_id} ({site.label}).")
            site.status = 'safe'
            db.commit()
            return

        # Check if a local simulated defacement file exists
        simulated_defaced_path = f"screenshots/simulated_defaced_{site_id}.html"
        is_simulated = os.path.exists(simulated_defaced_path)

        # 2. Fetch live HTML
        live_html = ""
        fetch_error = None
        
        if is_simulated:
            logger.info(f"Scan site {site_id}: Local simulated defacement file found. Loading simulated code.")
            try:
                with open(simulated_defaced_path, "r", encoding="utf-8") as f:
                    live_html = f.read()
            except Exception as e:
                fetch_error = str(e)
                live_html = f"ERROR: Failed to read simulated defaced file ({e})"
        else:
            # Use Playwright to get fully-rendered HTML (handles SPAs and JS-heavy sites)
            try:
                live_html = get_page_html_sync(site.url)
                if not live_html:
                    raise ValueError("Playwright returned empty HTML")
            except Exception as e:
                fetch_error = str(e)
                logger.warning(f"Playwright HTML fetch failed for {site.url}: {e}. Trying requests fallback.")
                # Requests fallback with a real browser User-Agent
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
                    response = requests.get(site.url, headers=headers, timeout=20, allow_redirects=True)
                    if response.status_code < 400:
                        live_html = response.text
                        fetch_error = None
                    else:
                        fetch_error = f"HTTP {response.status_code}"
                        live_html = f"ERROR: HTTP {response.status_code}"
                except Exception as req_err:
                    fetch_error = str(req_err)
                    live_html = f"ERROR: Fetch failed ({str(req_err)})"

        # Save live HTML to file for diff rendering
        live_html_path = f"screenshots/live_{site_id}.html"
        try:
            with open(live_html_path, "w", encoding="utf-8") as f:
                f.write(live_html)
        except Exception as e:
            logger.error(f"Failed to write live HTML file: {e}")

        # 3. Capture live screenshot
        live_screenshot_path = f"screenshots/live_{site_id}.png"
        
        # Remove old live screenshot if it exists
        if os.path.exists(live_screenshot_path):
            try:
                os.remove(live_screenshot_path)
            except Exception:
                pass

        if is_simulated:
            file_abs_path = os.path.abspath(simulated_defaced_path)
            screenshot_ok = screenshot_sync(f"file:///{file_abs_path}", live_screenshot_path)
        else:
            screenshot_ok = screenshot_sync(site.url, live_screenshot_path)

        # 4. Run diff engines
        html_score = diff.html_diff(baseline.html_content, live_html)
        
        if not screenshot_ok or not os.path.exists(live_screenshot_path):
            image_score = 1.0
        else:
            image_score = diff.image_diff(baseline.screenshot_path, live_screenshot_path)

        # Combined score (tamper %)
        tamper_percent = diff.combined_score(html_score, image_score)

        # 5. Create ScanLog entry
        log_status = 'safe'
        threshold_percent = site.threshold * 100.0
        
        if tamper_percent > threshold_percent:
            log_status = 'alert'

        scan_log = ScanLog(
            site_id=site_id,
            scanned_at=datetime.datetime.utcnow(),
            tamper_score=tamper_percent,
            html_score=round(html_score * 100, 2),
            image_score=round(image_score * 100, 2),
            status=log_status
        )
        db.add(scan_log)

        # 6. Check thresholds and manage Incidents
        if log_status == 'alert':
            # Only change state and create incident if not already alerted
            site.status = 'alert'
            
            # Check if there is an active unresolved incident
            active_incident = db.query(Incident).filter(
                Incident.site_id == site_id,
                Incident.is_resolved == False
            ).first()
            
            if not active_incident:
                incident = Incident(
                    site_id=site_id,
                    detected_at=datetime.datetime.utcnow(),
                    tamper_score=tamper_percent,
                    is_resolved=False
                )
                db.add(incident)

                # Log AuditEvent — new defacement alert
                db.add(AuditEvent(
                    site_id=site_id,
                    event_type='alert',
                    message=(
                        f"Defacement detected on '{site.label}'. "
                        f"Tamper score: {tamper_percent}% "
                        f"(threshold: {round(site.threshold * 100, 1)}%). "
                        f"HTML score: {round(html_score * 100, 2)}%, "
                        f"Image score: {round(image_score * 100, 2)}%."
                    ),
                    created_at=datetime.datetime.utcnow()
                ))
                db.commit()  # Save incident + audit event to DB
                
        else:
            # If site was in scanning and now safe, reset status to safe (or keep restored status if it is safe)
            if site.status not in ['restored']:
                site.status = 'safe'
            else:
                # If restored and scanning results safe, we can move it back to safe
                site.status = 'safe'

        # Log AuditEvent for every completed scan
        db.add(AuditEvent(
            site_id=site_id,
            event_type='scan',
            message=(
                f"Scheduled scan completed for '{site.label}'. "
                f"Tamper score: {tamper_percent}% — Status: {log_status.upper()}."
            ),
            created_at=datetime.datetime.utcnow()
        ))

        db.commit()
        logger.info(f"Scan complete for {site.label} ({site.url}). Score: {tamper_percent}%, Status: {site.status}")

    except Exception as ex:
        logger.error(f"Error executing scan_site for site {site_id}: {ex}", exc_info=True)
        db.rollback()
    finally:
        db.close()

def add_site_job(site_id: int, interval: int):
    """
    Registers a new scanning interval job in APScheduler.
    """
    job_id = f"scan_site_{site_id}"
    remove_site_job(site_id)
    scheduler.add_job(
        scan_site,
        'interval',
        seconds=interval,
        id=job_id,
        args=[site_id],
        replace_existing=True
    )
    logger.info(f"Scheduled scan job for site {site_id} every {interval} seconds.")

def remove_site_job(site_id: int):
    """
    Removes a scanning job from APScheduler.
    """
    job_id = f"scan_site_{site_id}"
    try:
        if scheduler.get_job(job_id):
            scheduler.remove_job(job_id)
            logger.info(f"Removed scan job for site {site_id}.")
    except Exception as e:
        logger.warning(f"Error removing scan job {job_id}: {e}")

def start_scheduler(app):
    """
    Starts the background scheduler and loads any existing site jobs from DB.
    """
    if not scheduler.running:
        scheduler.start()
        logger.info("BackgroundScheduler started successfully.")
        
        # Load all sites from database to resume scan schedules
        db = SessionLocal()
        try:
            sites = db.query(Site).all()
            for site in sites:
                add_site_job(site.id, site.scan_interval)
        except Exception as e:
            logger.error(f"Error loading initial sites into scheduler: {e}")
        finally:
            db.close()
