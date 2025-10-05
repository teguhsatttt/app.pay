
from datetime import datetime, timedelta
from .uniq import next_code

def clamp(m: int) -> int:
    try:
        m = int(m)
    except Exception:
        m = 1
    return max(1, min(12, m))

def price_total(price_per_month: int, months: int) -> int:
    return int(price_per_month) * clamp(months)

def amount_with_unique(price_per_month: int, months: int) -> int:
    return price_total(price_per_month, months) + next_code()

def estimate_end_date(months: int):
    return (datetime.utcnow() + timedelta(days=30*clamp(months))).strftime("%a, %d %b %Y")
