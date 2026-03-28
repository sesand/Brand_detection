"use client"

import * as React from "react"
import { motion } from "framer-motion"
import { FileCode2, AlertCircle, CheckCircle2, Home, Filter, Download, History, FolderTree, FileText } from "lucide-react"
import { cn } from "@/lib/utils"
import { Badge } from "@/components/ui/badge"
import { Button } from "@/components/ui/button"
import { DEMO_FILE_CONTENT, DEMO_AI_COMMENTS, DEMO_SUMMARY } from "@/lib/mock-data"
import { CommentCard } from "@/components/comment-card"
import Link from "next/link"

interface CodeComment {
    id: string;
    lineStart: number;
    lineEnd: number;
    severity: 'critical' | 'major' | 'minor' | 'trivial' | 'nitpick';
    title: string;
    description: string;
    originalCode?: string;
    replacementCode?: string;
    suggestion: string;
    category?: string;
    agent?: string;
}

interface ReviewData {
    comments: CodeComment[];
    summary: string;
    filename: string;
}

interface HistoryEntry {
    id: string
    type: "file" | "project"
    createdAt: string
    title: string
    data: any
    originalCode?: string
}

export default function ReviewPage() {
    const [reviewData, setReviewData] = React.useState<ReviewData | null>(null)
    const [originalCode, setOriginalCode] = React.useState<string>("")
    const [isDemo, setIsDemo] = React.useState(true)
    const [categoryFilters, setCategoryFilters] = React.useState<string[]>([])
    const [severityFilters, setSeverityFilters] = React.useState<string[]>([])
    const [activeTab, setActiveTab] = React.useState<"review" | "history">("review")
    const [historyEntries, setHistoryEntries] = React.useState<HistoryEntry[]>([])
    const [exporting, setExporting] = React.useState(false)
    const [exportError, setExportError] = React.useState<string | null>(null)
    const HISTORY_KEY = "reviewHistory"
    const BACKEND_URL = "http://localhost:8000"

    const normalizeSeverity = (value: string | undefined) => {
        const sev = (value || "").toLowerCase()
        if (sev === "nitpick" || sev === "trivial") return "nitpick"
        if (sev === "critical" || sev === "major" || sev === "minor") return sev
        return "minor"
    }
    const normalizeBranding = (text: string) => {
        return text
            .replace(/@coderabbitai\[bot\]/gi, "@primemoverai[bot]")
            .replace(/CodeRabbit/gi, "PrimeMover")
    }

    React.useEffect(() => {
        let cancelled = false
        const loadHistory = async () => {
            try {
                const res = await fetch(`${BACKEND_URL}/api/history?limit=50`)
                if (res.ok) {
                    const data = await res.json()
                    const items = data.items || []
                    let localEntries: HistoryEntry[] = []
                    try {
                        const raw = localStorage.getItem(HISTORY_KEY)
                        localEntries = raw ? JSON.parse(raw) : []
                    } catch {
                        localEntries = []
                    }
                    if (!cancelled) {
                        if (items.length === 0 && localEntries.length > 0) {
                            setHistoryEntries(localEntries)
                            for (const entry of localEntries) {
                                fetch(`${BACKEND_URL}/api/history`, {
                                    method: "POST",
                                    headers: { "Content-Type": "application/json" },
                                    body: JSON.stringify(entry),
                                }).catch(() => { })
                            }
                        } else {
                            setHistoryEntries(items)
                        }
                    }
                    try {
                        localStorage.setItem(HISTORY_KEY, JSON.stringify(items.length ? items : localEntries))
                    } catch {
                        // Ignore localStorage failures
                    }
                    return
                }
            } catch {
                // Fallback to localStorage below
            }
            try {
                const raw = localStorage.getItem(HISTORY_KEY)
                if (!cancelled) {
                    setHistoryEntries(raw ? JSON.parse(raw) : [])
                }
            } catch {
                if (!cancelled) {
                    setHistoryEntries([])
                }
            }
        }
        loadHistory()

        const storedData = sessionStorage.getItem('reviewData')
        const storedCode = sessionStorage.getItem('originalCode')

        if (storedData && storedCode) {
            const parsed = JSON.parse(storedData)
            const normalized = {
                ...parsed,
                comments: (parsed.comments || []).map((c: CodeComment) => ({
                    ...c,
                    severity: normalizeSeverity(c.severity)
                }))
            }
            setReviewData(normalized)
            setOriginalCode(storedCode)
            setIsDemo(false)
        } else {
            setReviewData({
                comments: DEMO_AI_COMMENTS as CodeComment[],
                summary: DEMO_SUMMARY,
                filename: 'auth.py'
            })
            setOriginalCode(DEMO_FILE_CONTENT)
            setIsDemo(true)
        }
        return () => {
            cancelled = true
        }
    }, [])

    const buildExportPayload = () => {
        if (!reviewData) return null
        const comments = reviewData.comments || []
        const severityBuckets = {
            critical: comments.filter(c => c.severity === "critical"),
            major: comments.filter(c => c.severity === "major"),
            minor: comments.filter(c => c.severity === "minor"),
            nitpick: comments.filter(c => c.severity === "nitpick" || c.severity === "trivial"),
        }
        const categoryCounts: Record<string, number> = {}
        for (const c of comments) {
            const cat = (c.category || "general").toLowerCase()
            categoryCounts[cat] = (categoryCounts[cat] || 0) + 1
        }
        const fileReview = {
            file: reviewData.filename,
            summary: reviewData.summary,
            comments,
            language: reviewData.filename.split('.').pop() || 'text',
        }
        return {
            project_name: reviewData.filename,
            total_files: 1,
            file_reviews: [fileReview],
            critical_issues: severityBuckets.critical,
            major_issues: severityBuckets.major,
            minor_issues: severityBuckets.minor,
            nitpick_issues: severityBuckets.nitpick,
            total_issues: comments.length,
            project_summary: reviewData.summary,
            category_counts: categoryCounts,
        }
    }

    const handleExport = async (format: "json" | "markdown" | "pdf") => {
        const payload = buildExportPayload()
        if (!payload) return
        setExportError(null)
        setExporting(true)
        try {
            const response = await fetch(`http://localhost:8000/api/export/${format}`, {
                method: "POST",
                headers: { "Content-Type": "application/json" },
                body: JSON.stringify(payload),
            })
            if (!response.ok) throw new Error("Export failed")

            if (format === "pdf") {
                const blob = await response.blob()
                if (!reviewData) return
                const url = window.URL.createObjectURL(blob)
                const a = document.createElement("a")
                a.href = url
                a.download = `${reviewData.filename}-review.pdf`
                a.click()
                window.URL.revokeObjectURL(url)
            } else {
                if (!reviewData) return
                const data = await response.json()
                const blob = new Blob([data.content], { type: "text/plain" })
                const url = window.URL.createObjectURL(blob)
                const a = document.createElement("a")
                a.href = url
                a.download = data.filename || `${reviewData.filename}-review.${format === "json" ? "json" : "md"}`
                a.click()
                window.URL.revokeObjectURL(url)
            }
        } catch (err: any) {
            console.error("Export error:", err)
            setExportError("Export failed. Make sure the backend is running.")
        } finally {
            setExporting(false)
        }
    }

    const applyHistoryEntry = (entry: HistoryEntry) => {
        if (entry.type === "project") {
            sessionStorage.setItem("projectReviewData", JSON.stringify(entry.data))
            window.location.href = "/review/project"
            return
        }
        sessionStorage.setItem("reviewData", JSON.stringify(entry.data))
        if (entry.originalCode) {
            sessionStorage.setItem("originalCode", entry.originalCode)
        }
        const normalized = {
            ...entry.data,
            comments: (entry.data.comments || []).map((c: CodeComment) => ({
                ...c,
                severity: normalizeSeverity(c.severity),
            })),
        }
        setReviewData(normalized)
        setOriginalCode(entry.originalCode || "")
        setIsDemo(false)
        setActiveTab("review")
    }

    const clearHistory = async () => {
        try {
            await fetch(`${BACKEND_URL}/api/history`, { method: "DELETE" })
        } catch {
            // Ignore backend failures
        }
        localStorage.removeItem(HISTORY_KEY)
        setHistoryEntries([])
    }

    if (!reviewData) {
        return (
            <div className="flex h-screen items-center justify-center bg-[#030712] text-white">
                <div className="animate-pulse">Loading review...</div>
            </div>
        )
    }

    const { comments, summary, filename } = reviewData
    const normalizedSummary = normalizeBranding(summary || "")
    const summaryText =
        comments.length > 0 && /no issues found|looks good|code looks good/i.test(normalizedSummary)
            ? "Issues detected by PrimeMover AI. See the comments below for details and fixes."
            : normalizedSummary

    const normalizeCommentSeverity = (value: string | undefined) => normalizeSeverity(value)

    const categoryFiltersOptions = [
        { key: "correctness", label: "Correctness" },
        { key: "performance", label: "Performance" },
        { key: "security", label: "Security" },
        { key: "best_practices", label: "Best Practices" },
        { key: "style", label: "Style" },
        { key: "i18n", label: "Localization" },
        { key: "general", label: "General" },
        { key: "other", label: "Other" },
    ]
    const knownCategorySet = new Set(
        categoryFiltersOptions
            .filter((cat) => cat.key !== "other")
            .map((cat) => cat.key)
    )
    const categoryCounts: Record<string, number> = {}
    const getCategoryKey = (comment: CodeComment) => (comment.category || "general").toLowerCase()
    comments.forEach((comment) => {
        const cat = getCategoryKey(comment)
        categoryCounts[cat] = (categoryCounts[cat] || 0) + 1
    })
    const hasOtherCategories = comments.some((comment) => !knownCategorySet.has(getCategoryKey(comment)))

    const filteredComments = comments.filter((c) => {
        const sev = normalizeCommentSeverity(c.severity)
        const cat = getCategoryKey(c)
        const sevOk = severityFilters.length === 0 || severityFilters.includes(sev)
        const catOk =
            categoryFilters.length === 0 ||
            categoryFilters.includes(cat) ||
            (categoryFilters.includes("other") && !knownCategorySet.has(cat))
        return sevOk && catOk
    })

    const severityCounts = {
        critical: comments.filter(c => normalizeCommentSeverity(c.severity) === 'critical').length,
        major: comments.filter(c => normalizeCommentSeverity(c.severity) === 'major').length,
        minor: comments.filter(c => normalizeCommentSeverity(c.severity) === 'minor').length,
        nitpick: comments.filter(c => normalizeCommentSeverity(c.severity) === 'nitpick').length,
    }

    return (
        <div className="flex h-screen text-slate-200 overflow-hidden aurora-bg">
            <aside className="w-72 border-r border-slate-800/60 bg-slate-950/70 flex flex-col">
                <div className="p-4 border-b border-slate-800/60">
                    <h2 className="font-semibold text-white flex items-center gap-2">
                        <CheckCircle2 className="w-5 h-5 text-emerald-500" />
                        Review Ready
                    </h2>
                    {isDemo && (
                        <div className="mt-2 text-xs text-amber-400 bg-amber-500/10 border border-amber-500/20 rounded px-2 py-1">
                            Demo Mode
                        </div>
                    )}
                </div>
                <div className="px-4 pt-3">
                    <div className="flex items-center gap-2">
                        <button
                            onClick={() => setActiveTab("review")}
                            className={cn(
                                "flex-1 px-3 py-1.5 text-xs rounded-full border transition-colors",
                                activeTab === "review"
                                    ? "bg-emerald-500/20 text-emerald-300 border-emerald-500/30"
                                    : "bg-slate-800 text-slate-400 border-slate-700 hover:text-slate-200"
                            )}
                        >
                            Review
                        </button>
                        <button
                            onClick={() => setActiveTab("history")}
                            className={cn(
                                "flex-1 px-3 py-1.5 text-xs rounded-full border transition-colors",
                                activeTab === "history"
                                    ? "bg-emerald-500/20 text-emerald-300 border-emerald-500/30"
                                    : "bg-slate-800 text-slate-400 border-slate-700 hover:text-slate-200"
                            )}
                        >
                            History
                        </button>
                    </div>
                </div>
                <div className="flex-1 overflow-y-auto p-4 space-y-2">
                    {activeTab === "review" ? (
                        <>
                            <div className="text-xs font-semibold text-slate-500 uppercase tracking-wider mb-2">Files</div>
                            <div className="w-full flex items-center gap-2 px-3 py-2 rounded-lg text-sm bg-emerald-500/10 text-emerald-400">
                                <FileCode2 className="w-4 h-4" />
                                <span className="truncate">{filename}</span>
                                <Badge variant={comments.length > 0 ? "major" : "minor"} className="ml-auto text-[10px] px-1 py-0 h-5">
                                    {comments.length}
                                </Badge>
                            </div>
                        </>
                    ) : (
                        <>
                            <div className="text-xs font-semibold text-slate-500 uppercase tracking-wider mb-2">Recent Reviews</div>
                            {historyEntries.length === 0 && (
                                <div className="text-xs text-slate-500">No history yet.</div>
                            )}
                            {historyEntries.map((entry) => {
                                const issueCount = entry.type === "project"
                                    ? entry.data?.total_issues || 0
                                    : entry.data?.comments?.length || 0
                                const dateLabel = new Date(entry.createdAt).toLocaleString()
                                return (
                                    <button
                                        key={entry.id}
                                        onClick={() => applyHistoryEntry(entry)}
                                        className="w-full flex items-start gap-2 px-3 py-2 rounded-lg text-left text-sm hover:bg-slate-800 transition-colors"
                                    >
                                        {entry.type === "project" ? (
                                            <FolderTree className="w-4 h-4 mt-0.5 text-emerald-400" />
                                        ) : (
                                            <FileText className="w-4 h-4 mt-0.5 text-emerald-400" />
                                        )}
                                        <div className="min-w-0 flex-1">
                                            <div className="truncate text-slate-200">{entry.title}</div>
                                            <div className="text-[10px] text-slate-500">{dateLabel}</div>
                                        </div>
                                        <Badge variant={issueCount > 0 ? "major" : "minor"} className="ml-auto text-[10px] px-1 py-0 h-5">
                                            {issueCount}
                                        </Badge>
                                    </button>
                                )
                            })}
                        </>
                    )}
                </div>
                <div className="p-4 border-t border-slate-800/60 space-y-3">
                    <div className="surface-card rounded-xl p-3 text-xs">
                        <span className="text-slate-400 block mb-1">AI Model</span>
                        <div className="flex items-center gap-2 text-white font-medium">
                            <div className="w-2 h-2 rounded-full bg-emerald-500 shadow-[0_0_8px_rgba(16,185,129,0.5)]" />
                            DeepSeek Coder 6.7B
                        </div>
                    </div>
                    {activeTab === "history" && historyEntries.length > 0 && (
                        <button
                            onClick={clearHistory}
                            className="w-full text-xs text-slate-400 hover:text-white border border-slate-700 rounded-lg px-3 py-2 transition-colors"
                        >
                            Clear History
                        </button>
                    )}
                    <Link href="/" className="flex items-center gap-2 text-sm text-slate-400 hover:text-white transition-colors">
                        <Home className="w-4 h-4" />
                        New Review
                    </Link>
                </div>
            </aside>

            <main className="flex-1 flex flex-col min-w-0">
                <header className="h-16 border-b border-slate-800/60 flex items-center px-6 bg-slate-950/70 backdrop-blur">
                    <div className="flex items-center text-sm text-slate-500">
                        <span className="text-white font-medium">{filename}</span>
                    </div>
                    {activeTab === "review" && (
                        <div className="ml-auto flex items-center gap-2">
                            <Button
                                variant="ghost"
                                size="sm"
                                onClick={() => handleExport("json")}
                                disabled={exporting}
                                className="text-slate-400 hover:text-white"
                            >
                                <Download className="w-4 h-4 mr-2" />
                                JSON
                            </Button>
                            <Button
                                variant="ghost"
                                size="sm"
                                onClick={() => handleExport("markdown")}
                                disabled={exporting}
                                className="text-slate-400 hover:text-white"
                            >
                                <Download className="w-4 h-4 mr-2" />
                                Markdown
                            </Button>
                            <Button
                                variant="premium"
                                size="sm"
                                onClick={() => handleExport("pdf")}
                                disabled={exporting}
                            >
                                <Download className="w-4 h-4 mr-2" />
                                Export PDF
                            </Button>
                        </div>
                    )}
                </header>

                <div className="flex-1 overflow-y-auto p-6 scroll-smooth">
                    <div className="max-w-5xl mx-auto space-y-8">
                        {activeTab === "history" && (
                            <div className="space-y-4">
                                <div className="surface-card rounded-2xl p-6">
                                    <h3 className="text-lg font-medium text-white mb-2 flex items-center gap-2">
                                        <History className="w-5 h-5 text-emerald-400" />
                                        Review History
                                    </h3>
                                    <p className="text-sm text-slate-400">
                                        Open any past review to see the issues and suggested fixes.
                                    </p>
                                </div>
                                {historyEntries.length === 0 && (
                                    <div className="surface-card rounded-2xl p-6 text-sm text-slate-400">
                                        No history yet. Upload a file or project to build your review history.
                                    </div>
                                )}
                                {historyEntries.map((entry) => {
                                    const issueCount = entry.type === "project"
                                        ? entry.data?.total_issues || 0
                                        : entry.data?.comments?.length || 0
                                    return (
                                        <div key={entry.id} className="surface-card rounded-2xl p-5 flex items-center gap-4">
                                            <div className="p-3 rounded-lg bg-slate-800">
                                                {entry.type === "project" ? (
                                                    <FolderTree className="w-5 h-5 text-emerald-400" />
                                                ) : (
                                                    <FileText className="w-5 h-5 text-emerald-400" />
                                                )}
                                            </div>
                                            <div className="flex-1 min-w-0">
                                                <div className="text-white font-medium truncate">{entry.title}</div>
                                                <div className="text-xs text-slate-500">{new Date(entry.createdAt).toLocaleString()}</div>
                                            </div>
                                            <Badge variant={issueCount > 0 ? "major" : "minor"} className="text-[10px] px-2 py-1">
                                                {issueCount} issue{issueCount !== 1 ? "s" : ""}
                                            </Badge>
                                            <Button size="sm" variant="ghost" onClick={() => applyHistoryEntry(entry)}>
                                                Open
                                            </Button>
                                        </div>
                                    )
                                })}
                            </div>
                        )}

                        {activeTab === "review" && (
                            <>
                                {exportError && (
                                    <div className="rounded-2xl p-4 text-sm text-red-300 border border-red-500/30 bg-red-500/10">
                                        {exportError}
                                    </div>
                                )}
                                <div className="surface-card rounded-2xl p-6">
                                    <h3 className="text-lg font-medium text-white mb-4 flex items-center gap-2">
                                        <AlertCircle className="w-5 h-5 text-emerald-400" />
                                        AI Summary
                                    </h3>
                                    <div className="prose prose-invert prose-sm max-w-none text-slate-400">
                                        <div className="whitespace-pre-line text-sm leading-relaxed">
                                            {summaryText}
                                        </div>
                                    </div>
                                </div>
                            </>
                        )}

                        {activeTab === "review" && (
                            <>
                                {comments.length === 0 && (
                                    <div className="surface-card rounded-2xl p-8 text-center border border-emerald-500/30">
                                        <CheckCircle2 className="w-12 h-12 text-emerald-500 mx-auto mb-3" />
                                        <h3 className="text-lg font-medium text-white mb-2">No Issues Found!</h3>
                                        <p className="text-slate-400 text-sm">Your code looks great. No major issues detected.</p>
                                    </div>
                                )}

                                {comments.length > 0 && (
                                    <div className="surface-card rounded-2xl p-4 space-y-4">
                                        <div className="flex flex-wrap items-center gap-2">
                                            <Filter className="w-4 h-4 text-slate-500" />
                                            <span className="text-xs text-slate-500 mr-1">Filters</span>
                                            <span className="text-[11px] text-slate-500">
                                                Showing {filteredComments.length} of {comments.length}
                                            </span>
                                            {(severityFilters.length > 0 || categoryFilters.length > 0) && (
                                                <button
                                                    onClick={() => {
                                                        setSeverityFilters([])
                                                        setCategoryFilters([])
                                                    }}
                                                    className="ml-auto text-xs text-slate-400 hover:text-slate-200 border border-slate-700 rounded-full px-2 py-1"
                                                >
                                                    Clear
                                                </button>
                                            )}
                                        </div>

                                        <div className="space-y-2">
                                            <div className="text-[11px] uppercase tracking-wider text-slate-500">Severity</div>
                                            <div className="flex flex-wrap items-center gap-2">
                                                {[
                                                    { key: "critical", label: "Critical", color: "bg-red-500/10 text-red-400 border-red-500/30" },
                                                    { key: "major", label: "Major", color: "bg-orange-500/10 text-orange-400 border-orange-500/30" },
                                                    { key: "minor", label: "Minor", color: "bg-yellow-500/10 text-yellow-400 border-yellow-500/30" },
                                                    { key: "nitpick", label: "Nitpick", color: "bg-blue-500/10 text-blue-400 border-blue-500/30" },
                                                ].map((sev) => {
                                                    const active = severityFilters.includes(sev.key)
                                                    return (
                                                        <button
                                                            key={sev.key}
                                                            onClick={() => {
                                                                setSeverityFilters((prev) =>
                                                                    prev.includes(sev.key) ? prev.filter((s) => s !== sev.key) : [...prev, sev.key]
                                                                )
                                                            }}
                                                            className={cn(
                                                                "px-3 py-1.5 text-xs font-medium rounded-full border transition-colors",
                                                                active ? sev.color : "bg-slate-800 text-slate-400 border-slate-700 hover:text-slate-200"
                                                            )}
                                                        >
                                                            {sev.label}
                                                        </button>
                                                    )
                                                })}
                                            </div>
                                        </div>

                                        <div className="space-y-2">
                                            <div className="text-[11px] uppercase tracking-wider text-slate-500">Category</div>
                                            <div className="flex flex-wrap items-center gap-2">
                                                {categoryFiltersOptions.map((cat) => {
                                                    const active = categoryFilters.includes(cat.key)
                                                    const disabled = cat.key === "other" ? !hasOtherCategories : categoryCounts[cat.key] === 0
                                                    return (
                                                        <button
                                                            key={cat.key}
                                                            onClick={() => {
                                                                setCategoryFilters((prev) =>
                                                                    prev.includes(cat.key)
                                                                        ? prev.filter((c) => c !== cat.key)
                                                                        : [...prev, cat.key]
                                                                )
                                                            }}
                                                            className={cn(
                                                                "px-3 py-1.5 text-xs font-medium rounded-full border transition-colors",
                                                                active
                                                                    ? "bg-emerald-500/20 text-emerald-400 border-emerald-500/30"
                                                                    : "bg-slate-800 text-slate-400 border-slate-700 hover:text-slate-200",
                                                                disabled && "opacity-50"
                                                            )}
                                                        >
                                                            {cat.label}
                                                        </button>
                                                    )
                                                })}
                                            </div>
                                        </div>
                                    </div>
                                )}

                                {comments.length > 0 && (
                                    <div className="flex flex-wrap gap-3">
                                        {severityCounts.critical > 0 && (
                                            <Badge className="bg-red-500/10 text-red-400 border-red-500/30">
                                                <span className="mr-2 inline-block h-2 w-2 rounded-full bg-red-400" />
                                                {severityCounts.critical} Critical
                                            </Badge>
                                        )}
                                        {severityCounts.major > 0 && (
                                            <Badge className="bg-orange-500/10 text-orange-400 border-orange-500/30">
                                                <span className="mr-2 inline-block h-2 w-2 rounded-full bg-orange-400" />
                                                {severityCounts.major} Major
                                            </Badge>
                                        )}
                                        {severityCounts.minor > 0 && (
                                            <Badge className="bg-yellow-500/10 text-yellow-400 border-yellow-500/30">
                                                <span className="mr-2 inline-block h-2 w-2 rounded-full bg-yellow-300" />
                                                {severityCounts.minor} Minor
                                            </Badge>
                                        )}
                                        {severityCounts.nitpick > 0 && (
                                            <Badge className="bg-blue-500/10 text-blue-400 border-blue-500/30">
                                                <span className="mr-2 inline-block h-2 w-2 rounded-full bg-blue-300" />
                                                {severityCounts.nitpick} Nitpick
                                            </Badge>
                                        )}
                                    </div>
                                )}

                                <div className="space-y-4">
                                    {filteredComments.map((comment, idx) => (
                                        <motion.div
                                            key={comment.id}
                                            initial={{ opacity: 0, y: 20 }}
                                            animate={{ opacity: 1, y: 0 }}
                                            transition={{ delay: idx * 0.05 }}
                                        >
                                            <CommentCard
                                                comment={comment}
                                                language={filename.split('.').pop() || 'python'}
                                            />
                                        </motion.div>
                                    ))}
                                </div>
                            </>
                        )}
                    </div>
                </div>
            </main>
        </div>
    )
}
