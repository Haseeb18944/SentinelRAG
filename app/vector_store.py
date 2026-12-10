
import argparse
from collections import defaultdict
from pathlib import Path

import chromadb

from chunk_documents import chunk_documents


BASE_DIR = Path(__file__).resolve().parent.parent
DB_DIR = BASE_DIR / "chroma_db"
COLLECTION_NAME = "northwind_documents"

VALID_ACCESS_LEVELS = {"Employee", "HR"}
VALID_TRUST_LEVELS = {"trusted", "untrusted"}


def get_collection():
    DB_DIR.mkdir(parents=True, exist_ok=True)

    client = chromadb.PersistentClient(
        path=str(DB_DIR)
    )

    return client.get_or_create_collection(
        name=COLLECTION_NAME
    )


def validate_chunk(chunk):
    if not isinstance(chunk, dict):
        raise ValueError("Invalid chunk format.")

    chunk_id = chunk.get("id")
    content = chunk.get("text")
    metadata = chunk.get("metadata")

    if not chunk_id or not isinstance(chunk_id, str):
        raise ValueError("Chunk ID is missing.")

    if not isinstance(content, str) or not content.strip():
        raise ValueError(
            f"Empty content in chunk: {chunk_id}"
        )

    if not isinstance(metadata, dict):
        raise ValueError(
            f"Invalid metadata in chunk: {chunk_id}"
        )

    filename = metadata.get("filename")
    access_level = metadata.get("access_level")
    tenant_id = metadata.get("tenant_id")
    trust_level = metadata.get("trust_level")

    if not filename:
        raise ValueError("Document filename is missing.")

    if access_level not in VALID_ACCESS_LEVELS:
        raise ValueError(
            f"Invalid access level in {filename}."
        )

    if not tenant_id:
        raise ValueError(
            f"Tenant ID missing in {filename}."
        )

    if trust_level not in VALID_TRUST_LEVELS:
        raise ValueError(
            f"Invalid trust level in {filename}."
        )

    return {
        "id": chunk_id,
        "text": content.strip(),
        "metadata": metadata
    }


def prepare_chunks():
    chunks = chunk_documents()

    validated = [
        validate_chunk(chunk)
        for chunk in chunks
    ]

    grouped = defaultdict(list)

    for chunk in validated:
        grouped[
            chunk["metadata"]["filename"]
        ].append(chunk)

    return grouped


def sync_collection(collection, grouped_chunks):
    total_added_or_updated = 0
    total_removed = 0

    for filename, chunks in grouped_chunks.items():

        new_ids = [
            chunk["id"]
            for chunk in chunks
        ]

        new_documents = [
            chunk["text"]
            for chunk in chunks
        ]

        new_metadatas = [
            chunk["metadata"]
            for chunk in chunks
        ]

        existing = collection.get(
            where={"filename": filename},
            include=["metadatas"]
        )

        existing_ids = set(
            existing.get("ids", [])
        )

        new_id_set = set(new_ids)

        collection.upsert(
            ids=new_ids,
            documents=new_documents,
            metadatas=new_metadatas
        )

        obsolete_ids = list(
            existing_ids - new_id_set
        )

        if obsolete_ids:
            collection.delete(
                ids=obsolete_ids
            )

        total_added_or_updated += len(new_ids)
        total_removed += len(obsolete_ids)

        print(
            f"Synced: {filename} "
            f"({len(new_ids)} chunks)"
        )

    return total_added_or_updated, total_removed


def main():
    parser = argparse.ArgumentParser(
        description="Safely sync SentinelRAG documents."
    )

    parser.add_argument(
        "--apply",
        action="store_true",
        help="Apply document changes to ChromaDB."
    )

    args = parser.parse_args()

    print("SentinelRAG Document Synchronization")
    print("------------------------------------")

    grouped_chunks = prepare_chunks()

    document_count = len(grouped_chunks)

    chunk_count = sum(
        len(chunks)
        for chunks in grouped_chunks.values()
    )

    print(f"Documents found: {document_count}")
    print(f"Chunks prepared: {chunk_count}")

    if not args.apply:
        print()
        print("DRY RUN")
        print("No changes were made to ChromaDB.")
        print(
            "Use --apply to synchronize documents."
        )
        return

    collection = get_collection()

    before_count = collection.count()

    added_or_updated, removed = sync_collection(
        collection,
        grouped_chunks
    )

    after_count = collection.count()

    print()
    print("Synchronization completed.")
    print(f"Chunks added/updated: {added_or_updated}")
    print(f"Obsolete chunks removed: {removed}")
    print(f"Chunks before: {before_count}")
    print(f"Chunks after: {after_count}")


if __name__ == "__main__":
    main()
