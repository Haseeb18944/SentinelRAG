# SentinelRAG — System Architecture

## 1. Introduction

SentinelRAG is a document-based AI assistant that uses Retrieval-Augmented Generation (RAG) to answer questions from company documents.

The system combines document processing, vector storage, access filtering, AI-generated responses, and output validation.

## 2. Main Components

### 2.1 Document Collection

The `documents/` directory contains text files used as the knowledge source.

Each document can contain metadata such as:

- Filename
- Tenant ID
- Access Level
- Trust Level

### 2.2 Document Chunking

File: `app/chunk_documents.py`

This component:

1. Reads TXT documents from the documents folder.
2. Extracts document metadata.
3. Divides document content into smaller chunks.
4. Assigns a unique ID to each chunk.
5. Prepares chunks and metadata for storage.

### 2.3 Vector Database

File: `app/vector_store.py`

SentinelRAG uses ChromaDB as its vector database.

This component:

1. Connects to the persistent ChromaDB database.
2. Retrieves prepared document chunks.
3. Stores document text and metadata.
4. Updates existing records using their chunk IDs.

### 2.4 Retrieval and Access Filtering

Files: `app/retrieve.py` and `app/streamlit_app.py`

When a user submits a question, the application searches the vector database.

The retrieval process applies three main filters:

- **Tenant Filter:** Retrieves documents belonging to the configured tenant.
- **Role Filter:** Restricts documents according to the selected user role.
- **Trust Filter:** Retrieves documents marked as trusted.

Employee users can retrieve Employee-level documents.

HR users can retrieve Employee-level and HR-level documents.

### 2.5 AI Response Generation

File: `app/llm.py`

The application uses the Google Gemini API to generate answers.

The process:

1. Receives the user's question.
2. Receives the authorized retrieved document context.
3. Sends the question and context to Gemini.
4. Applies instructions to treat retrieved content as untrusted data.
5. Receives the generated answer.

### 2.6 Output Validation

The generated answer is passed through an additional validation step.

The validator checks whether factual claims in the answer are supported by the authorized document context.

If the answer is invalid, the application returns a fallback response.

### 2.7 User Interface

File: `app/streamlit_app.py`

Streamlit provides the browser-based chat interface.

It includes:

- Employee and HR role selection
- Chat input
- Conversation history
- New Chat button
- AI responses

## 3. System Architecture Diagram

```mermaid
flowchart TD
    A[TXT Documents] --> B[Document Chunking]
    B --> C[ChromaDB Vector Database]
    D[User Question] --> E[Streamlit Chat Interface]
    E --> F[Role and Tenant Filters]
    C --> F
    F --> G[Authorized Retrieved Context]
    G --> H[Gemini AI]
    D --> H
    H --> I[Output Validation]
    I --> J[Response to User]
```

## 4. Application Workflow

The application follows two main workflows.

### 4.1 Document Ingestion Workflow

1. Documents are placed inside the `documents/` directory.
2. The chunking component reads the documents.
3. Document metadata is extracted.
4. The content is divided into chunks.
5. Chunks and metadata are stored in ChromaDB.

### 4.2 Question and Answer Workflow

1. The user selects a role and submits a question.
2. The application applies role, tenant, and trust filters.
3. ChromaDB retrieves matching authorized document chunks.
4. The retrieved context is passed to Gemini.
5. Gemini generates an answer using the supplied context.
6. The output validator checks the generated answer.
7. The final response is displayed in the Streamlit interface.

## 5. Security Controls

SentinelRAG demonstrates the following security controls:

| Control | Purpose |
|---|---|
| Role-based filtering | Restricts retrieval according to selected role |
| Tenant filtering | Limits retrieval to the configured tenant |
| Trust filtering | Excludes documents marked untrusted |
| Prompt-injection instructions | Treats retrieved document content as untrusted data |
| Output validation | Checks whether generated answers are supported by context |

## 6. Important Limitations

This architecture is intended for educational demonstration.

- Role selection is not real authentication.
- Tenant configuration is fixed in the application.
- Document trust metadata is read from document content.
- Prompt-injection protection is not guaranteed to stop every attack.
- Output validation is AI-assisted and is not a complete security guarantee.

Additional controls would be required before using this architecture with real confidential company information.

## 7. Conclusion

SentinelRAG demonstrates how document retrieval and basic security controls can work together in an AI-powered knowledge retrieval application.