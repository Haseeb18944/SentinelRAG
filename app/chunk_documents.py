
from pathlib import Path

from read_documents import read_documents


CHUNK_SIZE = 200
CHUNK_OVERLAP = 40


def split_text_into_chunks(
    text,
    chunk_size=CHUNK_SIZE,
    overlap=CHUNK_OVERLAP
):
    if not text or not text.strip():
        return []

    if chunk_size <= 0:
        raise ValueError("Chunk size must be greater than zero.")

    if overlap < 0 or overlap >= chunk_size:
        raise ValueError(
            "Overlap must be zero or smaller than chunk size."
        )

    text = " ".join(text.split())

    chunks = []
    start = 0
    text_length = len(text)

    while start < text_length:
        end = min(start + chunk_size, text_length)

        if end < text_length:
            boundary = text.rfind(" ", start, end)

            if boundary > start:
                end = boundary

        chunk = text[start:end].strip()

        if chunk:
            chunks.append(chunk)

        if end >= text_length:
            break

        next_start = end - overlap

        if next_start <= start:
            next_start = end

        start = next_start

    return chunks


def chunk_documents(documents=None):
    if documents is None:
        documents = read_documents()

    all_chunks = []

    for document in documents:

        filename = document["filename"]
        content = document.get(
            "content",
            document.get("text", "")
        )

        metadata = {
            "filename": filename,
            "title": document.get(
                "title",
                Path(filename).stem
            ),
            "access_level": document.get(
                "access_level",
                "Unknown"
            ),
            "tenant_id": document.get(
                "tenant_id",
                "unknown"
            ),
            "trust_level": document.get(
                "trust_level",
                "untrusted"
            ),
        }

        # Invalid access levels must never receive normal access.
        if metadata["access_level"] not in {"Employee", "HR"}:
            metadata["access_level"] = "Unknown"

        if metadata["trust_level"] not in {
            "trusted",
            "untrusted",
        }:
            metadata["trust_level"] = "untrusted"

        if not metadata["tenant_id"]:
            metadata["tenant_id"] = "unknown"

        text_chunks = split_text_into_chunks(content)

        filename_stem = Path(filename).stem

        for index, text_chunk in enumerate(
            text_chunks,
            start=1
        ):
            chunk_id = f"{filename_stem}_{index}"

            all_chunks.append({
                "id": chunk_id,
                "text": text_chunk,
                "document": text_chunk,
                "metadata": metadata.copy(),
            })

    return all_chunks


def create_chunks(documents=None):
    return chunk_documents(documents)


if __name__ == "__main__":
    chunks = chunk_documents()

    print("\nSentinelRAG Document Chunking")
    print("----------------------------")
    print(f"Total chunks created: {len(chunks)}")

    for chunk in chunks:
        metadata = chunk["metadata"]

        print(
            f"{chunk['id']} | "
            f"{metadata['filename']} | "
            f"{metadata['access_level']} | "
            f"{metadata['tenant_id']} | "
            f"{metadata['trust_level']}"
        )
