# Code Review AI - FastAPI Backend

## Setup

### 1. Create Virtual Environment
```bash
cd "d:/code review/backend"
python -m venv venv
```

### 2. Activate Virtual Environment
**Windows:**
```bash
venv\Scripts\activate
```

**Mac/Linux:**
```bash
source venv/bin/activate
```

### 3. Install Dependencies
```bash
pip install -r requirements.txt
```

### 4. Run the Server
```bash
python main.py
```

Or with uvicorn directly:
```bash
uvicorn main:app --reload --host 0.0.0.0 --port 8000
```

The API will be available at `http://localhost:8000`

## API Endpoints

### POST /api/analyze
Analyze code provided as JSON.

**Request:**
```json
{
  "code": "def hello():\n    print('world')",
  "filename": "test.py",
  "language": "python"
}
```

**Response:**
```json
{
  "comments": [
    {
      "id": "comment-0",
      "lineStart": 1,
      "lineEnd": 2,
      "severity": "trivial",
      "title": "Missing docstring",
      "description": "Function should have a docstring",
      "suggestion": "def hello():\n    \"\"\"Print hello world.\"\"\"\n    print('world')"
    }
  ],
  "summary": "Code is functional but could use documentation.",
  "filename": "test.py"
}
```

### POST /api/analyze/file
Upload a file for analysis.

**Request:** multipart/form-data with file

**Response:** Same as `/api/analyze`

### GET /health
Check API and Ollama status.

**Response:**
```json
{
  "status": "healthy",
  "ollama": "connected"
}
```

## Testing

### Test with curl
```bash
# Health check
curl http://localhost:8000/health

# Analyze code
curl -X POST http://localhost:8000/api/analyze \
  -H "Content-Type: application/json" \
  -d '{
    "code": "def test():\n    x = 1\n    return x",
    "filename": "test.py",
    "language": "python"
  }'

# Upload file
curl -X POST http://localhost:8000/api/analyze/file \
  -F "file=@test-file.py"
```

## Interactive API Docs

Once the server is running, visit:
- Swagger UI: http://localhost:8000/docs
- ReDoc: http://localhost:8000/redoc
