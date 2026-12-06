
from pathlib import Path

documents_folder = Path(__file__).parent.parent / "documents"

chunk_size = 200
all_chunks = []

for file_path in documents_folder.glob("*.txt"):

    content = file_path.read_text(encoding="utf-8")

    access_level = "Unknown"
    tenant_id = "northwind"
    trust_level = "trusted"

    # Read document metadata
    for line in content.splitlines():

        if line.startswith("Access Level:"):
            access_level = line.split(":", 1)[1].strip()

        elif line.startswith("Tenant ID:"):
            tenant_id = line.split(":", 1)[1].strip().lower()

        elif line.startswith("Trust Level:"):
            trust_level = line.split(":", 1)[1].strip().lower()

    lines = [
        line.strip()
        for line in content.splitlines()
        if line.strip()
    ]

    chunks = []
    current_chunk = ""

    for line in lines:

        if len(line) > chunk_size:

            if current_chunk:
                chunks.append(current_chunk)
                current_chunk = ""

            chunks.append(line)
            continue

        if len(current_chunk) + len(line) + 1 <= chunk_size:

            current_chunk += ("\n" if current_chunk else "") + line

        else:

            if current_chunk:
                chunks.append(current_chunk)

            current_chunk = line

    if current_chunk:
        chunks.append(current_chunk)

    for chunk_number, chunk in enumerate(chunks, start=1):

        all_chunks.append({
            "chunk_id": f"{file_path.stem}_{chunk_number}",
            "text": chunk,
            "metadata": {
                "filename": file_path.name,
                "access_level": access_level,
                "tenant_id": tenant_id,
                "trust_level": trust_level
            }
        })


print("\n========== INGESTION RESULT ==========")
print("Total documents:", len(list(documents_folder.glob("*.txt"))))
print("Total chunks:", len(all_chunks))

for item in all_chunks:

    print("\nChunk ID:", item["chunk_id"])
    print("Filename:", item["metadata"]["filename"])
    print("Access Level:", item["metadata"]["access_level"])
    print("Tenant ID:", item["metadata"]["tenant_id"])
    print("Trust Level:", item["metadata"]["trust_level"])
    print("Text:", item["text"])
    print("-------------------------------------")
