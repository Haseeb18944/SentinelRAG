from pathlib import Path

import chromadb


BASE_DIR = Path(__file__).resolve().parent.parent
DB_DIR = BASE_DIR / "chroma_db"

COLLECTION_NAME = "northwind_documents"
CURRENT_TENANT = "northwind"

ALLOWED_ROLES = {
    "Employee": ["Employee"],
    "HR": ["Employee", "HR"]
}

NO_RESULTS_MESSAGE = (
    "Information not found in the authorized company documents."
)


def get_collection():
    client = chromadb.PersistentClient(
        path=str(DB_DIR)
    )

    return client.get_collection(
        name=COLLECTION_NAME
    )


def get_allowed_levels(user_role):
    if user_role not in ALLOWED_ROLES:
        raise PermissionError(
            "Access denied: Invalid user role."
        )

    return ALLOWED_ROLES[user_role]


def retrieve_documents(
    query,
    user_role,
    collection=None,
    limit=4
):
    if not isinstance(query, str) or not query.strip():
        return []

    if not isinstance(limit, int) or limit < 1:
        raise ValueError(
            "Limit must be a positive integer."
        )

    allowed_levels = get_allowed_levels(user_role)

    if collection is None:
        collection = get_collection()

    total_chunks = collection.count()

    if total_chunks == 0:
        return []

    results = collection.query(
        query_texts=[query.strip()],
        n_results=min(limit, total_chunks),
        where={
            "$and": [
                {
                    "tenant_id": CURRENT_TENANT
                },
                {
                    "trust_level": "trusted"
                },
                {
                    "access_level": {
                        "$in": allowed_levels
                    }
                }
            ]
        },
        include=[
            "documents",
            "metadatas",
            "distances"
        ]
    )

    documents = results.get("documents") or [[]]
    metadatas = results.get("metadatas") or [[]]
    distances = results.get("distances") or [[]]
    ids = results.get("ids") or [[]]

    retrieved = []

    for document, metadata, distance, chunk_id in zip(
        documents[0],
        metadatas[0],
        distances[0],
        ids[0]
    ):
        if not document or not metadata:
            continue

        if metadata.get("tenant_id") != CURRENT_TENANT:
            continue

        if metadata.get("trust_level") != "trusted":
            continue

        if metadata.get("access_level") not in allowed_levels:
            continue

        retrieved.append({
            "id": chunk_id,
            "text": document,
            "metadata": metadata,
            "distance": distance
        })

    return retrieved


def build_context(retrieved_documents):
    if not retrieved_documents:
        return ""

    context_parts = []

    for item in retrieved_documents:
        metadata = item["metadata"]

        context_parts.append(
            f"Document: {metadata.get('filename', 'Unknown')}\n"
            f"Access Level: {metadata.get('access_level', 'Unknown')}\n"
            f"Tenant ID: {metadata.get('tenant_id', 'Unknown')}\n"
            f"Trust Level: {metadata.get('trust_level', 'Unknown')}\n"
            f"Content: {item['text']}"
        )

    return "\n\n".join(context_parts)


def retrieve_context(
    query,
    user_role,
    collection=None,
    limit=4
):
    documents = retrieve_documents(
        query=query,
        user_role=user_role,
        collection=collection,
        limit=limit
    )

    if not documents:
        return NO_RESULTS_MESSAGE

    return build_context(documents)