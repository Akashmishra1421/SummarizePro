# 📝 SummarizePro

SummarizePro is an AI-powered app that turns long content (articles, PDFs, web pages, and videos) into short, easy-to-read summaries. It helps reduce reading time and makes it easier to understand complex or lengthy material.

---

## 📌 Introduction

SummarizePro is a user-friendly summarization tool built with modern NLP models to handle different types of inputs like text, documents, URLs, and YouTube links. It focuses on giving clear, concise, and configurable summaries so users can quickly get the main ideas without reading everything line by line.

---

## ✨ Features

- Summarize plain text that you type or paste into the app
- Upload and summarize documents (PDF, DOCX, TXT)
- Enter a web URL and generate a summary of the page content
- Provide a YouTube URL, automatically extract the transcript, and generate a summary of the video content
- Support for multiple languages using multilingual transformer models
- Options to control summary length and style (short, detailed, bullet-style, etc.)
- Extra insights like keywords, topics, Q&A, and audio summaries for some outputs

---

## 🛠️ Tech Stack

**Backend:**
- Python, FastAPI
- Transformer models: BART-Large-CNN, Pegasus-XSUM, Long-T5, mBART, etc.
- NLP add-ons: KeyBERT (keywords), BERTopic (topic modeling), RoBERTa QA model, gTTS (audio summaries)

**Frontend:**
- React, TypeScript, Vite
- TailwindCSS for a responsive and clean interface

---

## 📁 Project Structure

```
SummarizePro/
├── backend/              # FastAPI Backend
│   ├── app/
│   │   ├── config/      # Settings & logging
│   │   ├── routes/      # API endpoints
│   │   ├── services/    # AI models, pipelines, NLP tools
│   │   └── main.py      # App entry point
│   └── requirements.txt
│
├── frontend/             # React + TypeScript Frontend
│   ├── src/
│   │   ├── components/  # UI components
│   │   ├── lib/         # API & utilities
│   │   ├── store/       # State management
│   │   └── pages/       # App pages
│   └── package.json
│
└── docs/                 # Documentation
```

**Key Components:**
- **Backend Services**: BART, Pegasus, Long-T5, mBART models + KeyBERT, BERTopic, QA engine
- **Frontend**: Modern React with TypeScript, Vite, and TailwindCSS
- **API Routes**: Text, Document, URL summarization + Q&A and Export endpoints

---

## 🚀 Getting Started

### Prerequisites

Before you begin, ensure you have the following installed:

- **Python 3.9+** - [Download here](https://www.python.org/downloads/)
- **Node.js 18+** - [Download here](https://nodejs.org/)
- **Git** - [Download here](https://git-scm.com/)

### 1. Clone the Repository

```bash
git clone https://github.com/Akashmishra1421/SummarizePro.git
cd SummarizePro
```

---

## 🐍 Backend Setup

### 2. Go to Backend Folder

```bash
cd backend
```

### 3. Create and Activate Virtual Environment

**Linux / macOS:**
```bash
python -m venv venv
source venv/bin/activate
```

**Windows:**
```bash
python -m venv venv
venv\Scripts\activate
```

### 4. Install Python Dependencies

```bash
pip install -r requirements.txt
```

### 5. Configure Environment Variables

```bash
cp .env.example .env
```

Open `.env` and update values if needed (port, host, model names, limits, etc.).

### 6. Run the Backend Server

```bash
python -m uvicorn app.main:app --reload
```

✅ **Backend URL:** http://localhost:8000  
📚 **API Docs:** http://localhost:8000/docs

---

## ⚛️ Frontend Setup

### 7. Go to Frontend Folder

In a new terminal:

```bash
cd SummarizePro/frontend
```

### 8. Install Frontend Dependencies

```bash
npm install
```

### 9. Configure Frontend Environment

```bash
cp .env.example .env
```

Set the API URL, for example:

```
VITE_API_URL=http://localhost:8000
```

### 10. Run the Frontend

```bash
npm run dev
```

✅ **Frontend URL:** http://localhost:3000

---

## 🧑‍💻 How to Use

1. Open **http://localhost:3000** in your browser

2. Choose what you want to summarize:
   - Text input
   - Document upload
   - Web URL
   - YouTube link

3. For YouTube, paste the video URL; the system will fetch the transcript and then generate a summary from it automatically

4. Provide the content and select your preferred summary options (length, style, format)

5. Click the summarize button to generate the summary and view any extra insights like keywords or topics

---

## 📚 API Documentation

Once the backend is running, you can access the interactive API documentation at:

- **Swagger UI**: http://localhost:8000/docs
- **ReDoc**: http://localhost:8000/redoc

---

## ⚠️ Troubleshooting

**Common Issues:**

| Issue | Solution |
|-------|----------|
| Models downloading slowly | First run downloads large AI models (1-2 GB). Be patient. |
| Port already in use | Change port in `.env` or stop other services using ports 8000/3000 |
| Module not found | Make sure virtual environment is activated |
| CORS errors | Ensure both backend and frontend are running |
| Out of memory | Close other applications or use smaller models |

**Need Help?**
- Check the [docs](./docs) folder for detailed documentation
- Open an issue on [GitHub](https://github.com/Akashmishra1421/SummarizePro/issues)

---

## 🤝 Contributing

Contributions are welcome! Please feel free to submit a Pull Request.

---

## 📄 License

This project is licensed under the MIT License.

---

<div align="center">

### 🌟 Star this repo if you find it helpful!

**SummarizePro** - Powered by AI & Transformer Models

</div>
