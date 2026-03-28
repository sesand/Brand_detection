"use client"

import { Prism as SyntaxHighlighter } from "react-syntax-highlighter"
import { atomDark } from "react-syntax-highlighter/dist/esm/styles/prism"

interface CodeDiffProps {
    original?: string
    replacement?: string
    language?: string
}

export function CodeDiff({ original, replacement, language = "python" }: CodeDiffProps) {
    if (!original && !replacement) return null

    const customStyle = {
        ...atomDark,
        'pre[class*="language-"]': {
            ...atomDark['pre[class*="language-"]'],
            background: 'transparent',
            padding: '0',
            margin: '0',
        },
        'code[class*="language-"]': {
            ...atomDark['code[class*="language-"]'],
            fontSize: 'max(11px, 0.75rem)',
            lineHeight: '1.5',
        }
    }

    return (
        <div className="rounded-xl overflow-hidden border border-slate-800/80 bg-slate-950/40 shadow-inner">
            {original && (
                <div className="bg-red-500/5 group">
                    <div className="flex items-center justify-between px-3 py-1.5 border-b border-red-500/10">
                        <div className="flex items-center gap-2">
                            <span className="w-1.5 h-1.5 rounded-full bg-red-500/40" />
                            <span className="text-[10px] font-bold uppercase tracking-wider text-red-500/60 select-none">Original Code</span>
                        </div>
                    </div>
                    <div className="relative py-2 px-1">
                        <div className="absolute left-0 top-0 bottom-0 w-8 border-r border-red-500/10 bg-red-500/5 pointer-events-none" />
                        <SyntaxHighlighter
                            language={language}
                            style={customStyle}
                            showLineNumbers={true}
                            lineNumberStyle={{ minWidth: '2em', paddingRight: '1em', color: 'rgba(239, 68, 68, 0.3)', textAlign: 'right' }}
                        >
                            {original}
                        </SyntaxHighlighter>
                    </div>
                </div>
            )}
            {replacement && (
                <div className="bg-emerald-500/5 group border-t border-emerald-500/10">
                    <div className="flex items-center justify-between px-3 py-1.5 border-b border-emerald-500/10">
                        <div className="flex items-center gap-2">
                            <span className="w-1.5 h-1.5 rounded-full bg-emerald-500/40" />
                            <span className="text-[10px] font-bold uppercase tracking-wider text-emerald-500/60 select-none">Suggested Fix</span>
                        </div>
                    </div>
                    <div className="relative py-2 px-1">
                        <div className="absolute left-0 top-0 bottom-0 w-8 border-r border-emerald-500/10 bg-emerald-500/5 pointer-events-none" />
                        <SyntaxHighlighter
                            language={language}
                            style={customStyle}
                            showLineNumbers={true}
                            lineNumberStyle={{ minWidth: '2em', paddingRight: '1em', color: 'rgba(16, 185, 129, 0.3)', textAlign: 'right' }}
                        >
                            {replacement}
                        </SyntaxHighlighter>
                    </div>
                </div>
            )}
        </div>
    )
}
