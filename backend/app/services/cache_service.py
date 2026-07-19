import logging
from datetime import datetime, timezone, timedelta
from typing import Any, Optional
from sqlalchemy.orm import Session
from sqlalchemy import func
from app.models.cache import CacheEntry

logger = logging.getLogger(__name__)

class CacheService:
    def get(self, db: Session, key: str) -> Optional[Any]:
        """
        Retrieves a cached value if it exists and has not expired yet.
        """
        try:
            now = datetime.now(timezone.utc).replace(tzinfo=None)
            entry = db.query(CacheEntry).filter(
                CacheEntry.key == key,
                CacheEntry.expires_at > now
            ).first()

            if entry:
                logger.info(f"Cache HIT for key: {key}")
                return entry.value
            
            # If expired but still in database, let's clean it up lazily
            expired_entry = db.query(CacheEntry).filter(CacheEntry.key == key).first()
            if expired_entry:
                logger.info(f"Cache EXPIRED for key: {key}. Cleaning up entry.")
                db.delete(expired_entry)
                db.commit()
            
            logger.info(f"Cache MISS for key: {key}")
            return None
        except Exception as e:
            logger.error(f"Error reading from cache: {e}")
            return None

    def set(self, db: Session, key: str, value: Any, ttl_seconds: int = 86400) -> None:
        """
        Saves a JSON-serializable value in the cache with a specified TTL in seconds.
        """
        try:
            now = datetime.now(timezone.utc).replace(tzinfo=None)
            expires_at = now + timedelta(seconds=ttl_seconds)

            # Update if already exists, otherwise insert
            entry = db.query(CacheEntry).filter(CacheEntry.key == key).first()
            if entry:
                entry.value = value
                entry.expires_at = expires_at
                entry.created_at = now
            else:
                entry = CacheEntry(
                    key=key,
                    value=value,
                    expires_at=expires_at,
                    created_at=now
                )
                db.add(entry)
            
            db.commit()
            logger.info(f"Cache SET for key: {key} (TTL: {ttl_seconds}s)")
        except Exception as e:
            db.rollback()
            logger.error(f"Error writing to cache: {e}")

    def delete(self, db: Session, key: str) -> None:
        """
        Invalidates/deletes a specific cache entry.
        """
        try:
            entry = db.query(CacheEntry).filter(CacheEntry.key == key).first()
            if entry:
                db.delete(entry)
                db.commit()
                logger.info(f"Cache INVALIDATE for key: {key}")
        except Exception as e:
            db.rollback()
            logger.error(f"Error invalidating cache key {key}: {e}")

    def clear_expired(self, db: Session) -> None:
        """
        Deletes all expired cache entries from the database.
        """
        try:
            now = datetime.now(timezone.utc).replace(tzinfo=None)
            deleted_count = db.query(CacheEntry).filter(CacheEntry.expires_at < now).delete()
            db.commit()
            if deleted_count > 0:
                logger.info(f"Cleared {deleted_count} expired cache entries from database.")
        except Exception as e:
            db.rollback()
            logger.error(f"Error purging expired cache: {e}")

    def purge_all(self, db: Session) -> None:
        """
        Wipes the entire cache database table clean.
        """
        try:
            db.query(CacheEntry).delete()
            db.commit()
            logger.info("Complete Cache PURGED successfully.")
        except Exception as e:
            db.rollback()
            logger.error(f"Error purging entire cache table: {e}")

cache_service = CacheService()
