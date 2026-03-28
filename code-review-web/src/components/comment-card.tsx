"use client"

import * as React from "react"
import { cn } from "@/lib/utils"
import { Badge } from "@/components/ui/badge"
import { CodeDiff } from "@/components/code-diff"
import { ChevronDown, ChevronUp, Copy, Check, User, AlertTriangle, ShieldCheck, ClipboardCheck, Hammer } from "lucide-react"
import { motion, AnimatePresence } from "framer-motion"

interface CommentCardProps {
    comment: {
        id: string
        lineStart: number
        lineEnd: number
        severity: string
        title: string
        description: string
        originalCode?: string
        replacementCode?: string
        suggestion?: string
        category?: string
        agent?: string
        tools?: string[]
        addressedCommits?: string[]
        suggestionTitle?: string
    }
    language?: string
    className?: string
}

const severityConfig = {
    critical: {
        color: "bg-red-500/10 text-red-400 border-red-500/30",
        dot: "bg-red-400",
        label: "Critical",
    },
    major: {
        color: "bg-orange-500/10 text-orange-400 border-orange-500/30",
        dot: "bg-orange-400",
        label: "Major",
    },
    minor: {
        color: "bg-yellow-500/10 text-yellow-400 border-yellow-500/30",
        dot: "bg-yellow-300",
        label: "Minor",
    },
    nitpick: {
        color: "bg-blue-500/10 text-blue-400 border-blue-500/30",
        dot: "bg-blue-300",
        label: "Nitpick",
    },
}

export function CommentCard({ comment, language = "python", className }: CommentCardProps) {
    const [expanded, setExpanded] = React.useState(true)
    const [copied, setCopied] = React.useState(false)

    const severity = severityConfig[comment.severity as keyof typeof severityConfig] || severityConfig.minor

    // Category-specific icons and colors
    const categoryConfig = (() => {
        const cat = (comment.category || "general").toLowerCase()
        switch (cat) {
            case "security":
                return { icon: ShieldCheck, color: "text-red-400", label: "Security" }
            case "performance":
                return { icon: Hammer, color: "text-amber-400", label: "Performance" }
            case "style":
                return { icon: User, color: "text-blue-400", label: "Style" }
            case "best_practices":
                return { icon: ClipboardCheck, color: "text-emerald-400", label: "Best Practices" }
            case "i18n":
                return { icon: Hammer, color: "text-purple-400", label: "Localization" }
            default:
                return { icon: AlertTriangle, color: "text-slate-400", label: "General" }
        }
    })()

    const CategoryIcon = categoryConfig.icon

    const handleCopy = async () => {
        const code = comment.replacementCode || comment.suggestion
        if (code) {
            await navigator.clipboard.writeText(code)
            setCopied(true)
            setTimeout(() => setCopied(false), 2000)
        }
    }

    const suggestedCode = comment.replacementCode || comment.suggestion || ""
    const hasOriginal = Boolean(comment.originalCode)
    const hasSuggestion = Boolean(suggestedCode) || hasOriginal
    const tools = comment.tools || []
    const addressedCommits = comment.addressedCommits || []

    const [showSuggestions, setShowSuggestions] = React.useState(true)
    const [showCommittable, setShowCommittable] = React.useState(false)

    return (
        <div className={cn(
            "rounded-2xl border border-slate-800/60 bg-slate-950/60 backdrop-blur overflow-hidden transition-all duration-300",
            expanded ? "shadow-lg shadow-emerald-500/5" : "opacity-90",
            className
        )}>
            {/* Header section... */}
            <div
                className="flex items-center gap-3 px-4 py-3 cursor-pointer hover:bg-slate-800/30 transition-colors"
                onClick={() => setExpanded(!expanded)}
            >
                <div className="flex items-center gap-2 text-xs text-slate-300">
                    <CategoryIcon className={cn("w-4 h-4", categoryConfig.color)} />
                    <span>{categoryConfig.label} Issue</span>
                    <span className="text-slate-600">|</span>
                    <span className="inline-flex items-center gap-2 font-semibold text-slate-100">
                        <span className={cn("h-2 w-2 rounded-full", severity.dot)} />
                        {severity.label}
                    </span>
                </div>
                <span className="ml-auto text-xs text-slate-500">
                    L{comment.lineStart}{comment.lineEnd !== comment.lineStart ? `-${comment.lineEnd}` : ""}
                </span>
                {expanded ? (
                    <ChevronUp className="w-4 h-4 text-slate-500" />
                ) : (
                    <ChevronDown className="w-4 h-4 text-slate-500" />
                )}
            </div>

            <AnimatePresence>
                {expanded && (
                    <motion.div
                        initial={{ height: 0, opacity: 0 }}
                        animate={{ height: "auto", opacity: 1 }}
                        exit={{ height: 0, opacity: 0 }}
                        transition={{ duration: 0.3, ease: "easeInOut" }}
                        className="overflow-hidden"
                    >
                        <div className="px-4 pb-4 space-y-3">
                            <div className="text-sm font-semibold text-slate-100">
                                {severity.label}: {comment.title}
                            </div>
                            <div className="flex items-center gap-2 text-xs text-slate-400">
                                <Badge variant="outline" className="border-slate-700 text-slate-300 font-normal">
                                    {categoryConfig.label}
                                </Badge>
                                {comment.category && (
                                    <span className="text-[11px] text-slate-500">{comment.category}</span>
                                )}
                            </div>

                            {comment.agent && (
                                <div className="flex items-center gap-2 text-xs text-slate-500">
                                    <User className="w-3 h-3" />
                                    <span>Reported by <span className="text-emerald-400">{comment.agent}</span></span>
                                </div>
                            )}

                            <p className="text-sm text-slate-300 leading-relaxed">
                                {comment.description}
                            </p>

                            {hasSuggestion && (
                                <div className="space-y-3 pt-1">
                                    {/* Suggested Fix Section */}
                                    <div className="rounded-lg border border-slate-800/60 bg-slate-950/50 overflow-hidden">
                                        <button
                                            onClick={() => setShowSuggestions(!showSuggestions)}
                                            className="w-full flex items-center gap-2 px-3 py-2 text-xs text-slate-300 hover:bg-slate-800/40 transition-colors"
                                        >
                                            <ShieldCheck className="w-3.5 h-3.5 text-emerald-400" />
                                            <span>{comment.suggestionTitle || "Suggested fix"}</span>
                                            <div className="ml-auto">
                                                {showSuggestions ? <ChevronUp className="w-3 h-3" /> : <ChevronDown className="w-3 h-3" />}
                                            </div>
                                        </button>
                                        <AnimatePresence>
                                            {showSuggestions && (
                                                <motion.div
                                                    initial={{ height: 0, opacity: 0 }}
                                                    animate={{ height: "auto", opacity: 1 }}
                                                    exit={{ height: 0, opacity: 0 }}
                                                    className="overflow-hidden"
                                                >
                                                    <div className="px-3 pb-3 space-y-2">
                                                        <div className="flex items-center justify-between">
                                                            <span className="text-[11px] text-slate-400">
                                                                {(() => {
                                                                    const cat = (comment.category || "general").toLowerCase()
                                                                    if (cat === "best_practices" || cat === "style") return "Refactor suggestion"
                                                                    if (cat === "performance") return "Performance suggestion"
                                                                    if (cat === "security") return "Security issue"
                                                                    if (cat === "correctness") return "Correctness issue"
                                                                    if (cat === "i18n") return "Localization issue"
                                                                    return "Issue"
                                                                })()}
                                                            </span>
                                                            <button
                                                                onClick={(e) => {
                                                                    e.stopPropagation()
                                                                    handleCopy()
                                                                }}
                                                                className="flex items-center gap-1.5 px-2 py-1 text-xs rounded bg-slate-800 hover:bg-slate-700 text-slate-400 hover:text-slate-200 transition-colors"
                                                            >
                                                                {copied ? (
                                                                    <><Check className="w-3 h-3 text-emerald-400" /><span>Copied!</span></>
                                                                ) : (
                                                                    <><Copy className="w-3 h-3" /><span>Copy</span></>
                                                                )}
                                                            </button>
                                                        </div>
                                                        {comment.originalCode && comment.replacementCode ? (
                                                            <CodeDiff
                                                                original={comment.originalCode}
                                                                replacement={comment.replacementCode}
                                                                language={language}
                                                            />
                                                        ) : suggestedCode ? (
                                                            <pre className="p-3 rounded bg-emerald-500/10 border border-emerald-500/20 text-xs overflow-x-auto">
                                                                <code className="text-emerald-300">
                                                                    {suggestedCode}
                                                                </code>
                                                            </pre>
                                                        ) : (
                                                            <div className="text-xs text-slate-500">
                                                                No suggested fix provided.
                                                            </div>
                                                        )}
                                                    </div>
                                                </motion.div>
                                            )}
                                        </AnimatePresence>
                                    </div>

                                    {/* Committable Suggestion Section */}
                                    <div className="rounded-lg border border-slate-800/60 bg-slate-950/50 overflow-hidden">
                                        <button
                                            onClick={() => setShowCommittable(!showCommittable)}
                                            className="w-full flex items-center gap-2 px-3 py-2 text-xs text-slate-300 hover:bg-slate-800/40 transition-colors"
                                        >
                                            <ClipboardCheck className="w-3.5 h-3.5 text-amber-300" />
                                            <span>Committable suggestion</span>
                                            <div className="ml-auto">
                                                {showCommittable ? <ChevronUp className="w-3 h-3" /> : <ChevronDown className="w-3 h-3" />}
                                            </div>
                                        </button>
                                        <AnimatePresence>
                                            {showCommittable && (
                                                <motion.div
                                                    initial={{ height: 0, opacity: 0 }}
                                                    animate={{ height: "auto", opacity: 1 }}
                                                    exit={{ height: 0, opacity: 0 }}
                                                    className="overflow-hidden"
                                                >
                                                    <div className="px-3 pb-3 space-y-2 text-xs text-slate-400">
                                                        <div className="text-amber-400 font-semibold text-[10px] uppercase tracking-wider mt-1">IMPORTANT</div>
                                                        <p className="leading-relaxed">
                                                            Carefully review the code before committing. Ensure it accurately replaces the highlighted code,
                                                            includes all required lines, and has no indentation issues.
                                                        </p>
                                                        <div className="text-[11px] text-slate-500 font-medium">Suggested change:</div>
                                                        {comment.originalCode && (
                                                            <pre className="p-2 rounded bg-slate-900/50 border border-slate-800 text-[10px] overflow-x-auto text-slate-500 line-through decoration-red-500/30">
                                                                <code>{comment.originalCode}</code>
                                                            </pre>
                                                        )}
                                                        {suggestedCode && (
                                                            <pre className="p-3 rounded bg-emerald-500/5 border border-emerald-500/20 text-xs overflow-x-auto">
                                                                <code className="text-emerald-300">{suggestedCode}</code>
                                                            </pre>
                                                        )}
                                                    </div>
                                                </motion.div>
                                            )}
                                        </AnimatePresence>
                                    </div>

                                    {tools.length > 0 && (
                                        <div className="rounded-lg border border-slate-800/60 bg-slate-950/50 overflow-hidden">
                                            <details className="group">
                                                <summary className="cursor-pointer select-none px-3 py-2 text-xs text-slate-300 flex items-center gap-2 hover:bg-slate-800/40 transition-colors">
                                                    <Hammer className="w-3.5 h-3.5 text-slate-400" />
                                                    <span>Tools</span>
                                                    <ChevronDown className="w-3 h-3 ml-auto transition-transform group-open:rotate-180" />
                                                </summary>
                                                <div className="px-3 pb-3 text-xs text-slate-400 space-y-1">
                                                    {tools.map((tool) => (
                                                        <div key={tool} className="flex items-center gap-2 pl-1">
                                                            <span className="h-1 w-1 rounded-full bg-slate-600" />
                                                            <span>{tool}</span>
                                                        </div>
                                                    ))}
                                                </div>
                                            </details>
                                        </div>
                                    )}

                                    {addressedCommits.length > 0 && (
                                        <div className="flex items-center gap-2 text-[10px] text-slate-500 px-1 pt-1">
                                            <div className="w-1.5 h-1.5 rounded-full bg-slate-600" />
                                            Addressed in commits {addressedCommits.join(" to ")}
                                        </div>
                                    )}
                                </div>
                            )}
                        </div>
                    </motion.div>
                )}
            </AnimatePresence>
        </div>
    )
}
