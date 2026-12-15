# Expense Tracker, RAG & Weather CLI Assistant (`Ai.py`)

A Python CLI assistant powered by Google Gemini (`gemini-3.5-flash-lite`) with function calling that combines:
- **Expense Tracker Integration** connected to a local REST backend (`login`, `add_expense`, `get_expense`) with token-based authorization and currency formatting rules
- **Live Weather Lookup** using the Open-Meteo Geocoding and Forecast APIs

---

## Features

- **Document Q&A (RAG):** Extracts text page-by-page from a PDF, splits text into overlapping word chunks, scores chunks by token overlap, and retrieves relevant context for Gemini.
- **Expense Management Tools:** Logs in to store a session token, adds expenses via `POST /at`, and fetches expenses via `GET /` with consistent currency symbol handling.
- **Weather Tool:** Resolves city coordinates via Open-Meteo and fetches current temperature, wind speed, and precipitation probability.
- **Backend Control:** Request and model/expense operations are coordinated through the backend in `expense.py`.
- **Interactive CLI Loop:** Maintains multi-turn conversation history (`messages`) until the user types `exit` or `quit`.

---

## Before Use

> **Important Note on Registration & Account Actions:**  
> The model/assistant **cannot** perform user registration, account deletion, or account updates. Before using the assistant features, start the server and register your account directly via the registration API endpoint (for example, sending a JSON request in **Postman**).
> The backend already includes registration, login, add, update, show, delete, account deletion, and refresh token support, but the AI assistant can only access **add** and **show** to keep user data safe.
> 


### PDF Input & RAG Lookup (`Ai.py`)

This line expects the PDF filename (such as `creaty.pdf`) to exist in the folder—if the file does not exist, it will raise an error:

![Code line expecting the PDF filename; throws an error if the PDF does not exist](assets/creaty-rag-code.jpeg)

---

## Project Structure

```text
.
├── assets/
│   └── creaty-rag-code.jpeg   # Documentation screenshot for README
├── Ai.py                      # Main CLI assistant, RAG helpers, API tools, and chat loop
├── creaty.pdf                 # Sample PDF used by chunk_cnt_retrieve (replace with your own PDF)
├── expense.py              # Backend logic controlling model/API & expense requests
├── .env                       # Local environment variables (not committed to Git)
└── README.md
```

---

## Requirements

Install the required Python packages in your virtual environment:

```bash
pip install requests python-dotenv google-genai pypdf
```

---

## Configuration

1. Create a `.env` file in the project root and add your Gemini API key:

```env
gemini_api_key=YOUR_GEMINI_API_KEY
```

2. Ensure your local expense tracker backend is running on `http://127.0.0.1:5000` (update `base_url` in `Ai.py` if your backend runs on a different host or port).

3. Update the default PDF filename in `chunk_cnt_retrieve` if you want to query a different file than `creaty.pdf`.

---

## Usage

Run the assistant from your terminal:

```bash
python Ai.py
```

Example interactions inside the chat loop:
- Ask questions about your PDF document (e.g., `What is Creaty?`)
- Log in and track expenses (add items with or without a currency sign, and choose your preferred currency sign before viewing expenses)
- Check live weather (e.g., `today kolkata weather`)
- Type `exit` or `quit` to end the session

---

## Notes & Limitations

- `creaty.pdf` is included as a sample/demo PDF so the RAG workflow can be tested out of the box.
- Retrieval currently uses lexical word-set overlap rather than vector embeddings, which works well for straightforward keyword matching but is basic for semantic search.
