# SentinelRAG — User Guide

## 1. Introduction

This guide explains how to install, start, and use SentinelRAG.

SentinelRAG provides a browser-based chat interface for asking questions about company documents.

## 2. Requirements

Before running the application, make sure you have:

- Windows operating system
- Python 3.11
- Visual Studio Code
- Required Python packages
- A valid Google Gemini API key

## 3. Project Setup

### Step 1: Open the Project

Open the SentinelRAG project folder in Visual Studio Code.

### Step 2: Activate the Virtual Environment

Open the VS Code terminal and run:

```powershell
.\venv311\Scripts\Activate.ps1
```

### Step 3: Install Dependencies

Run:

```powershell
python -m pip install -r requirements.txt
```

### Step 4: Configure the API Key

Make sure the project root contains a `.env` file with:

```env
GEMINI_API_KEY=YOUR_GEMINI_API_KEY
```

Never share or publish your actual API key.

### Step 5: Prepare the Vector Database

Run:

```powershell
python app/vector_store.py
```

This processes the documents and stores their chunks and metadata in ChromaDB.

## 4. Starting the Application

Run:

```powershell
python -m streamlit run app/streamlit_app.py
```

The application opens in a web browser.

## 5. Using the Chat Interface

### Selecting a Role

The sidebar provides two role options:

- Employee
- HR

The selected role determines which document access levels are included in retrieval.

**Note:** Role selection is for educational demonstration and does not provide real user authentication.

### Asking Questions

1. Open the SentinelRAG browser interface.
2. Select Employee or HR.
3. Enter a question in the chat input.
4. Wait while the application searches authorized documents.
5. Read the generated response.

### Starting a New Conversation

Click the **New Chat** button in the sidebar to clear the current conversation history.

### Changing Roles

Select another role from the sidebar. The application clears the existing chat history when the role changes.

## 6. Example Questions

**Employee role:**

- How can employees request annual leave?
- What are the general workplace policies?

**HR role:**

- Who manages employee records?
- Who can access confidential employee information?

Answers depend on the content available in the configured documents.

## 7. Stopping the Application

Return to the VS Code terminal and press:

`Ctrl + C`

This stops the Streamlit application.

## 8. Troubleshooting

### Application Does Not Start

Check that the virtual environment is activated and dependencies are installed.

### Gemini API Error

Check that the `.env` file exists and contains a valid API key.

Do not paste your API key into screenshots or public repositories.

### No Information Found

The requested information may not exist in the retrieved authorized documents. Check the document content, tenant, access level, and trust metadata.

## 9. Conclusion

This guide provides the basic steps for setting up and using SentinelRAG as a local document-based AI assistant.