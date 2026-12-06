
import chromadb
from pathlib import Path
import sys

# Project root directory
BASE_DIR = Path(__file__).resolve().parent.parent

# Import document chunking
sys.path.insert(0, str(BASE_DIR))
from chunk_documents import all_chunks

# Database directory
DB_DIR = BASE_DIR / "chroma_db"

# ChromaDB connection
client = chromadb.PersistentClient(path=str(DB_DIR))

collection = client.get_or_create_collection(
    name="northwind_documents"
)

# Update documents and metadata
if all_chunks:

    collection.upsert(
        ids=[item["chunk_id"] for item in all_chunks],
        documents=[item["text"] for item in all_chunks],
        metadatas=[item["metadata"] for item in all_chunks]
    )

print("\n========== VECTOR STORE RESULT ==========")
print("Total chunks stored:", collection.count())
print("Collection:", collection.name)
print("Database location:", DB_DIR)
