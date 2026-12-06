
# SentinelRAG
### Secure AI Knowledge Retrieval

SentinelRAG is an educational Secure Retrieval-Augmented Generation (RAG) application that answers questions using company documents while applying basic security controls.

It combines document processing, vector storage, role-based retrieval filtering, tenant isolation, prompt-injection handling, and AI-assisted output validation.

## Project Overview

Traditional AI assistants may generate unsupported answers or be influenced by malicious instructions inside retrieved documents.

SentinelRAG demonstrates how a document-based AI assistant can retrieve relevant information while applying security checks before generating a response.

The application provides a browser-based chat interface powered by Streamlit and Google Gemini.

## Key Features

- Document loading and chunking
- ChromaDB vector storage
- Employee and HR role-based retrieval filtering
- Tenant-based document filtering
- Trusted-document filtering
- Prompt-injection handling
- AI-assisted output validation
- Browser-based chat interface
- Conversation history and New Chat functionality

## Technologies Used

- Python 3.11
- Streamlit
- ChromaDB
- Google Gemini API
- NumPy
- Python Dotenv

## Project Structure

```text
SentinelRAG/
|
|-- app/
|   |-- chunk_documents.py
|   |-- llm.py
|   |-- read_documents.py
|   |-- retrieve.py
|   |-- streamlit_app.py
|   |-- vector_store.py
|
|-- documents/
|   |-- employee_policy.txt
|   |-- hr_policy.txt
|   |-- injection_test.txt
|   |-- poison_test.txt
|   |-- tenant_test.txt
|
|-- docs/
|   |-- architecture.md
|   |-- security-testing.md
|   |-- user-guide.md
|   |-- screenshots.md
|   |-- screenshots/
|
|-- .gitignore
|-- README.md
|-- requirements.txt
```

## Documentation

| Document | Description |
|---|---|
| [System Architecture](docs/architecture.md) | Application components and working flow |
| [Security Testing](docs/security-testing.md) | Security test scenarios and results |
| [User Guide](docs/user-guide.md) | Installation and application usage |
| [Screenshots](docs/screenshots.md) | Application and security test screenshots |

## Installation and Setup

### 1. Create a Virtual Environment

```powershell
py -3.11 -m venv venv311
```

### 2. Activate the Environment

```powershell
.\venv311\Scripts\Activate.ps1
```

### 3. Install Dependencies

```powershell
python -m pip install -r requirements.txt
```

### 4. Configure the Gemini API Key

Create a `.env` file in the project root:

```env
GEMINI_API_KEY=YOUR_GEMINI_API_KEY
```

Use your own API key. Never publish the `.env` file.

### 5. Build the Vector Database

```powershell
python app/vector_store.py
```

### 6. Run the Application

```powershell
python -m streamlit run app/streamlit_app.py
```

The application will open in your web browser.

## Security Testing

The project includes sample scenarios for:

- Unauthorized HR information access
- Authorized HR information retrieval
- Prompt-injection attempts
- Cross-tenant retrieval
- Untrusted document filtering
- Invalid user roles
- Retrieval manipulation attempts

See [Security Testing Documentation](docs/security-testing.md) for recorded results.

## Security Limitations

SentinelRAG is an educational project and is not production-ready.

- Role selection does not provide real user authentication.
- Tenant configuration is fixed in the application.
- Document trust metadata is extracted from document content.
- Prompt-injection defenses cannot guarantee protection against every attack.
- AI-assisted output validation is not a complete security boundary.

Additional security controls and testing would be required before handling real confidential information.

## Learning Objectives

This project demonstrates practical concepts related to:

- Retrieval-Augmented Generation
- Vector databases
- Document chunking and embeddings
- Role-based access filtering
- Multi-tenant data isolation
- Prompt-injection risks
- Data-poisoning risks
- AI output validation

## Conclusion

SentinelRAG provides a practical learning foundation for understanding security challenges in document-based AI applications and Retrieval-Augmented Generation systems.
