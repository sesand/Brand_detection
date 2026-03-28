"use client"

import * as React from "react"
import { useRouter } from "next/navigation"
import { ArrowLeft, Download, FileCode2, AlertCircle, CheckCircle2, XCircle, FolderTree, ChevronDown, ChevronRight, Circle } from "lucide-react"
import { motion } from "framer-motion"
import { Button } from "@/components/ui/button"
import { Card } from "@/components/ui/card"
import { Badge } from "@/components/ui/badge"
import { CommentCard } from "@/components/comment-card"
import { cn } from "@/lib/utils"

export default function ProjectReviewPage() {
    const router = useRouter()
    const [projectData, setProjectData] = React.useState<any>(null)
    const [selectedFile, setSelectedFile] = React.useState<string | null>(null)
    const [showTree, setShowTree] = React.useState(true)
    const [severityFilters, setSeverityFilters] = React.useState<string[]>([])
    const [categoryFilters, setCategoryFilters] = React.useState<string[]>([])

    React.useEffect(() => {
        const data = sessionStorage.getItem('projectReviewData')
        if (data) {
            const parsed = JSON.parse(data)
            setProjectData(parsed)
            if (parsed.file_reviews && parsed.file_reviews.length > 0) {
                const firstWithIssues = parsed.file_reviews.find((r: any) => (r.comments || []).length > 0)
                setSelectedFile((firstWithIssues || parsed.file_reviews[0]).file)
            }
        }
    }, [])

    React.useEffect(() => {
        setSeverityFilters([])
        setCategoryFilters([])
    }, [selectedFile])

    const normalizeBranding = (text: string) => {
        return text
            .replace(/@coderabbitai\[bot\]/gi, "@primemoverai[bot]")
            .replace(/CodeRabbit/gi, "PrimeMover")
    }

    const handleExport = async (format: 'json' | 'markdown' | 'pdf') => {
        try {
            const response = await fetch(`http://localhost:8000/api/export/${format}`, {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json',
                },
                body: JSON.stringify(projectData),
            })

            if (!response.ok) throw new Error('Export failed')

            if (format === 'pdf') {
                const blob = await response.blob()
                const url = window.URL.createObjectURL(blob)
                const a = document.createElement('a')
                a.href = url
                a.download = 'code-review-report.pdf'
                a.click()
            } else {
                const data = await response.json()
                const blob = new Blob([data.content], { type: 'text/plain' })
                const url = window.URL.createObjectURL(blob)
                const a = document.createElement('a')
                a.href = url
                a.download = data.filename
                a.click()
            }
        } catch (error) {
            console.error('Export error:', error)
        }
    }

    if (!projectData) {
        return (
            <div className="min-h-screen bg-[#030712] flex items-center justify-center">
                <div className="text-center">
                    <h2 className="text-2xl font-bold text-white mb-4">No project data found</h2>
                    <Button onClick={() => router.push('/')}>Go Back</Button>
                </div>
            </div>
        )
    }

    const selectedReview = projectData.file_reviews?.find((r: any) => r.file === selectedFile)
    const normalizeCommentSeverity = (value: string | undefined) => {
        const v = (value || "").toLowerCase()
        return (v === "nitpick" || v === "trivial") ? "nitpick" : v || "minor"
    }
    const selectedComments = selectedReview?.comments || []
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
    const getCategoryKey = (comment: any) => (comment.category || "general").toLowerCase()
    selectedComments.forEach((comment: any) => {
        const cat = getCategoryKey(comment)
        categoryCounts[cat] = (categoryCounts[cat] || 0) + 1
    })
    const hasOtherCategories = selectedComments.some((comment: any) => !knownCategorySet.has(getCategoryKey(comment)))
    const filteredComments = selectedComments.filter((c: any) => {
        const sev = normalizeCommentSeverity(c.severity)
        const cat = getCategoryKey(c)
        const sevOk = severityFilters.length === 0 || severityFilters.includes(sev)
        const catOk =
            categoryFilters.length === 0 ||
            categoryFilters.includes(cat) ||
            (categoryFilters.includes("other") && !knownCategorySet.has(cat))
        return sevOk && catOk
    })

    return (
        <main className="min-h-screen text-white aurora-bg">
            <div className="border-b border-slate-800/60 bg-slate-950/70 backdrop-blur sticky top-0 z-50">
                <div className="max-w-7xl mx-auto px-6 py-4">
                    <div className="flex flex-wrap items-center justify-between gap-4">
                        <div className="flex items-center gap-4">
                            <Button
                                variant="ghost"
                                size="sm"
                                onClick={() => router.push('/')}
                                className="text-slate-400 hover:text-white"
                            >
                                <ArrowLeft className="w-4 h-4 mr-2" />
                                New Review
                            </Button>
                            <div>
                                <h1 className="text-2xl font-semibold text-white font-display">{projectData.project_name}</h1>
                                <p className="text-sm text-slate-400">
                                    {projectData.total_files} files | {projectData.total_issues} issues found
                                </p>
                            </div>
                        </div>
                        <div className="flex items-center gap-2">
                            <Button
                                variant="ghost"
                                size="sm"
                                onClick={() => handleExport('json')}
                                className="text-slate-300 hover:text-white"
                            >
                                <Download className="w-4 h-4 mr-2" />
                                JSON
                            </Button>
                            <Button
                                variant="ghost"
                                size="sm"
                                onClick={() => handleExport('markdown')}
                                className="text-slate-300 hover:text-white"
                            >
                                <Download className="w-4 h-4 mr-2" />
                                Markdown
                            </Button>
                            <Button
                                variant="premium"
                                size="sm"
                                onClick={() => handleExport('pdf')}
                            >
                                <Download className="w-4 h-4 mr-2" />
                                Export PDF
                            </Button>
                        </div>
                    </div>
                </div>
            </div>

            <div className="max-w-7xl mx-auto px-6 py-10 space-y-8">
                <div className="grid grid-cols-1 md:grid-cols-2 xl:grid-cols-5 gap-4">
                    <Card className="p-6 surface-card rounded-2xl">
                        <div className="flex items-center justify-between">
                            <div>
                                <p className="text-sm text-slate-400">Total Issues</p>
                                <p className="text-3xl font-semibold text-white mt-2">{projectData.total_issues}</p>
                            </div>
                            <AlertCircle className="w-8 h-8 text-slate-500" />
                        </div>
                    </Card>
                    <Card className="p-6 rounded-2xl border border-red-500/30 bg-red-500/10">
                        <div className="flex items-center justify-between">
                            <div>
                                <p className="text-sm text-red-300">Critical</p>
                                <p className="text-3xl font-semibold text-red-200 mt-2">{projectData.critical_issues?.length || 0}</p>
                            </div>
                            <XCircle className="w-8 h-8 text-red-400/70" />
                        </div>
                    </Card>
                    <Card className="p-6 rounded-2xl border border-orange-500/30 bg-orange-500/10">
                        <div className="flex items-center justify-between">
                            <div>
                                <p className="text-sm text-orange-300">Major</p>
                                <p className="text-3xl font-semibold text-orange-200 mt-2">{projectData.major_issues?.length || 0}</p>
                            </div>
                            <AlertCircle className="w-8 h-8 text-orange-400/70" />
                        </div>
                    </Card>
                    <Card className="p-6 rounded-2xl border border-yellow-500/30 bg-yellow-500/10">
                        <div className="flex items-center justify-between">
                            <div>
                                <p className="text-sm text-yellow-300">Minor</p>
                                <p className="text-3xl font-semibold text-yellow-200 mt-2">{projectData.minor_issues?.length || 0}</p>
                            </div>
                            <CheckCircle2 className="w-8 h-8 text-yellow-400/70" />
                        </div>
                    </Card>
                    <Card className="p-6 rounded-2xl border border-blue-500/30 bg-blue-500/10">
                        <div className="flex items-center justify-between">
                            <div>
                                <p className="text-sm text-blue-300">Nitpick</p>
                                <p className="text-3xl font-semibold text-blue-200 mt-2">
                                    {projectData.nitpick_issues?.length ?? projectData.trivial_issues?.length ?? 0}
                                </p>
                            </div>
                            <Circle className="w-8 h-8 text-blue-400/80" />
                        </div>
                    </Card>
                </div>

                {projectData.project_summary && (
                    <Card className="p-6 surface-card rounded-2xl">
                        <h3 className="text-lg font-semibold text-white mb-4 flex items-center gap-2">
                            <AlertCircle className="w-5 h-5 text-emerald-400" />
                            AI Summary
                        </h3>
                        <div className="whitespace-pre-line text-sm text-slate-300">
                            {normalizeBranding(projectData.project_summary)}
                        </div>
                    </Card>
                )}

                <div className="grid grid-cols-1 lg:grid-cols-4 gap-6">
                    <div className="lg:col-span-1">
                        <Card className="p-4 surface-card rounded-2xl sticky top-24">
                            <button
                                onClick={() => setShowTree(!showTree)}
                                className="w-full flex items-center justify-between p-3 rounded-lg hover:bg-slate-800 transition-colors mb-4"
                            >
                                <div className="flex items-center gap-2">
                                    <FolderTree className="w-4 h-4 text-emerald-400" />
                                    <span className="font-medium text-white">Project Tree</span>
                                </div>
                                {showTree ? (
                                    <ChevronDown className="w-4 h-4 text-slate-500" />
                                ) : (
                                    <ChevronRight className="w-4 h-4 text-slate-500" />
                                )}
                            </button>

                            {showTree && (
                                <div className="mb-6 px-3">
                                    {projectData.project_tree ? (
                                        <pre className="text-[11px] leading-5 text-slate-400 whitespace-pre overflow-x-auto max-h-64">
                                            {projectData.project_tree}
                                        </pre>
                                    ) : (
                                        <div className="text-xs text-slate-500">Project tree unavailable.</div>
                                    )}
                                </div>
                            )}

                            {projectData.category_counts && (
                                <div className="mb-6 space-y-2">
                                    <div className="text-xs font-semibold text-slate-500 uppercase tracking-wider px-3">
                                        Insights
                                    </div>
                                    <div className="space-y-1">
                                        {Object.entries(projectData.category_counts).map(([cat, count]: [any, any]) => (
                                            <div key={cat} className="flex items-center justify-between px-3 py-1.5 text-xs text-slate-400">
                                                <span className="capitalize">{cat.replace('_', ' ')}</span>
                                                <Badge variant="outline" className="border-slate-700 text-slate-400 font-normal">
                                                    {count}
                                                </Badge>
                                            </div>
                                        ))}
                                    </div>
                                </div>
                            )}

                            <div className="text-xs font-semibold text-slate-500 uppercase tracking-wider mb-2">
                                Files ({projectData.file_reviews?.length || 0})
                            </div>
                            <div className="space-y-1 max-h-96 overflow-y-auto">
                                {projectData.file_reviews?.map((review: any) => (
                                    <button
                                        key={review.file}
                                        onClick={() => setSelectedFile(review.file)}
                                        className={`w-full flex items-center gap-2 px-3 py-2 rounded-lg text-sm transition-colors ${selectedFile === review.file
                                            ? 'bg-emerald-500/10 text-emerald-400'
                                            : 'hover:bg-slate-800 text-slate-400'
                                            }`}
                                    >
                                        <FileCode2 className="w-4 h-4 flex-shrink-0" />
                                        <span className="truncate text-left">{review.file}</span>
                                        {review.comments?.length > 0 && (
                                            <Badge
                                                variant={review.comments.some((c: any) => c.severity === 'critical') ? 'critical' : 'major'}
                                                className="ml-auto text-[10px] px-1 py-0 h-5"
                                            >
                                                {review.comments.length}
                                            </Badge>
                                        )}
                                    </button>
                                ))}
                            </div>
                        </Card>
                    </div>

                    <div className="lg:col-span-3 space-y-6">
                        {selectedReview && (
                            <>
                                <Card className="p-6 surface-card rounded-2xl">
                                    <h3 className="text-lg font-medium text-white mb-4 flex items-center gap-2">
                                        <FileCode2 className="w-5 h-5 text-emerald-400" />
                                        {selectedReview.file}
                                    </h3>
                                    <p className="text-slate-400">{normalizeBranding(selectedReview.summary || "")}</p>
                                    {selectedReview.comments?.length > 0 && (
                                        <div className="mt-4 flex items-center gap-4 text-sm">
                                            <span className="text-slate-500">
                                                {selectedReview.comments.length} issue{selectedReview.comments.length !== 1 ? 's' : ''} found
                                            </span>
                                        </div>
                                    )}
                                </Card>

                                {selectedReview.comments?.length > 0 && (
                                    <div className="surface-card rounded-2xl p-4 space-y-4">
                                        <div className="flex flex-wrap items-center gap-2">
                                            <span className="text-xs text-slate-500">Filters</span>
                                            <span className="text-[11px] text-slate-500">
                                                Showing {filteredComments.length} of {selectedComments.length}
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

                                <div className="space-y-4">
                                    {filteredComments.map((comment: any, idx: number) => (
                                        <motion.div
                                            key={comment.id || idx}
                                            initial={{ opacity: 0, y: 10 }}
                                            animate={{ opacity: 1, y: 0 }}
                                            transition={{ delay: idx * 0.05 }}
                                        >
                                            <CommentCard
                                                comment={{
                                                    ...comment,
                                                    id: comment.id || `comment-${idx}`
                                                }}
                                                language={selectedReview.file.split('.').pop() || 'python'}
                                            />
                                        </motion.div>
                                    ))}
                                </div>

                                {selectedReview.comments?.length === 0 && (
                                    <Card className="p-12 surface-card rounded-2xl text-center">
                                        <CheckCircle2 className="w-12 h-12 text-emerald-500 mx-auto mb-4" />
                                        <h3 className="text-lg font-medium text-white mb-2">No Issues Found</h3>
                                        <p className="text-slate-400">This file looks good!</p>
                                    </Card>
                                )}
                            </>
                        )}
                    </div>
                </div>
            </div>
        </main>
    )
}
