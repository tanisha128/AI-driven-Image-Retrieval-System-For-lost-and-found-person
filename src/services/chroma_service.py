"""
ChromaDB service — drop-in replacement for MilvusService.

Uses ChromaDB's in-process (persistent) mode with cosine distance.
No Docker required for the vector store; only PostgreSQL is needed.
"""
from __future__ import annotations

import logging
import os
from typing import Any

import chromadb
from chromadb.config import Settings

logger = logging.getLogger(__name__)

# Persist data in ./volumes/chroma  (relative to CWD / project root)
_CHROMA_PATH = os.getenv("CHROMA_PERSIST_DIR", "./volumes/chroma")
_COLLECTION_NAME = "missing_person_cases"


class ChromaService:
    """Service for managing ChromaDB vector-database operations."""

    COLLECTION_NAME = _COLLECTION_NAME

    def __init__(self, persist_dir: str = _CHROMA_PATH) -> None:
        self._persist_dir = persist_dir
        self._client: chromadb.PersistentClient | None = None
        self._collection: chromadb.Collection | None = None
        logger.info(f"ChromaService initialised (persist_dir={persist_dir})")

    # ------------------------------------------------------------------
    # Internal helpers
    # ------------------------------------------------------------------

    def _get_client(self) -> chromadb.PersistentClient:
        if self._client is None:
            os.makedirs(self._persist_dir, exist_ok=True)
            self._client = chromadb.PersistentClient(
                path=self._persist_dir,
                settings=Settings(anonymized_telemetry=False),
            )
            logger.info(f"Connected to ChromaDB at {self._persist_dir}")
        return self._client

    def _get_collection(self) -> chromadb.Collection:
        if self._collection is None:
            client = self._get_client()
            # embedding_function=None  ← we always supply our own SFace embeddings,
            # so we skip ChromaDB's default sentence-transformer model download.
            self._collection = client.get_or_create_collection(
                name=self.COLLECTION_NAME,
                embedding_function=None,  # type: ignore[arg-type]
                metadata={"hnsw:space": "cosine"},
            )
            logger.info(f"Using ChromaDB collection '{self.COLLECTION_NAME}'")
        return self._collection

    # ------------------------------------------------------------------
    # Public API  (mirrors MilvusService)
    # ------------------------------------------------------------------

    def collection_exists(self) -> bool:
        """Check whether the collection has any records."""
        try:
            col = self._get_collection()
            return col.count() >= 0  # always True once created
        except Exception:
            return False

    def create_collection(self, force: bool = False) -> bool:
        """
        Ensure the collection exists.
        If *force* is True, drop and recreate it (deletes all data!).
        """
        client = self._get_client()
        if force:
            try:
                client.delete_collection(self.COLLECTION_NAME)
                logger.info(f"Dropped ChromaDB collection '{self.COLLECTION_NAME}'")
            except Exception:
                pass
            self._collection = None

        self._get_collection()  # creates if not exists
        return True

    def insert_case(
        self,
        person_id: str,
        embedding: list[float],
        source_type: str = "CASE",
        is_active: bool = True,
        gender: str | None = None,
        age: int | None = None,
        latitude: float | None = None,
        longitude: float | None = None,
        date_of_incident_iso: str | None = None,
    ) -> str:
        """
        Insert a missing person embedding.

        Age resolution (used in scoring):
          1. age + date_of_incident_iso → drift-corrected current age
             current_age = age_at_incident + (sighting_date - date_of_incident).years
          2. age (static integer) → fallback if date_of_incident not provided

        Returns the ChromaDB document ID.
        """
        col = self._get_collection()

        # Generate a unique doc id (person may have multiple photos)
        existing = col.get(where={"person_id": person_id}, limit=1000)
        doc_id = f"{person_id}_{len(existing['ids'])}"

        metadata: dict[str, Any] = {
            "person_id": person_id,
            "source_type": source_type,
            "is_active": is_active,
        }
        if gender is not None:
            metadata["gender"] = gender
        if age is not None:
            metadata["age"] = int(age)
        if latitude is not None:
            metadata["latitude"] = float(latitude)
        if longitude is not None:
            metadata["longitude"] = float(longitude)
        if date_of_incident_iso is not None:
            metadata["date_of_incident_iso"] = date_of_incident_iso  # ISO-8601 date when person went missing

        col.add(
            ids=[doc_id],
            embeddings=[embedding],
            metadatas=[metadata],
        )
        logger.info(f"Inserted person {person_id} (doc_id={doc_id})")
        return doc_id

    def search_similar(
        self,
        embedding: list[float],
        limit: int = 20,
        score_threshold: float = 0.50,
        where: dict[str, Any] | None = None,
    ) -> list[dict[str, Any]]:
        """
        Search for similar cases using cosine similarity.

        ChromaDB returns *distances* in [0, 2] for cosine space.
        We convert: similarity = 1 - distance  (range [−1, 1]).
        Then apply the same 0.50 threshold as the Milvus version.
        """
        col = self._get_collection()

        query_kwargs: dict[str, Any] = {
            "query_embeddings": [embedding],
            "n_results": min(limit, max(col.count(), 1)),
            "include": ["metadatas", "distances"],
        }
        if where:
            query_kwargs["where"] = where

        results = col.query(**query_kwargs)

        matches: list[dict[str, Any]] = []
        ids = results.get("ids", [[]])[0]
        metadatas = results.get("metadatas", [[]])[0]
        distances = results.get("distances", [[]])[0]

        for doc_id, meta, dist in zip(ids, metadatas, distances):
            similarity = 1.0 - dist  # cosine: dist ∈ [0,2], similarity ∈ [-1,1]
            if similarity >= score_threshold:
                matches.append(
                    {
                        "id": doc_id,
                        "person_id": meta.get("person_id", ""),
                        "similarity_score": round(similarity, 4),
                        "distance": dist,
                        "gender": meta.get("gender"),
                        "age": meta.get("age"),
                        "latitude": meta.get("latitude"),
                        "longitude": meta.get("longitude"),
                        "is_active": meta.get("is_active", True),
                        "source_type": meta.get("source_type", "CASE"),
                    }
                )

        logger.info(f"Found {len(matches)} similar cases (threshold={score_threshold})")
        return matches

    def get_collection(self) -> chromadb.Collection:
        """Return the raw ChromaDB collection (used by SightingSearchService)."""
        return self._get_collection()

    def get_case_by_id(self, person_id: str) -> dict[str, Any] | None:
        col = self._get_collection()
        result = col.get(where={"person_id": person_id}, limit=1)
        if result["ids"]:
            meta = result["metadatas"][0]
            return {**meta, "id": result["ids"][0]}
        return None

    def delete_case(self, person_id: str) -> bool:
        col = self._get_collection()
        existing = col.get(where={"person_id": person_id}, limit=1000)
        if existing["ids"]:
            col.delete(ids=existing["ids"])
            logger.info(f"Deleted {len(existing['ids'])} vectors for person {person_id}")
            return True
        return False

    def get_all_cases(self, limit: int = 1000) -> list[dict[str, Any]]:
        col = self._get_collection()
        result = col.get(limit=limit, include=["metadatas"])
        cases = []
        for doc_id, meta in zip(result["ids"], result["metadatas"]):
            cases.append({**meta, "id": doc_id})
        return cases

    def drop_collection(self) -> None:
        client = self._get_client()
        try:
            client.delete_collection(self.COLLECTION_NAME)
            self._collection = None
            logger.info(f"Dropped ChromaDB collection '{self.COLLECTION_NAME}'")
        except Exception as exc:
            logger.warning(f"drop_collection: {exc}")

    # Compatibility shim — ChromaDB needs no explicit disconnect
    def disconnect(self) -> None:
        self._client = None
        self._collection = None
        logger.info("ChromaService disconnected (client released)")

    # Compatibility shim used by app.py health route
    def _ensure_connected(self) -> None:
        self._get_client()
