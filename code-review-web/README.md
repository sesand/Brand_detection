# Code Review AI - Setup Guide

## Prerequisites

1. **Node.js** (v18 or higher)
2. **Ollama** installed and running locally

## Ollama Setup

### Install Ollama
- **Windows**: Download from [ollama.com](https://ollama.com/download)
- **Mac/Linux**: `curl -fsSL https://ollama.com/install.sh | sh`

### Pull a Model
After installing Ollama, pull a code-focused model:

```bash
# Recommended: Llama 3.2 (3B - Fast, good for code review)
ollama pull llama3.2

# Alternative: DeepSeek Coder (excellent for code, but larger)
ollama pull deepseek-coder:6.7b

# Alternative: CodeLlama (specialized for code)
ollama pull codellama:7b
```

### Verify Ollama is Running
```bash
# Check if Ollama is running
curl http://localhost:11434/api/tags

# You should see a JSON response with your installed models
```

## Application Setup

### 1. Install Dependencies
```bash
cd "d:/code review/code-review-web"
npm install
```

### 2. Configure the Model (Optional)
Edit `src/app/api/analyze/route.ts` line 35 to change the model:

```typescript
model: 'llama3.2', // Change to 'deepseek-coder:6.7b' or 'codellama:7b'
```

### 3. Run the Application
```bash
npm run dev
```

Open [http://localhost:3000](http://localhost:3000) in your browser.

## Usage

### Upload a File
1. Drag and drop a code file (`.py`, `.js`, `.ts`, `.java`, etc.) onto the upload zone
2. Or click the upload box to select a file
3. Wait 10-30 seconds for Ollama to analyze the code
4. View the detailed review with line-by-line comments

### Supported File Types
- Python (`.py`)
- JavaScript (`.js`)
- TypeScript (`.ts`, `.tsx`)
- Java (`.java`)
- C/C++ (`.c`, `.cpp`)
- Go (`.go`)
- Rust (`.rs`)
- Ruby (`.rb`)
- PHP (`.php`)

## How It Works

1. **Upload**: User uploads a code file
2. **API Call**: Frontend sends code to `/api/analyze`
3. **Ollama Processing**: Backend constructs a prompt and sends it to Ollama
4. **Parsing**: AI response (JSON) is parsed into structured comments
5. **Display**: Review page shows:
   - Summary of code quality
   - Line-by-line issues with severity badges
   - Side-by-side diff view (original vs suggested)
   - Actionable suggestions

## Troubleshooting

### "Failed to analyze code"
- **Check Ollama**: Run `ollama list` to verify models are installed
- **Check Port**: Ensure Ollama is running on `localhost:11434`
- **Restart Ollama**: `ollama serve` (if not running as a service)

### Slow Analysis
- Use a smaller model like `llama3.2:1b` for faster results
- Ensure your GPU drivers are up to date (Ollama uses GPU acceleration)

### AI Returns Invalid JSON
- Some models are better at structured output than others
- Try `deepseek-coder` or `codellama` for more consistent JSON responses
- Check the console logs for the raw AI response

## Advanced Configuration

### Adjust AI Temperature
Edit `src/app/api/analyze/route.ts`:

```typescript
options: {
  temperature: 0.3, // Lower = more consistent, Higher = more creative
  top_p: 0.9,
}
```

### Add More File Types
Edit `src/components/upload-zone.tsx` to add more extensions to the `languageMap`.

## Demo Mode

If you visit `/review` without uploading a file, the app shows a demo review based on a PrimeMover-style example.

## Future Enhancements

- [ ] GitHub repository integration
- [ ] Batch file analysis (upload entire projects)
- [ ] Export review as PDF/Markdown
- [ ] Custom review rules/checklists
- [ ] Integration with CI/CD pipelines
