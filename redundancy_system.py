"""
CodeAlpha - Cloud Computing Task 1
Data Redundancy Removal System
-----------------------------------
Identifies and classifies incoming records as:
    - DUPLICATE       -> exact match already in the database
    - FALSE_POSITIVE   -> looks similar but is actually a distinct record
    - UNIQUE          -> new, verified, safe to store

The system uses:
    1. A SHA-256 content hash for fast exact-duplicate detection.
    2. A fuzzy similarity check (difflib) for near-duplicate detection,
       so records that are *almost* identical but differ in a meaningful
       field (email, ID, etc.) are NOT wrongly rejected (false positive
       handling).
    3. A SQLite-backed store so only unique, verified entries are appended.
"""

import hashlib
import json
import sqlite3
import difflib
from dataclasses import dataclass, field
from enum import Enum
from typing import Dict, Any, List, Tuple


class RecordStatus(str, Enum):
    UNIQUE = "UNIQUE"
    DUPLICATE = "DUPLICATE"
    FALSE_POSITIVE = "FALSE_POSITIVE"


@dataclass
class ValidationResult:
    status: RecordStatus
    similarity_score: float = 0.0
    matched_record_id: int = None
    message: str = ""


class Database:
    """Thin wrapper around SQLite used as the 'cloud database' for the demo."""

    def __init__(self, db_path: str = "cloud_data.db"):
        self.conn = sqlite3.connect(db_path)
        self.conn.execute(
            """CREATE TABLE IF NOT EXISTS records (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                content_hash TEXT UNIQUE NOT NULL,
                payload TEXT NOT NULL,
                key_field TEXT
            )"""
        )
        self.conn.commit()

    def all_records(self) -> List[Tuple[int, str, str, str]]:
        cur = self.conn.execute("SELECT id, content_hash, payload, key_field FROM records")
        return cur.fetchall()

    def insert(self, content_hash: str, payload: Dict[str, Any], key_field: str) -> int:
        cur = self.conn.execute(
            "INSERT INTO records (content_hash, payload, key_field) VALUES (?, ?, ?)",
            (content_hash, json.dumps(payload), key_field),
        )
        self.conn.commit()
        return cur.lastrowid

    def close(self):
        self.conn.close()


class RedundancyChecker:
    """
    Validates new records against the existing database before they
    are allowed to be appended, preventing duplicate data while still
    distinguishing genuine near-duplicates (false positives).
    """

    def __init__(self, db: Database, key_field: str = "id",
                 similarity_threshold: float = 0.92):
        """
        :param key_field: the field used to distinguish records that look
                           similar but are actually different (e.g. 'email',
                           'national_id').
        :param similarity_threshold: fuzzy-match ratio (0-1) above which two
                           payloads are considered near-duplicates.
        """
        self.db = db
        self.key_field = key_field
        self.similarity_threshold = similarity_threshold

    @staticmethod
    def _hash_payload(payload: Dict[str, Any]) -> str:
        canonical = json.dumps(payload, sort_keys=True)
        return hashlib.sha256(canonical.encode("utf-8")).hexdigest()

    def _fuzzy_similarity(self, a: Dict[str, Any], b: Dict[str, Any]) -> float:
        a_str = json.dumps(a, sort_keys=True)
        b_str = json.dumps(b, sort_keys=True)
        return difflib.SequenceMatcher(None, a_str, b_str).ratio()

    def validate(self, payload: Dict[str, Any]) -> ValidationResult:
        """Classify a new record as UNIQUE, DUPLICATE, or FALSE_POSITIVE."""
        content_hash = self._hash_payload(payload)
        key_value = payload.get(self.key_field)

        for rec_id, existing_hash, existing_payload_json, existing_key in self.db.all_records():
            existing_payload = json.loads(existing_payload_json)

            # 1. Exact match -> true duplicate
            if content_hash == existing_hash:
                return ValidationResult(
                    status=RecordStatus.DUPLICATE,
                    similarity_score=1.0,
                    matched_record_id=rec_id,
                    message="Exact match found. Record rejected as duplicate.",
                )

            # 2. High similarity but different key field -> false positive
            score = self._fuzzy_similarity(payload, existing_payload)
            if score >= self.similarity_threshold:
                if key_value is not None and existing_key is not None and str(key_value) != str(existing_key):
                    return ValidationResult(
                        status=RecordStatus.FALSE_POSITIVE,
                        similarity_score=score,
                        matched_record_id=rec_id,
                        message=(
                            f"Record is {score:.0%} similar to record {rec_id} "
                            f"but differs on key field '{self.key_field}'. "
                            "Classified as false positive, not a duplicate."
                        ),
                    )
                else:
                    return ValidationResult(
                        status=RecordStatus.DUPLICATE,
                        similarity_score=score,
                        matched_record_id=rec_id,
                        message=f"Record is {score:.0%} similar to record {rec_id}. Treated as duplicate.",
                    )

        return ValidationResult(status=RecordStatus.UNIQUE, message="No match found. Safe to insert.")

    def add_record(self, payload: Dict[str, Any]) -> ValidationResult:
        """
        Validate then, only if the record is UNIQUE, append it to the
        database. Duplicates are rejected; false positives are still
        rejected from auto-insert but flagged for manual/human review.
        """
        result = self.validate(payload)
        if result.status == RecordStatus.UNIQUE:
            content_hash = self._hash_payload(payload)
            key_value = str(payload.get(self.key_field)) if payload.get(self.key_field) is not None else None
            new_id = self.db.insert(content_hash, payload, key_value)
            result.matched_record_id = new_id
            result.message = f"Record verified as unique and inserted with id={new_id}."
        return result
