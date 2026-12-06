
import streamlit as st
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
collection = client.get_collection(name="northwind_documents")

# Page setup
st.set_page_config(
    page_title="SentinelRAG",
    page_icon="🛡️",
    layout="centered"
)

# Initialize chat history
if "messages" not in st.session_state:
    st.session_state.messages = []

if "active_role" not in st.session_state:
    st.session_state.active_role = "Employee"


def new_chat():
    st.session_state.messages = []


# Header
st.title("🛡️ SentinelRAG")
st.caption("Secure AI Knowledge Retrieval")

# Sidebar
with st.sidebar:
    st.header("SentinelRAG Settings")

    user_role = st.selectbox(
        "Select your role",
        ["Employee", "HR"],
        key="role_selector"
    )

    if user_role != st.session_state.active_role:
        st.session_state.messages = []
        st.session_state.active_role = user_role

    st.button(
        "＋ New Chat",
        use_container_width=True,
        on_click=new_chat
    )

    st.divider()

    st.write("**Current Role:**", user_role)
    st.write("**Current Tenant:**", CURRENT_TENANT)

    st.caption(
        "AI-powered answers from authorized company documents."
    )


# Display previous messages
for message in st.session_state.messages:
    with st.chat_message(message["role"]):
        st.markdown(message["content"])


# Chat input
question = st.chat_input("Ask SentinelRAG a question...")

if question:

    st.session_state.messages.append({
        "role": "user",
        "content": question
    })

    with st.chat_message("user"):
        st.markdown(question)

    # Role-based permissions
    if user_role == "HR":
        allowed_levels = ["Employee", "HR"]
    else:
        allowed_levels = ["Employee"]

    with st.chat_message("assistant"):

        with st.spinner("Searching authorized documents..."):

            try:
                total_chunks = collection.count()

                if total_chunks == 0:
                    answer = "No documents are available."

                else:
                    results = collection.query(
                        query_texts=[question],
                        n_results=min(4, total_chunks),
                        where={
                            "$and": [
                                {"tenant_id": CURRENT_TENANT},
                                {"trust_level": "trusted"},
                                {
                                    "access_level": {
                                        "$in": allowed_levels
                                    }
                                }
                            ]
                        }
                    )

                    documents = results["documents"][0]
                    metadatas = results["metadatas"][0]

                    if not documents:
                        answer = (
                            "Information not found in the provided documents."
                        )

                    else:
                        context_parts = []

                        for document, metadata in zip(
                            documents, metadatas
                        ):
                            context_parts.append(
                                f"Document: {metadata['filename']}\n"
                                f"Access Level: {metadata['access_level']}\n"
                                f"Tenant ID: {metadata['tenant_id']}\n"
                                f"Trust Level: {metadata['trust_level']}\n"
                                f"Content: {document}"
                            )

                        context = "\n\n".join(context_parts)

                        answer = generate_answer(
                            question,
                            context
                        )

                st.markdown(answer)

                st.session_state.messages.append({
                    "role": "assistant",
                    "content": answer
                })

            except Exception as error:
                answer = f"An error occurred: {error}"
                st.error(answer)

                st.session_state.messages.append({
                    "role": "assistant",
                    "content": answer
                })
