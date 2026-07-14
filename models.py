from datetime import datetime
from sqlalchemy import Column, Integer, String, Float, Text, DateTime, ForeignKey, Boolean
from sqlalchemy.orm import relationship
from database import Base

class Site(Base):
    __tablename__ = 'sites'
    
    id = Column(Integer, primary_key=True, index=True)
    url = Column(String(500), nullable=False)
    label = Column(String(200), nullable=False)
    scan_interval = Column(Integer, default=60)
    threshold = Column(Float, default=0.30)
    status = Column(String(50), default='safe')  # safe, alert, scanning, restored
    email = Column(String(200), nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)

    # Relationships
    baseline = relationship("Baseline", back_populates="site", uselist=False, cascade="all, delete-orphan")
    scan_logs = relationship("ScanLog", back_populates="site", cascade="all, delete-orphan")
    incidents = relationship("Incident", back_populates="site", cascade="all, delete-orphan")
    audit_events = relationship("AuditEvent", back_populates="site", cascade="all, delete-orphan")

    def to_dict(self):
        return {
            "id": self.id,
            "url": self.url,
            "label": self.label,
            "scan_interval": self.scan_interval,
            "threshold": self.threshold,
            "status": self.status,
            "email": self.email,
            "created_at": self.created_at.isoformat() if self.created_at else None
        }

class Baseline(Base):
    __tablename__ = 'baselines'
    
    id = Column(Integer, primary_key=True, index=True)
    site_id = Column(Integer, ForeignKey('sites.id', ondelete="CASCADE"), nullable=False)
    html_content = Column(Text, nullable=False)
    screenshot_path = Column(String(500), nullable=False)
    content_hash = Column(String(200), nullable=False)
    captured_at = Column(DateTime, default=datetime.utcnow)

    site = relationship("Site", back_populates="baseline")

class ScanLog(Base):
    __tablename__ = 'scan_logs'
    
    id = Column(Integer, primary_key=True, index=True)
    site_id = Column(Integer, ForeignKey('sites.id', ondelete="CASCADE"), nullable=False)
    scanned_at = Column(DateTime, default=datetime.utcnow)
    tamper_score = Column(Float, nullable=False)
    html_score = Column(Float, nullable=False)
    image_score = Column(Float, nullable=False)
    status = Column(String(50), nullable=False)

    site = relationship("Site", back_populates="scan_logs")

    def to_dict(self):
        return {
            "id": self.id,
            "site_id": self.site_id,
            "scanned_at": self.scanned_at.isoformat() if self.scanned_at else None,
            "tamper_score": self.tamper_score,
            "html_score": self.html_score,
            "image_score": self.image_score,
            "status": self.status
        }

class Incident(Base):
    __tablename__ = 'incidents'
    
    id = Column(Integer, primary_key=True, index=True)
    site_id = Column(Integer, ForeignKey('sites.id', ondelete="CASCADE"), nullable=False)
    detected_at = Column(DateTime, default=datetime.utcnow)
    resolved_at = Column(DateTime, nullable=True)
    tamper_score = Column(Float, nullable=False)
    action_taken = Column(String(200), nullable=True)
    is_resolved = Column(Boolean, default=False)

    site = relationship("Site", back_populates="incidents")

    def to_dict(self):
        return {
            "id": self.id,
            "site_id": self.site_id,
            "site_label": self.site.label if self.site else None,
            "detected_at": self.detected_at.isoformat() if self.detected_at else None,
            "resolved_at": self.resolved_at.isoformat() if self.resolved_at else None,
            "tamper_score": self.tamper_score,
            "action_taken": self.action_taken,
            "is_resolved": self.is_resolved
        }


# ──────────────────────────────────────────────────────────────────────────────
# AuditEvent — system-level event log for every significant WebSentinel action.
# event_type values: 'register' | 'baseline' | 'scan' | 'alert' | 'restore' | 'delete'
# ──────────────────────────────────────────────────────────────────────────────
class AuditEvent(Base):
    __tablename__ = 'audit_events'

    id = Column(Integer, primary_key=True, index=True)
    site_id = Column(Integer, ForeignKey('sites.id', ondelete="CASCADE"), nullable=False)
    event_type = Column(String(50), nullable=False)   # register | baseline | scan | alert | restore | delete
    message = Column(String(500), nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow)

    site = relationship("Site", back_populates="audit_events")

    def to_dict(self):
        return {
            "id": self.id,
            "site_id": self.site_id,
            "site_label": self.site.label if self.site else None,
            "event_type": self.event_type,
            "message": self.message,
            "created_at": self.created_at.isoformat() if self.created_at else None
        }

