# app/services/rate_limiter.py
"""
Firestore-based rate limiting service for AI flashcard generation.

Uses Firestore transactions to prevent race conditions when
multiple requests happen simultaneously from the same user.
"""

from datetime import datetime, timezone
from typing import Dict, Optional
from firebase_admin import firestore
from app.config import settings


class RateLimitResult:
    """Result of rate limit check."""

    def __init__(
        self,
        allowed: bool,
        reason: Optional[str] = None,
        daily_used: int = 0,
        daily_remaining: int = 0,
        monthly_used: int = 0,
        monthly_remaining: int = 0,
        reset_time: Optional[datetime] = None
    ):
        self.allowed = allowed
        self.reason = reason
        self.daily_used = daily_used
        self.daily_remaining = daily_remaining
        self.monthly_used = monthly_used
        self.monthly_remaining = monthly_remaining
        self.reset_time = reset_time or self._get_next_reset_time()

    @staticmethod
    def _get_next_reset_time() -> datetime:
        """Calculate next daily reset time (midnight UTC)."""
        now = datetime.now(timezone.utc)
        # Next midnight UTC
        next_reset = now.replace(hour=0, minute=0, second=0, microsecond=0)
        if next_reset <= now:
            # If it's already past midnight, add 1 day
            from datetime import timedelta
            next_reset = next_reset + timedelta(days=1)
        return next_reset


class RateLimiter:
    """Firestore-based rate limiter with transaction safety."""

    def __init__(self):
        """Initialize Firestore client."""
        self.db = firestore.client()
        self.collection_name = settings.RATE_LIMIT_COLLECTION
        self.daily_limit = settings.RATE_LIMIT_DAILY
        self.monthly_limit = settings.RATE_LIMIT_MONTHLY

    async def check_and_increment(self, user_id: str) -> RateLimitResult:
        """
        Check rate limits and increment counters if allowed.

        Uses Firestore transaction to ensure atomicity and prevent
        race conditions.

        Args:
            user_id: Firebase user ID

        Returns:
            RateLimitResult with allow/deny decision and counters
        """
        doc_ref = self.db.collection(self.collection_name).document(user_id)

        # Use Firestore transaction to prevent race conditions
        transaction = self.db.transaction()

        @firestore.transactional
        def update_counters(transaction):
            """Transaction function to atomically check and update counters."""

            # Get current document
            doc = doc_ref.get(transaction=transaction)

            # Get current UTC time
            now = datetime.now(timezone.utc)
            current_day = now.strftime("%Y-%m-%d")
            current_month = now.strftime("%Y-%m")

            if doc.exists:
                data = doc.to_dict()

                # Get stored values
                daily_used = data.get("daily_used", 0)
                monthly_used = data.get("monthly_used", 0)
                last_reset_day = data.get("last_reset_day")
                last_reset_month = data.get("last_reset_month")

                # Reset daily counter if it's a new day
                if last_reset_day != current_day:
                    daily_used = 0

                # Reset monthly counter if it's a new month
                if last_reset_month != current_month:
                    monthly_used = 0

            else:
                # First time user - initialize counters
                daily_used = 0
                monthly_used = 0

            # Check limits BEFORE incrementing
            if daily_used >= self.daily_limit:
                return RateLimitResult(
                    allowed=False,
                    reason="daily_limit_exceeded",
                    daily_used=daily_used,
                    daily_remaining=0,
                    monthly_used=monthly_used,
                    monthly_remaining=self.monthly_limit - monthly_used,
                )

            if monthly_used >= self.monthly_limit:
                return RateLimitResult(
                    allowed=False,
                    reason="monthly_limit_exceeded",
                    daily_used=daily_used,
                    daily_remaining=self.daily_limit - daily_used,
                    monthly_used=monthly_used,
                    monthly_remaining=0,
                )

            # Increment counters
            new_daily_used = daily_used + 1
            new_monthly_used = monthly_used + 1

            # Update document with transaction
            transaction.set(doc_ref, {
                "daily_used": new_daily_used,
                "monthly_used": new_monthly_used,
                "last_reset_day": current_day,
                "last_reset_month": current_month,
                "last_updated": now,
            }, merge=True)

            # Return success result
            return RateLimitResult(
                allowed=True,
                daily_used=new_daily_used,
                daily_remaining=self.daily_limit - new_daily_used,
                monthly_used=new_monthly_used,
                monthly_remaining=self.monthly_limit - new_monthly_used,
            )

        # Execute transaction
        try:
            result = update_counters(transaction)
            return result
        except Exception as e:
            print(f"❌ Rate limiter error: {e}")
            # On error, deny the request to be safe
            return RateLimitResult(
                allowed=False,
                reason="rate_limiter_error",
            )

    async def get_current_usage(self, user_id: str) -> Dict[str, int]:
        """
        Get current usage without incrementing counters.

        Useful for displaying rate limit info to user.

        Args:
            user_id: Firebase user ID

        Returns:
            Dict with daily_used, monthly_used, daily_remaining, monthly_remaining
        """
        try:
            doc_ref = self.db.collection(self.collection_name).document(user_id)
            doc = doc_ref.get()

            if not doc.exists:
                return {
                    "daily_used": 0,
                    "daily_remaining": self.daily_limit,
                    "monthly_used": 0,
                    "monthly_remaining": self.monthly_limit,
                }

            data = doc.to_dict()

            # Check if counters need reset
            now = datetime.now(timezone.utc)
            current_day = now.strftime("%Y-%m-%d")
            current_month = now.strftime("%Y-%m")

            daily_used = data.get("daily_used", 0)
            monthly_used = data.get("monthly_used", 0)
            last_reset_day = data.get("last_reset_day")
            last_reset_month = data.get("last_reset_month")

            # Reset if needed
            if last_reset_day != current_day:
                daily_used = 0
            if last_reset_month != current_month:
                monthly_used = 0

            return {
                "daily_used": daily_used,
                "daily_remaining": max(0, self.daily_limit - daily_used),
                "monthly_used": monthly_used,
                "monthly_remaining": max(0, self.monthly_limit - monthly_used),
            }

        except Exception as e:
            print(f"❌ Error getting usage: {e}")
            return {
                "daily_used": 0,
                "daily_remaining": 0,
                "monthly_used": 0,
                "monthly_remaining": 0,
            }


# Global rate limiter instance
rate_limiter = RateLimiter()
