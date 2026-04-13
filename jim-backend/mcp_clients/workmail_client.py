"""Direct WorkMail/EWS client — provides real email and calendar access."""

from datetime import datetime, timedelta, timezone
from typing import Any

import structlog
from exchangelib import (
    Account,
    Configuration,
    Credentials,
    DELEGATE,
    EWSDateTime,
    EWSTimeZone,
    Folder,
)
from exchangelib.protocol import BaseProtocol

logger = structlog.get_logger()

# Reduce exchangelib connection pool noise
BaseProtocol.SESSION_POOLSIZE = 1


class WorkMailClient:
    """Direct EWS client for email and calendar access."""

    def __init__(self, ews_url: str, email: str, password: str):
        self.email = email
        self._account = None
        try:
            creds = Credentials(username=email, password=password)
            config = Configuration(
                service_endpoint=ews_url,
                credentials=creds,
            )
            self._account = Account(
                primary_smtp_address=email,
                config=config,
                access_type=DELEGATE,
                autodiscover=False,
            )
            logger.info("workmail.connected", email=email)
        except Exception as e:
            logger.error("workmail.connection_failed", error=str(e))

    @property
    def connected(self) -> bool:
        return self._account is not None

    async def get_inbox_summary(self, limit: int = 15) -> dict[str, Any]:
        """Get inbox summary — recent emails with subjects, senders, dates."""
        if not self._account:
            return {"error": "Not connected to WorkMail"}

        try:
            inbox = self._account.inbox
            unread_count = inbox.unread_count
            total_count = inbox.total_count

            messages = []
            for item in inbox.all().order_by("-datetime_received")[:limit]:
                messages.append({
                    "subject": item.subject or "(no subject)",
                    "from": str(item.sender.email_address) if item.sender else "unknown",
                    "date": item.datetime_received.isoformat() if item.datetime_received else "",
                    "is_read": item.is_read,
                    "has_attachments": item.has_attachments,
                    "preview": (item.text_body or "")[:200] if item.text_body else "",
                    "id": str(item.id) if item.id else "",
                })

            return {
                "unread_count": unread_count,
                "total_count": total_count,
                "messages": messages,
            }
        except Exception as e:
            logger.error("workmail.inbox_error", error=str(e))
            return {"error": str(e)}

    async def get_unread_emails(self, limit: int = 10) -> list[dict[str, Any]]:
        """Get unread emails."""
        if not self._account:
            return []

        try:
            messages = []
            for item in self._account.inbox.filter(is_read=False).order_by("-datetime_received")[:limit]:
                messages.append({
                    "subject": item.subject or "(no subject)",
                    "from": str(item.sender.email_address) if item.sender else "unknown",
                    "date": item.datetime_received.isoformat() if item.datetime_received else "",
                    "has_attachments": item.has_attachments,
                    "preview": (item.text_body or "")[:300] if item.text_body else "",
                })
            return messages
        except Exception as e:
            logger.error("workmail.unread_error", error=str(e))
            return []

    async def search_emails(self, query: str, limit: int = 10) -> list[dict[str, Any]]:
        """Search emails by subject."""
        if not self._account:
            return []

        try:
            messages = []
            for item in self._account.inbox.filter(
                subject__icontains=query
            ).order_by("-datetime_received")[:limit]:
                messages.append({
                    "subject": item.subject or "(no subject)",
                    "from": str(item.sender.email_address) if item.sender else "unknown",
                    "date": item.datetime_received.isoformat() if item.datetime_received else "",
                    "preview": (item.text_body or "")[:300] if item.text_body else "",
                })
            return messages
        except Exception as e:
            logger.error("workmail.search_error", error=str(e))
            return []

    async def get_calendar_events(self, days_ahead: int = 1) -> list[dict[str, Any]]:
        """Get upcoming calendar events."""
        if not self._account:
            return []

        try:
            tz = EWSTimeZone.localzone()
            now = datetime.now(timezone.utc)
            end = now + timedelta(days=days_ahead)

            start_ews = EWSDateTime.from_datetime(now).astimezone(tz)
            end_ews = EWSDateTime.from_datetime(end).astimezone(tz)

            events = []
            for item in self._account.calendar.view(start=start_ews, end=end_ews):
                events.append({
                    "subject": item.subject or "(no subject)",
                    "start": item.start.isoformat() if item.start else "",
                    "end": item.end.isoformat() if item.end else "",
                    "location": item.location or "",
                    "organizer": str(item.organizer.email_address) if item.organizer else "",
                    "is_all_day": item.is_all_day if hasattr(item, "is_all_day") else False,
                })
            return events
        except Exception as e:
            logger.error("workmail.calendar_error", error=str(e))
            return []

    async def get_email_context(self, query: str) -> dict[str, Any]:
        """Build email context based on what's being asked."""
        q = query.lower()

        result = {}

        if any(kw in q for kw in ["unread", "new email", "inbox", "what's new", "check email",
                                    "priority", "urgent", "important", "triage", "attention"]):
            result["inbox_summary"] = await self.get_inbox_summary(limit=15)
            result["unread"] = await self.get_unread_emails(limit=10)

        elif any(kw in q for kw in ["calendar", "meeting", "schedule", "agenda", "today",
                                     "tomorrow", "this week", "next meeting", "prep"]):
            result["calendar"] = await self.get_calendar_events(days_ahead=3)
            # Also get inbox for meeting-related context
            result["inbox_summary"] = await self.get_inbox_summary(limit=5)

        elif any(kw in q for kw in ["daily brief", "morning", "summary", "brief"]):
            result["inbox_summary"] = await self.get_inbox_summary(limit=15)
            result["unread"] = await self.get_unread_emails(limit=10)
            result["calendar"] = await self.get_calendar_events(days_ahead=1)

        else:
            # Default — get a basic overview
            result["inbox_summary"] = await self.get_inbox_summary(limit=10)

        return result
