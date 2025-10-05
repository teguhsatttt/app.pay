
from datetime import datetime
from .files import append_jsonl
AUDIT_PATH = "data/audit.jsonl"
def log(event, **kw):
    rec = {"ts": datetime.utcnow().isoformat()+"Z", "event": event}
    rec.update(kw)
    append_jsonl(AUDIT_PATH, rec)
