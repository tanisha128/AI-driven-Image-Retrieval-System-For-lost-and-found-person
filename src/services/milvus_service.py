from __future__ import annotations

import logging
import os
from typing import Any

from dotenv import load_dotenv
from pymilvus import Collection, DataType, FieldSchema, CollectionSchema, connections, utility

logger = logging.getLogger(__name__)

load_dotenv()


class MilvusService:
    """Service for managing Milvus vector database operations"""

    COLLECTION_NAME = "missing_person_cases"
    HOST = os.getenv("MILVUS_HOST", "localhost")
    PORT = int(os.getenv("MILVUS_PORT", "19530"))
    USER = os.getenv("MILVUS_USER")
    PASSWORD = os.getenv("MILVUS_PASSWORD")

    def __init__(
        self,
        host: str = HOST,
        port: int = PORT,
        user: str | None = USER,
        password: str | None = PASSWORD,
    ) -> None:
        """Initialize Milvus service"""
        self.host = host
        self.port = port
        self.user = user
        self.password = password
        self.connection_name = "default"

    def _ensure_connected(self) -> None:
        """Ensure connection to Milvus (with retry logic)"""
        # Check if connection already exists and is active
        try:
            if connections.has_connection(self.connection_name):
                # Connection exists, verify it's active by checking alias
                connections.list_connections()
                logger.debug(f"Reusing existing Milvus connection: {self.connection_name}")
                return
        except Exception as e:
            logger.debug(f"Existing connection check failed: {e}")
        
        # Connection doesn't exist or is inactive - create new one
        max_retries = 3
        for attempt in range(1, max_retries + 1):
            try:
                connection_args: dict[str, Any] = {
                    "alias": self.connection_name,
                    "host": self.host,
                    "port": self.port,
                    "timeout": 20,  # Reduced from 30s to 20s
                }
                if self.user and self.password:
                    connection_args["user"] = self.user
                    connection_args["password"] = self.password

                logger.debug(f"[Attempt {attempt}/{max_retries}] Connecting to Milvus at {self.host}:{self.port}")
                connections.connect(**connection_args)
                logger.info(f"✅ Successfully connected to Milvus at {self.host}:{self.port}")
                return
            except Exception as exc:
                if attempt < max_retries:
                    wait_time = 2 * attempt  # Faster backoff: 2s, 4s, 6s (total 12s)
                    logger.warning(f"Connection attempt {attempt}/{max_retries} failed: {exc}. Retrying in {wait_time}s...")
                    import time
                    time.sleep(wait_time)
                else:
                    logger.error(f"❌ Failed to connect to Milvus after {max_retries} attempts: {exc}")
                    raise ConnectionError(f"Cannot connect to Milvus at {self.host}:{self.port}. Error: {exc}")

    def create_collection(self, force: bool = False) -> bool:
        """
        Create the missing person cases collection

        Schema:
        - id: auto-generated primary key
        - person_id: PostgreSQL person identifier (UUID as string)
        - embedding: 128-dim face embedding (normalized L2)
        - source_type: record source type ("CASE")
        - is_active: whether the case is active
        - gender: normalized gender (male/female/other/unknown)
        - age: reported age (0-120)
        - latitude: last seen latitude
        - longitude: last seen longitude
        """
        # Ensure connection is active
        self._ensure_connected()
        
        # Check if collection exists
        if self.collection_exists():
            if force:
                self.drop_collection()
            else:
                logger.info(f"Collection {self.COLLECTION_NAME} already exists")
                return False

        fields = [
            FieldSchema(
                name="id",
                dtype=DataType.INT64,
                is_primary=True,
                auto_id=True,
                description="Auto-generated primary key",
            ),
            FieldSchema(
                name="person_id",
                dtype=DataType.VARCHAR,
                max_length=36,
                description="PostgreSQL person_id (UUID)",
            ),
            FieldSchema(
                name="embedding",
                dtype=DataType.FLOAT_VECTOR,
                dim=128,
                description="Face embedding (128-dimensional)",
            ),
            FieldSchema(
                name="source_type",
                dtype=DataType.VARCHAR,
                max_length=16,
                description="Record source type (CASE)",
            ),
            FieldSchema(
                name="is_active",
                dtype=DataType.BOOL,
                description="Whether case is active",
            ),
            FieldSchema(
                name="gender",
                dtype=DataType.VARCHAR,
                max_length=16,
                description="Gender (male/female/other/unknown)",
                is_nullable=True,
            ),
            FieldSchema(
                name="age",
                dtype=DataType.INT64,
                description="Reported age",
                is_nullable=True,
            ),
            FieldSchema(
                name="latitude",
                dtype=DataType.FLOAT,
                description="Last seen latitude",
                is_nullable=True,
            ),
            FieldSchema(
                name="longitude",
                dtype=DataType.FLOAT,
                description="Last seen longitude",
                is_nullable=True,
            ),
        ]

        schema = CollectionSchema(
            fields=fields,
            description="Missing person cases with face embeddings",
            enable_dynamic_field=False,
        )

        Collection.construct_from_dataframe = None  # Clear any cached method
        collection = Collection(
            name=self.COLLECTION_NAME,
            schema=schema,
            using=self.connection_name,
        )
        logger.info(f"Created collection {self.COLLECTION_NAME}")
        return True

    def collection_exists(self) -> bool:
        """Check if collection exists"""
        self._ensure_connected()
        return utility.has_collection(self.COLLECTION_NAME, using=self.connection_name)

    def drop_collection(self) -> None:
        """Drop the collection"""
        self._ensure_connected()
        if self.collection_exists():
            Collection(self.COLLECTION_NAME, using=self.connection_name).drop()
            logger.info(f"Dropped collection {self.COLLECTION_NAME}")

    def get_collection(self) -> Collection:
        """Get the collection instance"""
        self._ensure_connected()
        if not self.collection_exists():
            raise RuntimeError(
                f"Collection {self.COLLECTION_NAME} does not exist. "
                "Call create_collection() first."
            )
        return Collection(self.COLLECTION_NAME, using=self.connection_name)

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
    ) -> int:
        """
        Insert a missing person embedding into Milvus

        Args:
            person_id: PostgreSQL person_id (UUID as string)
            embedding: Face embedding (128-dimensional list)
            source_type: Record source type (CASE)
            is_active: Whether the case is active
            gender: Normalized gender (male/female/other/unknown)
            age: Reported age
            latitude: Last seen latitude
            longitude: Last seen longitude

        Returns:
            Milvus ID of inserted record
        """
        collection = self.get_collection()

        # Prepare data for insertion
        data = [
            [person_id],
            [embedding],
            [source_type],
            [is_active],
            [gender],
            [age],
            [latitude],
            [longitude],
        ]

        insert_result = collection.insert(data)
        milvus_id = insert_result.primary_keys[0]

        logger.info(f"Inserted person {person_id} with Milvus ID {milvus_id}")
        return milvus_id

    def search_similar(
        self,
        embedding: list[float],
        limit: int = 20,
        score_threshold: float = 0.50,
    ) -> list[dict[str, Any]]:
        """
        Search for similar cases using vector similarity

        Args:
            embedding: Query embedding (128-dimensional, L2-normalized)
            limit: Number of results to return
            score_threshold: Minimum similarity score (0.0 to 1.0)

        Returns:
            List of similar cases with metadata
        """
        collection = self.get_collection()

        # Ensure collection is loaded before searching
        if not collection.has_index():
            logger.info("Creating index for first search...")
            self._create_index()

        collection.load()

        search_params = {
            "metric_type": "IP",  # Inner Product for L2-normalized vectors
            "params": {"ef": 64},  # HNSW parameter
        }

        results = collection.search(
            data=[embedding],
            anns_field="embedding",
            param=search_params,
            limit=limit,
            output_fields=[
                "person_id",
            ],
        )

        # IP distance is already similarity score (0.0 to 1.0) for normalized vectors
        matches = []
        for hit in results[0]:
            similarity = float(hit.distance)

            if similarity >= score_threshold:
                entity = hit.entity
                person_id = entity.get("person_id") if entity is not None else None
                matches.append(
                    {
                        "id": hit.id,
                        "person_id": person_id or "",
                        "similarity_score": similarity,
                        "distance": hit.distance,
                    }
                )

        logger.info(f"Found {len(matches)} similar cases")
        return matches

    def _create_index(self) -> None:
        """Create index for faster search"""
        collection = self.get_collection()

        index_params = {
            "metric_type": "IP",  # Inner Product for L2-normalized vectors
            "index_type": "HNSW",  # Hierarchical Navigable Small World
            "params": {"M": 8, "efConstruction": 200},
        }

        collection.create_index(
            field_name="embedding",
            index_params=index_params,
        )
        logger.info("Created HNSW index for embedding field (IP metric)")

    def get_case_by_id(self, person_id: str) -> dict[str, Any] | None:
        """Get a specific case by person_id"""
        collection = self.get_collection()

        results = collection.query(
            expr=f'person_id == "{person_id}"',
            output_fields=["*"],
        )

        if results:
            return results[0]
        return None

    def update_case_status(self, person_id: str, is_active: bool) -> bool:
        """Deprecated: case status is stored in PostgreSQL, not Milvus."""
        logger.warning(
            "update_case_status is unsupported: 'is_active' is not stored in Milvus."
        )
        _ = person_id
        _ = is_active
        return False

    def delete_case(self, person_id: str) -> bool:
        """Delete a case by person_id"""
        collection = self.get_collection()

        collection.delete(expr=f'person_id == "{person_id}"')
        logger.info(f"Deleted case {person_id}")
        return True

    def get_all_cases(self, limit: int = 1000) -> list[dict[str, Any]]:
        """Get all cases"""
        collection = self.get_collection()

        results = collection.query(
            expr="id >= 0",
            output_fields=["*"],
            limit=limit,
        )
        return results

    def disconnect(self) -> None:
        """Disconnect from Milvus"""
        connections.disconnect(alias=self.connection_name)
        logger.info("Disconnected from Milvus")
