import { NextRequest, NextResponse } from 'next/server';

interface AnalysisRequest {
    code: string;
    filename: string;
    language?: string;
}

interface CodeComment {
    id: string;
    lineStart: number;
    lineEnd: number;
    severity: 'critical' | 'major' | 'minor' | 'trivial' | 'nitpick';
    title: string;
    description: string;
    suggestion: string;
}

interface AnalysisResponse {
    comments: CodeComment[];
    summary: string;
    filename: string;
}

// Helper function to get available models
async function getAvailableModel(): Promise<string> {
    try {
        const response = await fetch('http://localhost:11434/api/tags');
        if (!response.ok) {
            throw new Error('Ollama not running');
        }

        const data = await response.json();
        const models = data.models || [];

        // Preferred models for code review (in order of preference)
        const preferredModels = [
            'deepseek-coder',
            'codellama',
            'llama3.2',
            'llama3.1',
            'llama3',
            'llama2',
            'mistral',
            'qwen',
        ];

        // Find the first preferred model that's available
        for (const preferred of preferredModels) {
            const found = models.find((m: any) =>
                m.name.toLowerCase().includes(preferred.toLowerCase())
            );
            if (found) {
                console.log(`Using model: ${found.name}`);
                return found.name;
            }
        }

        // If no preferred model found, use the first available model
        if (models.length > 0) {
            console.log(`Using fallback model: ${models[0].name}`);
            return models[0].name;
        }

        throw new Error('No models available');
    } catch (error) {
        throw new Error('Failed to connect to Ollama. Make sure it is running on localhost:11434');
    }
}

export async function POST(request: NextRequest) {
    try {
        const body: AnalysisRequest = await request.json();
        const { code, filename, language = 'python' } = body;

        if (!code || !filename) {
            return NextResponse.json(
                { error: 'Missing required fields: code and filename' },
                { status: 400 }
            );
        }

        console.log(`Analyzing ${filename} (${language})...`);

        // Get available model
        const modelName = await getAvailableModel();
        console.log(`Selected model: ${modelName}`);

        // Construct the prompt for Ollama
        const prompt = buildCodeReviewPrompt(code, filename, language);

        // Call Ollama API
        console.log('Sending request to Ollama...');
        const ollamaResponse = await fetch('http://localhost:11434/api/generate', {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json',
            },
            body: JSON.stringify({
                model: modelName,
                prompt: prompt,
                stream: false,
                options: {
                    temperature: 0.3, // Lower temperature for more consistent code reviews
                    top_p: 0.9,
                    num_predict: 2000, // Limit response length
                }
            }),
        });

        if (!ollamaResponse.ok) {
            const errorText = await ollamaResponse.text();
            console.error('Ollama error:', errorText);
            throw new Error(`Ollama API error: ${ollamaResponse.statusText} - ${errorText}`);
        }

        const ollamaData = await ollamaResponse.json();
        console.log('Received response from Ollama');

        const aiResponse = ollamaData.response;

        if (!aiResponse) {
            throw new Error('Empty response from Ollama');
        }

        // Parse the AI response into structured data
        const analysis = parseAIResponse(aiResponse, filename);
        console.log(`Analysis complete: ${analysis.comments.length} comments found`);

        return NextResponse.json(analysis);
    } catch (error: any) {
        console.error('Analysis error:', error);
        return NextResponse.json(
            {
                error: 'Failed to analyze code',
                details: error.message,
                fallback: true
            },
            { status: 500 }
        );
    }
}

function buildCodeReviewPrompt(code: string, filename: string, language: string): string {
    return `You are an expert code reviewer. Analyze the following ${language} code from file "${filename}" and provide a detailed code review.

IMPORTANT: Your response MUST be in valid JSON format with this exact structure:
{
  "summary": "Brief overview of the code quality and main issues",
  "comments": [
    {
      "lineStart": <number>,
      "lineEnd": <number>,
      "severity": "critical|major|minor|trivial",
      "title": "Short issue title",
      "description": "Detailed explanation of the issue",
      "suggestion": "Improved code snippet"
    }
  ]
}

Focus on:
1. Security vulnerabilities (SQL injection, XSS, authentication issues, memory leaks)
2. Performance issues (inefficient algorithms, memory leaks, unbounded growth)
3. Code quality (readability, maintainability, best practices)
4. Potential bugs (edge cases, race conditions, null pointer issues)
5. Accessibility issues (for frontend code)

For each issue:
- Specify exact line numbers (lineStart, lineEnd)
- Use severity: "critical" for security/data loss, "major" for bugs/performance, "minor" for style/minor improvements, "trivial" for micro-polish
- Provide a concrete code suggestion that can be directly applied

CODE TO REVIEW:
\`\`\`${language}
${code}
\`\`\`

Respond ONLY with the JSON object, no additional text.`;
}

function parseAIResponse(aiResponse: string, filename: string): AnalysisResponse {
    try {
        // Try to extract JSON from the response (AI might wrap it in markdown)
        const jsonMatch = aiResponse.match(/\{[\s\S]*\}/);
        if (!jsonMatch) {
            throw new Error('No JSON found in response');
        }

        const parsed = JSON.parse(jsonMatch[0]);

        // Add IDs to comments
        const comments: CodeComment[] = (parsed.comments || []).map((comment: any, idx: number) => ({
            id: `comment-${idx}`,
            lineStart: comment.lineStart || 1,
            lineEnd: comment.lineEnd || 1,
            severity: comment.severity || 'minor',
            title: comment.title || 'Code Review Comment',
            description: comment.description || '',
            suggestion: comment.suggestion || '',
        }));

        return {
            comments,
            summary: parsed.summary || 'Code analysis completed.',
            filename,
        };
    } catch (error) {
        console.error('Failed to parse AI response:', error);
        console.log('Raw AI response:', aiResponse);

        // Fallback: return a generic response
        return {
            comments: [{
                id: 'fallback-1',
                lineStart: 1,
                lineEnd: 5,
                severity: 'trivial',
                title: 'AI Response Parsing Error',
                description: 'The AI model returned an unexpected format. Please check the console logs.',
                suggestion: '// Unable to generate suggestion',
            }],
            summary: 'Analysis completed but response format was unexpected. Raw response logged to console.',
            filename,
        };
    }
}
