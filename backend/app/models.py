from datetime import date, datetime, timezone

from .extensions import db


def utc_now():
    return datetime.now(timezone.utc)


class Request(db.Model):
    __tablename__ = "requests"

    id = db.Column(db.Integer, primary_key=True)
    requester_name = db.Column(db.String(120), nullable=False)
    requester_sector = db.Column(db.String(120), nullable=False)
    target_sector = db.Column(db.String(120), nullable=False, default="Operações")
    category = db.Column(db.String(120), nullable=False)
    title = db.Column(db.String(180), nullable=False, default="Solicitação")
    desired_date = db.Column(db.Date, nullable=False, default=date.today)
    description = db.Column(db.Text, nullable=False)
    impact = db.Column(db.String(20), nullable=True)
    impact_score = db.Column(db.Integer, nullable=False, default=0)
    affected_people = db.Column(db.String(20), nullable=True)
    affected_score = db.Column(db.Integer, nullable=False, default=0)
    urgency = db.Column(db.String(20), nullable=True)
    urgency_score = db.Column(db.Integer, nullable=False, default=0)
    priority_score = db.Column(db.Integer, nullable=False, default=0)
    calculated_priority = db.Column(db.String(20), nullable=False, default="low")
    critical_incident = db.Column(db.Boolean, nullable=False, default=False)
    priority = db.Column(db.String(20), nullable=False, default="medium")
    priority_reviewed = db.Column(db.Boolean, nullable=False, default=False)
    status = db.Column(db.String(40), nullable=False, default="open")
    assignee = db.Column(db.String(120), nullable=True)
    guidance_title = db.Column(db.String(240), nullable=True)
    guidance_body = db.Column(db.Text, nullable=True)
    guidance_source = db.Column(db.String(240), nullable=True)
    created_at = db.Column(db.DateTime(timezone=True), nullable=False, default=utc_now)
    updated_at = db.Column(
        db.DateTime(timezone=True), nullable=False, default=utc_now, onupdate=utc_now
    )

    attachments = db.relationship(
        "Attachment", back_populates="request", cascade="all, delete-orphan"
    )
    events = db.relationship(
        "RequestEvent",
        back_populates="request",
        cascade="all, delete-orphan",
        order_by="RequestEvent.created_at",
    )

    def to_dict(self):
        return {
            "id": self.id,
            "requesterName": self.requester_name,
            "requesterSector": self.requester_sector,
            "targetSector": self.target_sector,
            "category": self.category,
            "title": self.title,
            "desiredDate": self.desired_date.isoformat() if self.desired_date else None,
            "description": self.description,
            "impact": self.impact,
            "impactScore": self.impact_score,
            "affectedPeople": self.affected_people,
            "affectedScore": self.affected_score,
            "urgency": self.urgency,
            "urgencyScore": self.urgency_score,
            "priorityScore": self.priority_score,
            "calculatedPriority": self.calculated_priority,
            "criticalIncident": self.critical_incident,
            "priority": self.priority,
            "priorityReviewed": self.priority_reviewed,
            "status": self.status,
            "assignee": self.assignee,
            "guidance": (
                {
                    "title": self.guidance_title,
                    "body": self.guidance_body,
                    "source": self.guidance_source,
                }
                if self.guidance_title
                else None
            ),
            "attachments": [item.to_dict() for item in self.attachments],
            "history": [item.to_dict() for item in self.events],
            "createdAt": self.created_at.isoformat(),
            "updatedAt": self.updated_at.isoformat(),
        }


class Attachment(db.Model):
    __tablename__ = "attachments"

    id = db.Column(db.Integer, primary_key=True)
    request_id = db.Column(db.Integer, db.ForeignKey("requests.id"), nullable=False)
    original_name = db.Column(db.String(255), nullable=False)
    storage_name = db.Column(db.String(255), nullable=False)
    mime_type = db.Column(db.String(120), nullable=True)
    size = db.Column(db.Integer, nullable=False, default=0)
    created_at = db.Column(db.DateTime(timezone=True), nullable=False, default=utc_now)

    request = db.relationship("Request", back_populates="attachments")

    def to_dict(self):
        return {
            "id": self.id,
            "name": self.original_name,
            "mimeType": self.mime_type,
            "size": self.size,
        }


class RequestEvent(db.Model):
    __tablename__ = "request_events"

    id = db.Column(db.Integer, primary_key=True)
    request_id = db.Column(db.Integer, db.ForeignKey("requests.id"), nullable=False)
    event = db.Column(db.String(240), nullable=False)
    created_at = db.Column(db.DateTime(timezone=True), nullable=False, default=utc_now)

    request = db.relationship("Request", back_populates="events")

    def to_dict(self):
        return {
            "id": self.id,
            "event": self.event,
            "createdAt": self.created_at.isoformat(),
        }

