from datetime import date, datetime, time, timedelta, timezone
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError


class Clock:
    def __init__(self, today_override: str | None = None) -> None:
        self._today_override = date.fromisoformat(today_override) if today_override else None

    def now(self) -> datetime:
        if self._today_override is not None:
            return datetime.combine(self._today_override, time(9, 30), tzinfo=timezone.utc)
        return datetime.now(timezone.utc)

    def now_iso(self) -> str:
        return self.now().strftime("%Y-%m-%dT%H:%M:%SZ")

    def today_ist(self) -> date:
        if self._today_override is not None:
            return self._today_override
        try:
            ist = ZoneInfo("Asia/Kolkata")
        except ZoneInfoNotFoundError:
            ist = timezone(timedelta(hours=5, minutes=30))
        return datetime.now(ist).date()
