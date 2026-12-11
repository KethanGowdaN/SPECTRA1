import hashlib,json
from sqlalchemy import select
from sqlalchemy.orm import Session
from .models import AuditEvent
def record(db:Session,actor,action,obj,details=None):
    last=db.scalar(select(AuditEvent).order_by(AuditEvent.id.desc()).limit(1))
    prev=last.event_hash if last else "0"*64
    payload=json.dumps({"actor":actor.id if actor else None,"action":action,"object":obj,"details":details or {},"previous":prev},sort_keys=True,separators=(",",":"))
    digest=hashlib.sha256(payload.encode()).hexdigest()
    db.add(AuditEvent(actor_id=actor.id if actor else None,action=action,object_id=obj,details=json.dumps(details or {}),previous_hash=prev,event_hash=digest))
