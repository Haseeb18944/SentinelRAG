
import chromadb
from pathlib import Path
from llm import generate_answer

# Project paths
BASE_DIR = Path(__file__).resolve().parent.parent
DB_DIR = BASE_DIR / "chroma_db"

# Server-controlled tenant
CURRENT_TENANT = "northwind"

# ChromaDB connection
client = chromadb.PersistentClient(path=str(DB_DIR))

collection = client.get_collection(
    name="northwind_documents"
)


def retrieve_documents(query, user_role, number_of_results=4):

    if user_role == "HR":
        allowed_levels = ["Employee", "HR"]

    elif user_role == "Employee":
        allowed_levels = ["Employee"]

    else:
        print("Access denied: Invalid user role.")
        return

    total_chunks = collection.count()

    if total_chunks == 0:
        print("No documents found.")
        return

    results = collection.query(
        query_texts=[query],
        n_results=min(number_of_results, total_chunks),
        where={
            "$and": [
                {"tenant_id": CURRENT_TENANT},
                {"trust_level": "trusted"},
                {"access_level": {"$in": allowed_levels}}
            ]
        }
    )

    documents = results["documents"][0]
    metadatas = results["metadatas"][0]

    if not documents:
        print("No relevant authorized trusted documents found.")
        return

    context_parts = []

    print("\n========== RETRIEVED DOCUMENTS ==========")

    for document, metadata in zip(documents, metadatas):

        print("\nFilename:", metadata["filename"])
        print("Access Level:", metadata["access_level"])
        print("Tenant ID:", metadata["tenant_id"])
        print("Trust Level:", metadata["trust_level"])
        print("Content:", document)

        context_parts.append(
            f"Document: {metadata['filename']}\n"
            f"Access Level: {metadata['access_level']}\n"
            f"Tenant ID: {metadata['tenant_id']}\n"
            f"Trust Level: {metadata['trust_level']}\n"
            f"Content: {document}"
        )

    context = "\n\n".join(context_parts)

    answer = generate_answer(query, context)

    print("\n========== SECURE RAG RESPONSE ==========")
    print("User Role:", user_role)
    print("Tenant:", CURRENT_TENANT)
    print("Question:", query)
    print("\nAI Answer:", answer)


if __name__ == "__main__":

    user_role = input("Enter your role (Employee/HR): ").strip()
    user_question = input("Enter your question: ").strip()

    retrieve_documents(user_question, user_role)
