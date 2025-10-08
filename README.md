# Summarize-Pro

A professional, full-featured multimodal content summarization tool powered by advanced AI models. Transform any content into comprehensive summaries with interactive Q&A, keyword extraction, topic modeling, and professional export options.

## 🚀 Features

### Content Processing
- **Text Input**: Direct text copy/paste with real-time word counting
- **Document Upload**: PDF, DOCX, TXT files with drag & drop support (multiple files)
- **Web Articles**: URL-based content extraction and summarization
- **YouTube Videos**: Video transcript extraction and summarization

### AI-Powered Analysis
- **Advanced Summarization**: Multiple summary types (comprehensive, bullet points, story format)
- **Keyword Extraction**: KeyBERT-powered key term identification
- **Topic Modeling**: BERTopic analysis with interactive visualizations
- **Sentiment Analysis**: Multilingual sentiment detection
- **Interactive Q&A**: Context-aware question answering with conversation history

### Export & Sharing
- **Multiple Formats**: Export summaries as TXT, DOCX, or PDF
- **Audio Generation**: Text-to-speech for summary playback
- **Copy & Share**: Easy sharing with clipboard integration
- **Metadata Insights**: Compression ratios, reading time, word counts

### User Experience
- **Modern UI**: Clean, responsive SaaS-like design with Tailwind CSS
- **Dark/Light Mode**: Theme switching with system preference detection
- **Real-time Feedback**: Loading states, progress indicators, and toast notifications
- **Smooth Animations**: Framer Motion-powered transitions

## 🛠 Technology Stack

### Frontend
- **React 18** with **Vite** for fast development
- **Tailwind CSS** + **ShadCN UI** for modern styling
- **Zustand** for state management
- **Framer Motion** for animations
- **Axios** for API communication
- **React Router DOM** for navigation
- **Recharts** for data visualization

### Backend
- **FastAPI** for high-performance API
- **Python 3.8+** with virtual environment
- **Transformers** library for AI models
- **PyTorch** for model inference

### AI Models
- **google/flan-t5-xl** - Text summarization
- **facebook/bart-large-cnn** - Document summarization
- **google/pegasus-xsum** - URL content summarization
- **google/long-t5-tglobal-base** - Long content (YouTube) summarization
- **openai/whisper-base** - Audio transcription
- **facebook/mbart-large-50** - Multilingual summarization
- **deepset/roberta-base-squad2** - English Q&A
- **facebook/xlm-roberta-large-mlqa** - Multilingual Q&A
- **KeyBERT** - Keyword extraction
- **BERTopic** - Topic modeling
- **nlptown/bert-base-multilingual-uncased-sentiment** - Sentiment analysis

## 📦 Installation

### Prerequisites
- **Node.js 18+** and **npm/yarn**
- **Python 3.8+** and **pip**
- **Git**

### Backend Setup

1. **Clone the repository**
   ```bash
   git clone <repository-url>
   cd SummarizeProV2
   ```

2. **Create and activate virtual environment**
   ```bash
   cd backend
   python -m venv venv
   
   # Windows
   venv\Scripts\activate
   
   # macOS/Linux
   source venv/bin/activate
   ```

3. **Install Python dependencies**
   ```bash
   pip install -r requirements.txt
   ```

4. **Start the backend server**
   ```bash
   cd app
   python main.py
   ```
   
   The API will be available at `http://localhost:8000`
   - API Documentation: `http://localhost:8000/docs`
   - Health Check: `http://localhost:8000/health`

### Frontend Setup

1. **Install Node.js dependencies**
   ```bash
   cd frontend
   npm install
   ```

2. **Start the development server**
   ```bash
   npm run dev
   ```
   
   The frontend will be available at `http://localhost:3000`

## 🔧 Configuration

### Environment Variables

Create a `.env` file in the frontend directory:
```env
VITE_API_URL=http://localhost:8000/api/v1
```

### Model Configuration

The backend automatically downloads and caches AI models on first use. Initial startup may take several minutes for model downloads.

**System Requirements:**
- **RAM**: 8GB minimum, 16GB recommended
- **Storage**: 10GB free space for models
- **GPU**: Optional but recommended for faster inference

## 🚀 Usage

### Basic Workflow

1. **Select Content Type**: Choose from Text, Files, URL, or YouTube
2. **Input Content**: Provide your content through the selected method
3. **Configure Settings**: Adjust summary length and type preferences
4. **Generate Summary**: Click "Generate Summary" to process content
5. **Review Results**: Examine summary, keywords, topics, and sentiment
6. **Ask Questions**: Use the Q&A section for deeper insights
7. **Export Results**: Download summaries in your preferred format

### Advanced Features

#### Batch File Processing
Upload multiple documents simultaneously for combined analysis.

#### Conversational Q&A
Ask follow-up questions that maintain context from previous interactions.

#### Custom Summary Types
- **Comprehensive**: Detailed, paragraph-form summaries
- **Bullet Points**: Structured, easy-to-scan format
- **Story**: Narrative-style rewriting

#### Export Options
- **TXT**: Plain text format
- **DOCX**: Microsoft Word document with formatting
- **PDF**: Professional PDF with metadata tables
- **Audio**: MP3 files for listening on-the-go

## 🔌 API Endpoints

### Summarization
- `POST /api/v1/summarize/text` - Text summarization
- `POST /api/v1/summarize/document` - Document file summarization
- `POST /api/v1/summarize/url` - Web URL summarization
- `POST /api/v1/summarize/youtube` - YouTube video summarization
- `POST /api/v1/summarize/multilingual` - Multilingual text summarization

### Q&A
- `POST /api/v1/qa/ask` - Single question answering
- `POST /api/v1/qa/conversation` - Conversational Q&A
- `POST /api/v1/qa/batch` - Multiple questions at once
- `GET /api/v1/qa/suggested-questions` - Generate suggested questions

### Export
- `POST /api/v1/export/txt` - Export as TXT
- `POST /api/v1/export/docx` - Export as DOCX
- `POST /api/v1/export/pdf` - Export as PDF
- `POST /api/v1/tts/generate` - Generate audio
- `GET /api/v1/tts/languages` - Supported TTS languages

### Utility
- `GET /health` - Health check
- `GET /` - API information

## 🧪 Development

### Project Structure
```
SummarizeProV2/
├── backend/
│   ├── app/
│   │   ├── main.py              # FastAPI application
│   │   ├── routes/              # API route handlers
│   │   │   ├── summarize.py     # Summarization endpoints
│   │   │   ├── qa.py            # Q&A endpoints
│   │   │   └── export.py        # Export endpoints
│   │   └── services/            # Business logic
│   │       ├── model_manager.py # AI model management
│   │       └── content_processor.py # Content processing
│   ├── requirements.txt         # Python dependencies
│   └── venv/                    # Virtual environment
├── frontend/
│   ├── src/
│   │   ├── components/          # React components
│   │   │   ├── ui/              # Base UI components
│   │   │   ├── input/           # Input components
│   │   │   ├── sections/        # Main sections
│   │   │   └── visualization/   # Charts and graphs
│   │   ├── pages/               # Page components
│   │   ├── store/               # Zustand state management
│   │   ├── api/                 # API client
│   │   └── lib/                 # Utilities
│   ├── package.json             # Node.js dependencies
│   └── vite.config.js           # Vite configuration
└── README.md                    # This file
```

### Adding New Features

1. **Backend**: Add new routes in `backend/app/routes/`
2. **Frontend**: Create components in `frontend/src/components/`
3. **State**: Update Zustand store in `frontend/src/store/`
4. **API**: Add client methods in `frontend/src/api/client.js`

### Testing

```bash
# Backend testing
cd backend
python -m pytest

# Frontend testing
cd frontend
npm test
```

## 🤝 Contributing

1. Fork the repository
2. Create a feature branch (`git checkout -b feature/amazing-feature`)
3. Commit your changes (`git commit -m 'Add amazing feature'`)
4. Push to the branch (`git push origin feature/amazing-feature`)
5. Open a Pull Request

## 📄 License

This project is licensed under the MIT License - see the [LICENSE](LICENSE) file for details.

## 🙏 Acknowledgments

- **Hugging Face** for providing the transformer models
- **OpenAI** for Whisper speech recognition
- **Google** for FLAN-T5 and other language models
- **Facebook/Meta** for BART and multilingual models
- **The open-source community** for the amazing tools and libraries

## 📞 Support

For support, questions, or feature requests:
- Create an issue on GitHub
- Email: contact@summarize-pro.com
- Documentation: [API Docs](http://localhost:8000/docs)

---

**Built with ❤️ for the AI community**
