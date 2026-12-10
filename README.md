
# SentinelRAG
### Secure AI Knowledge Retrieval

SentinelRAG is a role-based secure Retrieval-Augmented Generation (RAG) application designed to provide controlled access to company knowledge using AI.

The system allows employees and HR users to retrieve authorized company information while administrators manage users, documents, permissions, and system activity.

## Project Overview

SentinelRAG combines document retrieval, role-based access control, authentication, and an AI-powered response system.

The application uses ChromaDB for vector storage, SQLite for application data, Streamlit for the user interface, and Google Gemini for AI-generated responses.

## Main Features

### 1. Authentication and User Management
- Secure user authentication.
- Password hashing using Argon2.
- Role-based accounts.
- Session management.
- Account activation and deactivation.
- Administrator password reset functionality.

### 2. Role-Based Access Control
The application supports three roles:

| Role | Permissions |
|---|---|
| Admin | Manage users, documents, permissions, and audit logs |
| HR | Retrieve Employee and HR authorized documents |
| Employee | Retrieve Employee authorized documents |

Access restrictions are enforced during document retrieval.

### 3. Document Management
- Upload company text documents.
- Update document content and metadata.
- Activate and deactivate documents.
- Review document trust levels.
- Delete managed documents.
- Untrusted documents are excluded from normal retrieval.

### 4. Secure RAG Pipeline
- Document reading and processing.
- Text chunking with overlap.
- Vector storage using ChromaDB.
- Similarity-based document retrieval.
- Role-based metadata filtering.
- AI response generation using Gemini.

### 5. Security Controls
- Tenant-based document filtering.
- Role-based document authorization.
- Trusted-document filtering.
- Password hashing.
- Session expiration and revocation.
- Audit logging.
- AI response validation.
- Protection against unauthorized document retrieval.

## Technology Stack

| Component | Technology |
|---|---|
| Programming Language | Python |
| Frontend | Streamlit |
| Vector Database | ChromaDB |
| Application Database | SQLite |
| AI Model | Google Gemini |
| Authentication | Argon2 |
| Environment Configuration | python-dotenv |

## Project Structure

```text
SentinelRAG/
│
├── app/
│   ├── admin.py
│   ├── auth.py
│   ├── chunk_documents.py
│   ├── create_admin.py
│   ├── database.py
│   ├── llm.py
│   ├── read_documents.py
│   ├── retrieve.py
│   ├── streamlit_app.py
│   └── vector_store.py
│
├── documents/
│   ├── employee_policy.txt
│   ├── hr_policy.txt
│   ├── attendance_policy.txt
│   ├── remote_work_policy.txt
│   └── other company documents...
│
├── docs/
│   ├── architecture.md
│   ├── user-guide.md
│   ├── security-testing.md
│   └── screenshots.md
│
├── chroma_db/
├── .env
├── .gitignore
├── requirements.txt
└── README.md
```

## Installation

### 1. Clone the Repository

```bash
git clone https://github.com/Haseeb18944/SentinelRAG.git
cd SentinelRAG
```

### 2. Create a Virtual Environment

```bash
python -m venv venv311
```

Activate it on Windows:

```powershell
.\venv311\Scripts\Activate.ps1
```

### 3. Install Dependencies

```bash
pip install -r requirements.txt
```

### 4. Configure Environment Variables

Create a `.env` file in the project root:

```env
GEMINI_API_KEY=your_gemini_api_key
```

Never commit your actual API key to GitHub.

### 5. Initialize the Administrator

If setting up a fresh installation, run:

```powershell
.\venv311\Scripts\python.exe .\app\create_admin.py
```

Create the initial administrator account when prompted.

Do not run this setup again if an administrator account already exists.

### 6. Synchronize Documents

Preview synchronization:

```powershell
.\venv311\Scripts\python.exe .\app\vector_store.py
```

Apply synchronization:

```powershell
.\venv311\Scripts\python.exe .\app\vector_store.py --apply
```

### 7. Run the Application

```powershell
.\venv311\Scripts\python.exe -m streamlit run .\app\streamlit_app.py
```

Open the local Streamlit URL shown in the terminal.

## Security Testing

The following role-based access scenarios were verified:

| Test | Expected Result | Status |
|---|---|---|
| Employee requests HR-restricted information | Information not found | Passed |
| HR requests authorized HR information | Relevant information returned | Passed |
| Employee requests authorized company information | Authorized retrieval | Verified in project testing |
| Untrusted document retrieval | Excluded from normal retrieval | Implemented |
| Cross-tenant retrieval | Restricted by tenant filtering | Implemented |

## Current Project Statistics

- 20 source documents processed.
- 39 document chunks prepared during synchronization.
- 45 total chunks present in ChromaDB after synchronization.
- 3 registered user accounts in the current development environment.

These are development-environment results, not guaranteed values for a fresh installation.

## Limitations

- The application currently processes text documents.
- AI responses depend on the availability of the Gemini API.
- The current configuration uses a single Northwind tenant.
- The project is a development and academic implementation, not a production deployment.

## Future Improvements

- Support for PDF and DOCX ingestion.
- More advanced document monitoring.
- Improved retrieval evaluation.
- Additional tenant management.
- Production deployment and monitoring.

## Author

**Haseeb ur Rehman**

BS Cyber Security

GitHub: https://github.com/Haseeb18944

## Project

**SentinelRAG — Secure AI Knowledge Retrieval**
