import time
import threading
import logging
import traceback
from sqlalchemy.orm import Session
from sqlalchemy import func
from app.core.database import SessionLocal
from app.models.job import Job
from app.models.business import Business
from app.models.client import Client
from app.models.proposal import Proposal
from app.services.analysis_service import analysis_service
from app.services.prompt_service import prompt_service
from app.services.proposal_service import proposal_service
from typing import Optional

logger = logging.getLogger(__name__)

# Task handler registry
task_handlers = {}

def register_handler(name):
    def decorator(func):
        task_handlers[name] = func
        return func
    return decorator

@register_handler("run_audit")
def handle_run_audit(db: Session, payload: dict) -> dict:
    business_id = payload.get("business_id")
    if not business_id:
        raise ValueError("business_id is required in run_audit payload")
        
    business = db.query(Business).filter(Business.id == business_id).first()
    if not business:
        raise ValueError(f"Business not found: {business_id}")
        
    # Generate audit report
    audit_report = analysis_service.generate_audit_report(db, business)
    
    # Generate structured prompt for Cursor/Antigravity
    dev_prompt = prompt_service.generate_developer_prompt(business, audit_report)
    
    # Save the prompt back into the report
    audit_report.ai_prompt = dev_prompt
    business.status = "audited"
    db.commit()
    
    return {"business_id": business.id, "audit_id": audit_report.id}

@register_handler("generate_proposal")
def handle_generate_proposal(db: Session, payload: dict) -> dict:
    client_id = payload.get("client_id")
    business_id = payload.get("business_id")
    notes = payload.get("notes")
    custom_pricing_total = payload.get("custom_pricing_total")
    
    if not client_id or not business_id:
        raise ValueError("client_id and business_id are required in generate_proposal payload")
        
    client = db.query(Client).filter(Client.id == client_id).first()
    business = db.query(Business).filter(Business.id == business_id).first()
    
    if not client or not business:
        raise ValueError("Client or Business not found")
        
    proposal_data = proposal_service.generate_proposal_content(
        client=client,
        business=business,
        custom_notes=notes
    )
    
    if custom_pricing_total is not None and "pricing" in proposal_data:
        proposal_data["pricing"] = {"total_project_cost": custom_pricing_total}
        
    db_proposal = Proposal(
        client_id=client.id,
        business_id=business.id,
        title=proposal_data.get("title", f"Web Development Proposal for {business.name}"),
        summary=proposal_data.get("summary"),
        website_scope=proposal_data.get("website_scope"),
        timeline=proposal_data.get("timeline"),
        pricing=proposal_data.get("pricing"),
        deliverables=proposal_data.get("deliverables"),
        technology_stack=proposal_data.get("technology_stack"),
        maintenance_plan=proposal_data.get("maintenance_plan"),
        status="draft"
    )
    db.add(db_proposal)
    db.commit()
    db.refresh(db_proposal)
    
    # Compile PDF
    import os
    PDF_DIR = "static/proposals"
    os.makedirs(PDF_DIR, exist_ok=True)
    pdf_filename = f"proposal_{db_proposal.id}.pdf"
    pdf_path = os.path.join(PDF_DIR, pdf_filename)
    proposal_service.create_pdf(db_proposal, pdf_path)
    
    db_proposal.pdf_url = f"/static/proposals/{pdf_filename}"
    client.status = "proposal_sent"
    db.commit()
    
    return {"proposal_id": db_proposal.id, "pdf_url": db_proposal.pdf_url}


class BackgroundWorker:
    def __init__(self):
        self._stop_event = threading.Event()
        self._thread: Optional[threading.Thread] = None
        self.last_cache_cleanup = 0.0

    def start(self):
        if self._thread is not None:
            return
        self._stop_event.clear()
        self._thread = threading.Thread(target=self._run_loop, daemon=True, name="JobWorkerThread")
        self._thread.start()
        logger.info("BackgroundWorker thread started.")

    def stop(self):
        if self._thread is None:
            return
        self._stop_event.set()
        self._thread.join(timeout=5.0)
        self._thread = None
        logger.info("BackgroundWorker thread stopped.")

    def _run_loop(self):
        while not self._stop_event.is_set():
            db = SessionLocal()
            try:
                # Periodic cache cleanup (every 10 minutes)
                if time.time() - self.last_cache_cleanup > 600:
                    from app.services.cache_service import cache_service
                    cache_service.clear_expired(db)
                    self.last_cache_cleanup = time.time()

                # Find the next queued job
                job = db.query(Job).filter(Job.status == "queued").order_by(Job.created_at.asc()).first()
                if job:
                    self._process_job(db, job)
            except Exception as e:
                logger.error(f"Error in background worker main loop: {e}")
            finally:
                db.close()
            
            # Sleep for 1.5 seconds or until stop event is set
            self._stop_event.wait(timeout=1.5)

    def _process_job(self, db: Session, job: Job):
        logger.info(f"Processing job {job.id} (task: {job.task_name})")
        job.status = "running"
        job.updated_at = func.now()
        db.commit()
        db.refresh(job)

        handler = task_handlers.get(job.task_name)
        if not handler:
            job.status = "failed"
            job.error = f"No handler registered for task: {job.task_name}"
            db.commit()
            return

        try:
            result = handler(db, job.payload or {})
            job.status = "completed"
            job.result = result
            logger.info(f"Job {job.id} completed successfully.")
        except Exception as e:
            db.rollback() # Rollback handler's changes if failed
            tb = traceback.format_exc()
            logger.error(f"Job {job.id} failed: {e}\n{tb}")
            
            # Check retries
            job.retries += 1
            if job.retries < job.max_retries:
                job.status = "queued" # Put it back in queue
                logger.info(f"Job {job.id} re-queued for retry {job.retries}/{job.max_retries}")
            else:
                job.status = "failed"
                job.error = f"{str(e)}\n{tb}"
                logger.error(f"Job {job.id} failed permanently after {job.retries} retries.")
        
        job.updated_at = func.now()
        db.commit()

# Singleton worker instance
worker = BackgroundWorker()
