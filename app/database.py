"""
Database & Persistence Service for Smart ASL Learning Platform.
Supports offline-first local SQLite persistence with automatic non-blocking
synchronization to Cloud Supabase PostgreSQL when credentials are configured.
"""

import os
import time
import asyncio
import threading
import sqlite3
import json
import logging
from typing import Dict, Any, List, Optional
import httpx
from dotenv import load_dotenv

load_dotenv()

logger = logging.getLogger("asl_database")

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA_DIR = os.path.join(BASE_DIR, "data")
DB_PATH = os.path.join(DATA_DIR, "smart_asl.db")

# Default offline user profile
DEFAULT_USER_ID = "00000000-0000-0000-0000-000000000001"


class DatabaseService:
    def __init__(self):
        os.makedirs(DATA_DIR, exist_ok=True)
        self.db_path = DB_PATH
        self.supabase_url = os.getenv("SUPABASE_URL", "https://cxretyagayjftcivziqg.supabase.co").rstrip("/")
        self.supabase_key = os.getenv("SUPABASE_ANON_KEY", os.getenv("SUPABASE_KEY", "")).strip()
        self._sync_lock = threading.Lock()
        self._http_client: Optional[httpx.Client] = None
        self._last_net_err_ts = 0.0
        self._init_sqlite()

    def _get_connection(self) -> sqlite3.Connection:
        conn = sqlite3.connect(self.db_path, timeout=10.0)
        conn.row_factory = sqlite3.Row
        return conn

    def _init_sqlite(self):
        """Creates tables and indexes in local SQLite database."""
        with self._get_connection() as conn:
            cursor = conn.cursor()
            
            # 1. Profiles Table
            cursor.execute("""
            CREATE TABLE IF NOT EXISTS profiles (
                id TEXT PRIMARY KEY,
                username TEXT UNIQUE,
                display_name TEXT,
                avatar_url TEXT,
                created_at REAL,
                updated_at REAL
            )
            """)

            # 2. Lessons Reference Table
            cursor.execute("""
            CREATE TABLE IF NOT EXISTS lessons (
                id TEXT PRIMARY KEY,
                name TEXT NOT NULL,
                symbol TEXT NOT NULL,
                sign_type TEXT NOT NULL,
                category TEXT NOT NULL,
                difficulty TEXT NOT NULL,
                description TEXT,
                created_at REAL
            )
            """)

            # 3. User Lesson Progress Table
            cursor.execute("""
            CREATE TABLE IF NOT EXISTS user_lesson_progress (
                id TEXT PRIMARY KEY,
                user_id TEXT NOT NULL,
                lesson_id TEXT NOT NULL,
                status TEXT NOT NULL,
                best_confidence REAL DEFAULT 0.0,
                total_attempts INTEGER DEFAULT 0,
                successful_attempts INTEGER DEFAULT 0,
                completed_at REAL,
                updated_at REAL,
                synced_to_supabase INTEGER DEFAULT 0,
                UNIQUE(user_id, lesson_id),
                FOREIGN KEY(lesson_id) REFERENCES lessons(id)
            )
            """)

            # 4. Practice Sessions Table
            cursor.execute("""
            CREATE TABLE IF NOT EXISTS practice_sessions (
                id TEXT PRIMARY KEY,
                user_id TEXT NOT NULL,
                mode TEXT NOT NULL,
                started_at REAL,
                ended_at REAL,
                total_score INTEGER DEFAULT 0,
                best_streak INTEGER DEFAULT 0,
                signs_completed INTEGER DEFAULT 0,
                synced_to_supabase INTEGER DEFAULT 0
            )
            """)

            # Insert default local profile if not exists
            cursor.execute("""
            INSERT OR IGNORE INTO profiles (id, username, display_name, created_at, updated_at)
            VALUES (?, ?, ?, ?, ?)
            """, (DEFAULT_USER_ID, "local_learner", "ASL Student", time.time(), time.time()))

            conn.commit()

        # Seed lessons from curriculum
        self._seed_curriculum_lessons()

    def _seed_curriculum_lessons(self):
        """Seeds all 78 curriculum lessons into the local lessons table."""
        try:
            from app.curriculum import get_all_signs
            all_signs = get_all_signs()
            with self._get_connection() as conn:
                cursor = conn.cursor()
                for sign in all_signs:
                    cursor.execute("""
                    INSERT OR REPLACE INTO lessons (id, name, symbol, sign_type, category, difficulty, description, created_at)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                    """, (
                        sign.get("id"),
                        sign.get("name"),
                        sign.get("symbol"),
                        sign.get("type"),
                        sign.get("category"),
                        sign.get("difficulty"),
                        sign.get("description", ""),
                        time.time()
                    ))
                conn.commit()
            logger.info("Seeded %d curriculum lessons into database.", len(all_signs))
        except Exception as e:
            logger.warning("Could not seed curriculum lessons: %s", e)

    def record_attempt(self, lesson_id: str, is_correct: bool, confidence: float, user_id: str = DEFAULT_USER_ID) -> Dict[str, Any]:
        """
        Records a sign practice attempt into SQLite with non-blocking local persistence.
        """
        now = time.time()
        record_id = f"{user_id}_{lesson_id}"
        
        with self._get_connection() as conn:
            cursor = conn.cursor()
            
            # Fetch existing progress
            cursor.execute("""
            SELECT id, status, best_confidence, total_attempts, successful_attempts, completed_at
            FROM user_lesson_progress
            WHERE user_id = ? AND lesson_id = ?
            """, (user_id, lesson_id))
            row = cursor.fetchone()

            if row:
                total_attempts = row["total_attempts"] + 1
                successful_attempts = row["successful_attempts"] + (1 if is_correct else 0)
                best_confidence = max(float(row["best_confidence"]), float(confidence))
                
                # Check status
                if is_correct:
                    status = "completed"
                    completed_at = row["completed_at"] or now
                else:
                    status = row["status"] if row["status"] == "completed" else "in_progress"
                    completed_at = row["completed_at"]

                cursor.execute("""
                UPDATE user_lesson_progress
                SET status = ?, best_confidence = ?, total_attempts = ?, successful_attempts = ?, completed_at = ?, updated_at = ?, synced_to_supabase = 0
                WHERE user_id = ? AND lesson_id = ?
                """, (status, best_confidence, total_attempts, successful_attempts, completed_at, now, user_id, lesson_id))
            else:
                total_attempts = 1
                successful_attempts = 1 if is_correct else 0
                best_confidence = float(confidence)
                status = "completed" if is_correct else "in_progress"
                completed_at = now if is_correct else None

                cursor.execute("""
                INSERT INTO user_lesson_progress (id, user_id, lesson_id, status, best_confidence, total_attempts, successful_attempts, completed_at, updated_at, synced_to_supabase)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, 0)
                """, (record_id, user_id, lesson_id, status, best_confidence, total_attempts, successful_attempts, completed_at, now))

            conn.commit()

        return {
            "lesson_id": lesson_id,
            "status": status,
            "best_confidence": round(best_confidence, 3),
            "total_attempts": total_attempts,
            "successful_attempts": successful_attempts
        }

    def get_user_progress(self, user_id: str = DEFAULT_USER_ID) -> List[Dict[str, Any]]:
        """Returns all lesson progress for the user."""
        with self._get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("""
            SELECT l.id as lesson_id, l.name, l.symbol, l.sign_type, l.category, l.difficulty,
                   COALESCE(p.status, 'not_started') as status,
                   COALESCE(p.best_confidence, 0.0) as best_confidence,
                   COALESCE(p.total_attempts, 0) as total_attempts,
                   COALESCE(p.successful_attempts, 0) as successful_attempts,
                   p.completed_at
            FROM lessons l
            LEFT JOIN user_lesson_progress p ON l.id = p.lesson_id AND p.user_id = ?
            ORDER BY l.category, l.id
            """, (user_id,))
            rows = cursor.fetchall()
            return [dict(r) for r in rows]

    def get_summary_stats(self, user_id: str = DEFAULT_USER_ID) -> Dict[str, Any]:
        """Returns aggregate metrics across all 78 lessons."""
        with self._get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("""
            SELECT 
                COUNT(*) as total_lessons,
                SUM(CASE WHEN p.status = 'completed' THEN 1 ELSE 0 END) as completed_lessons,
                SUM(COALESCE(p.total_attempts, 0)) as total_attempts,
                SUM(COALESCE(p.successful_attempts, 0)) as total_successes,
                AVG(CASE WHEN p.best_confidence > 0 THEN p.best_confidence ELSE NULL END) as avg_confidence
            FROM lessons l
            LEFT JOIN user_lesson_progress p ON l.id = p.lesson_id AND p.user_id = ?
            """, (user_id,))
            row = cursor.fetchone()
            
            total = row["total_lessons"] or 78
            completed = row["completed_lessons"] or 0
            attempts = row["total_attempts"] or 0
            successes = row["total_successes"] or 0
            avg_conf = row["avg_confidence"] or 0.0
            accuracy = (successes / attempts * 100.0) if attempts > 0 else 0.0

            return {
                "total_lessons": total,
                "completed_lessons": completed,
                "completion_rate_pct": round((completed / total) * 100.0, 1) if total > 0 else 0.0,
                "total_attempts": attempts,
                "accuracy_pct": round(accuracy, 1),
                "avg_confidence": round(avg_conf, 3)
            }

    def _sync_to_supabase_blocking(self, force: bool = False) -> Dict[str, Any]:
        """Runs blocking SQLite, TLS setup, and HTTP sync off the asyncio event loop."""
        if not self.supabase_key or not self.supabase_url:
            return {"status": "skipped", "reason": "SUPABASE_ANON_KEY not configured"}
        if not force and (time.time() - self._last_net_err_ts) < 15.0:
            return {"status": "deferred", "reason": "Recent Supabase network error backoff active"}
        if not self._sync_lock.acquire(blocking=False):
            return {"status": "busy", "reason": "Supabase sync already in progress"}

        synced_count = 0
        try:
            with self._get_connection() as conn:
                cursor = conn.cursor()
                cursor.execute("""
                SELECT id, user_id, lesson_id, status, best_confidence, total_attempts, successful_attempts, completed_at, updated_at
                FROM user_lesson_progress
                WHERE synced_to_supabase = 0
                LIMIT 50
                """)
                unsynced_items = [dict(r) for r in cursor.fetchall()]

            if not unsynced_items:
                return {"status": "synced", "records_synced": 0}

            headers = {
                "apikey": self.supabase_key,
                "Authorization": f"Bearer {self.supabase_key}",
                "Content-Type": "application/json",
                "Prefer": "resolution=merge-duplicates",
            }
            if self._http_client is None:
                self._http_client = httpx.Client(timeout=5.0)

            for item in unsynced_items:
                payload = {
                    "user_id": item["user_id"],
                    "lesson_id": item["lesson_id"],
                    "status": item["status"],
                    "best_confidence": item["best_confidence"],
                    "total_attempts": item["total_attempts"],
                    "successful_attempts": item["successful_attempts"],
                    "completed_at": time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime(item["completed_at"])) if item["completed_at"] else None,
                    "updated_at": time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime(item["updated_at"])),
                }
                resp = self._http_client.post(
                    f"{self.supabase_url}/rest/v1/user_lesson_progress",
                    headers=headers,
                    json=payload,
                )
                if resp.status_code in (200, 201, 204):
                    with self._get_connection() as conn:
                        conn.execute("UPDATE user_lesson_progress SET synced_to_supabase = 1 WHERE id = ?", (item["id"],))
                        conn.commit()
                    synced_count += 1
                else:
                    logger.warning("Supabase sync rejected (%d): %s", resp.status_code, resp.text)
            self._last_net_err_ts = 0.0
            return {"status": "success", "records_synced": synced_count}
        except Exception as e:
            self._last_net_err_ts = time.time()
            logger.error("Supabase sync error: %s", e)
            return {"status": "error", "reason": str(e), "synced_so_far": synced_count}
        finally:
            self._sync_lock.release()

    async def sync_to_supabase(self, force: bool = False) -> Dict[str, Any]:
        """
        Asynchronously syncs unsynced progress records to Cloud Supabase REST API
        off the event loop so live camera video relay is never stalled.
        """
        return await asyncio.to_thread(self._sync_to_supabase_blocking, force)

    def get_status(self) -> Dict[str, Any]:
        """Returns database health, record counts, and cloud connectivity configuration."""
        with self._get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("SELECT COUNT(*) FROM lessons")
            lesson_count = cursor.fetchone()[0]
            cursor.execute("SELECT COUNT(*) FROM user_lesson_progress")
            progress_count = cursor.fetchone()[0]
            cursor.execute("SELECT COUNT(*) FROM user_lesson_progress WHERE synced_to_supabase = 1")
            synced_count = cursor.fetchone()[0]

        has_key = bool(self.supabase_key)
        masked_key = (self.supabase_key[:6] + "..." + self.supabase_key[-4:]) if len(self.supabase_key) > 10 else ("Configured" if has_key else "Missing")

        return {
            "offline_db": "healthy (SQLite)",
            "db_path": self.db_path,
            "lessons_seeded": lesson_count,
            "progress_records": progress_count,
            "synced_records": synced_count,
            "pending_sync": progress_count - synced_count,
            "supabase_url": self.supabase_url,
            "supabase_key_status": masked_key,
            "cloud_sync_ready": has_key
        }


# Global singleton instance
db_service = DatabaseService()
