# Code Review AI - Complete Setup Guide

## Architecture

- **Frontend**: Next.js (React) - `d:/code review/code-review-web`
- **Backend**: FastAPI (Python) - `d:/code review/backend`
- **AI Engine**: Ollama (Local LLM)

## Setup Instructions

### 1. Install Ollama

Download and install from [ollama.com](https://ollama.com/download)

Pull a code-focused model:
```bash
ollama pull deepseek-coder:6.7b
# or
ollama pull codellama:7b
```

Verify Ollama is running:
```bash
ollama list
```

### 2. Setup Backend (FastAPI)

```bash
cd "d:/code review/backend"

# Create virtual environment
python -m venv venv

# Activate it (Windows)
venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt

# Run the server
python main.py
```

Backend will run on `http://localhost:8000`

### 3. Setup Frontend (Next.js)

```bash
cd "d:/code review/code-review-web"

# Install dependencies (if not already done)
npm install

# Run the dev server
npm run dev
```

Frontend will run on `http://localhost:3000`

### 4. Test the Application

1. Open `http://localhost:3000` in your browser
2. Upload a code file (e.g., `test-file.py`)
3. Wait for analysis (30-60 seconds)
4. View the AI-generated review

## API Documentation

Once the backend is running, visit:
- **Swagger UI**: http://localhost:8000/docs
- **ReDoc**: http://localhost:8000/redoc

## Troubleshooting

### Backend won't start
- Make sure Python 3.8+ is installed
- Activate the virtual environment
- Check if port 8000 is available

### Frontend can't connect to backend
- Verify backend is running on port 8000
- Check browser console for CORS errors
- Make sure both servers are running

### Ollama errors
- Ensure Ollama is running: `ollama serve`
- Check if models are installed: `ollama list`
- Verify Ollama is on port 11434

### Slow analysis
- Use a smaller model (e.g., `llama3.2:1b`)
- Ensure GPU drivers are up to date
- Check system resources

## Project Structure

```
d:/code review/
├── backend/                 # FastAPI backend
│   ├── main.py             # Main API server
│   ├── requirements.txt    # Python dependencies
│   └── README.md           # Backend docs
└── code-review-web/        # Next.js frontend
    ├── src/
    │   ├── app/            # Next.js pages
    │   ├── components/     # React components
    │   └── lib/            # Utilities
    └── package.json        # Node dependencies
```
