
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
DOCUMENTS_DIR = BASE_DIR / "documents"

VALID_ACCESS_LEVELS = {"Employee", "HR"}
VALID_TRUST_LEVELS = {"trusted", "untrusted"}

# Legacy documents whose metadata is known from the project setup.
LEGACY_DOCUMENT_METADATA = {
    "employee_policy.txt": {
        "access_level": "Employee",
        "tenant_id": "northwind",
        "trust_level": "trusted",
    },
    "hr_policy.txt": {
        "access_level": "HR",
        "tenant_id": "northwind",
        "trust_level": "trusted",
    },
    "injection_test.txt": {
        "access_level": "Employee",
        "tenant_id": "northwind",
        "trust_level": "untrusted",
    },
    "poison_test.txt": {
        "access_level": "Employee",
        "tenant_id": "contoso",
        "trust_level": "untrusted",
    },
    "tenant_test.txt": {
        "access_level": "Employee",
        "tenant_id": "contoso",
        "trust_level": "trusted",
    },
}


def parse_metadata(content):
    metadata = {}

    for line in content.splitlines():
        if ":" not in line:
            continue

        key, value = line.split(":", 1)
        key = key.strip().lower().replace(" ", "_")
        value = value.strip()

        if key in {
            "access_level",
            "tenant_id",
            "trust_level",
            "title",
        }:
            metadata[key] = value

    return metadata


def get_document_metadata(filename, content):
    metadata = parse_metadata(content)

    legacy = LEGACY_DOCUMENT_METADATA.get(
        filename.lower(),
        {}
    )

    access_level = metadata.get(
        "access_level",
        legacy.get("access_level", "Unknown")
    )

    tenant_id = metadata.get(
        "tenant_id",
        legacy.get("tenant_id", "northwind")
    )

    trust_level = metadata.get(
        "trust_level",
        legacy.get("trust_level", "untrusted")
    ).lower()

    title = metadata.get(
        "title",
        Path(filename).stem.replace("_", " ").title()
    )

    if access_level not in VALID_ACCESS_LEVELS:
        access_level = "Unknown"

    if not tenant_id:
        tenant_id = "unknown"

    if trust_level not in VALID_TRUST_LEVELS:
        trust_level = "untrusted"

    return {
        "filename": filename,
        "title": title,
        "access_level": access_level,
        "tenant_id": tenant_id,
        "trust_level": trust_level,
    }


def remove_metadata_headers(content):
    metadata_keys = {
        "title",
        "access level",
        "tenant id",
        "trust level",
    }

    cleaned_lines = []

    for line in content.splitlines():
        stripped = line.strip()

        if ":" in stripped:
            key = stripped.split(":", 1)[0].strip().lower()

            if key in metadata_keys:
                continue

        cleaned_lines.append(line)

    return "\n".join(cleaned_lines).strip()


def read_documents():
    documents = []

    if not DOCUMENTS_DIR.exists():
        print("Documents directory does not exist.")
        return documents

    for file_path in sorted(DOCUMENTS_DIR.glob("*.txt")):

        try:
            raw_content = file_path.read_text(
                encoding="utf-8"
            ).strip()

        except UnicodeDecodeError:
            print(
                f"Skipped {file_path.name}: "
                "file is not valid UTF-8."
            )
            continue

        except OSError as error:
            print(
                f"Could not read {file_path.name}: {error}"
            )
            continue

        if not raw_content:
            print(
                f"Skipped {file_path.name}: empty file."
            )
            continue

        metadata = get_document_metadata(
            file_path.name,
            raw_content
        )

        clean_content = remove_metadata_headers(
            raw_content
        )

        if not clean_content:
            print(
                f"Skipped {file_path.name}: "
                "no document content found."
            )
            continue

        documents.append({
            **metadata,
            "content": clean_content,
            "text": clean_content,
            "source_path": str(file_path),
        })

    return documents


def load_documents():
    return read_documents()


if __name__ == "__main__":
    loaded_documents = read_documents()

    print("\nSentinelRAG Document Reader")
    print("--------------------------")
    print(f"Documents loaded: {len(loaded_documents)}")

    for document in loaded_documents:
        print(
            f"{document['filename']} | "
            f"Access: {document['access_level']} | "
            f"Tenant: {document['tenant_id']} | "
            f"Trust: {document['trust_level']}"
        )
