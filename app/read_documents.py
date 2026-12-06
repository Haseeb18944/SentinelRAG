
from pathlib import Path

documents_folder = Path(__file__).parent.parent / "documents"

loaded_documents = []

for file_path in documents_folder.glob("*.txt"):
    content = file_path.read_text(encoding="utf-8")

    access_level = "Unknown"

    for line in content.splitlines():
        if line.startswith("Access Level:"):
            access_level = line.split(":", 1)[1].strip()
            break

    document = {
        "filename": file_path.name,
        "access_level": access_level,
        "content": content
    }

    loaded_documents.append(document)

print("\nTotal documents loaded:", len(loaded_documents))

for document in loaded_documents:
    print("\nFilename:", document["filename"])
    print("Access:", document["access_level"])
    print("Content length:", len(document["content"]), "characters")
