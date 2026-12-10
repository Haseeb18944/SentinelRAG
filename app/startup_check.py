import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent / "app"))

print("1. Testing Streamlit...", flush=True)
import streamlit
print("PASS: Streamlit", flush=True)

print("2. Testing ChromaDB...", flush=True)
import chromadb
print("PASS: ChromaDB", flush=True)

print("3. Testing admin module...", flush=True)
import admin
print("PASS: admin", flush=True)

print("4. Testing auth module...", flush=True)
import auth
print("PASS: auth", flush=True)

print("5. Testing database module...", flush=True)
import database
print("PASS: database", flush=True)

print("6. Testing LLM module...", flush=True)
import llm
print("PASS: llm", flush=True)

print("7. Initializing SQLite database...", flush=True)
database.initialize_database()
print("PASS: SQLite initialization", flush=True)

print("8. Connecting to ChromaDB...", flush=True)
base_dir = Path(__file__).resolve().parent
db_dir = base_dir / "chroma_db"

client = chromadb.PersistentClient(path=str(db_dir))
print("PASS: ChromaDB connection", flush=True)

print("9. Checking document collection...", flush=True)
try:
    collection = client.get_collection("northwind_documents")
    print("PASS: Collection found. Chunks:", collection.count(), flush=True)
except Exception as error:
    print("Collection check:", repr(error), flush=True)

print("\nALL STARTUP CHECKS COMPLETED.", flush=True)
