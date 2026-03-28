"use client"

import * as React from "react"
import { UploadCloud, Github, FolderArchive, ArrowRight, Loader2, History, FileText, FolderTree } from "lucide-react"
import { motion, AnimatePresence } from "framer-motion"
import { Button } from "@/components/ui/button"
import { Card } from "@/components/ui/card"
import { cn } from "@/lib/utils"
import { useRouter } from "next/navigation"

export function UploadZone() {
    interface HistoryEntry {
        id: string
        type: "file" | "project"
        createdAt: string
        title: string
        data: any
        originalCode?: string
    }
    const [dragActive, setDragActive] = React.useState(false)
    const [uploading, setUploading] = React.useState(false)
    const [gitUrl, setGitUrl] = React.useState("")
    const [error, setError] = React.useState<string | null>(null)
    const [mode, setMode] = React.useState<"fast" | "deep">("fast")
    const [model, setModel] = React.useState<string>("")
    const [models, setModels] = React.useState<{ name: string; size?: number }[]>([])
    const [progress, setProgress] = React.useState<number | null>(null)
    const [status, setStatus] = React.useState<string | null>(null)
    const [historyEntries, setHistoryEntries] = React.useState<HistoryEntry[]>([])
    const [homeTab, setHomeTab] = React.useState<"upload" | "history">("upload")
    const folderInputRef = React.useRef<HTMLInputElement>(null)
    const skipZoneClickRef = React.useRef(false)
    const router = useRouter()
    const BACKEND_URL = "http://localhost:8000"
    const ASYNC_THRESHOLD_BYTES = 200 * 1024
    const HISTORY_KEY = "reviewHistory"
    const MAX_HISTORY = 20
    const computeUploadTimeout = (sizeBytes: number) => {
        const sizeMb = sizeBytes / (1024 * 1024)
        const base = 120000
        const perMb = 10000
        const max = 900000
        return Math.min(max, Math.max(base, base + Math.ceil(sizeMb) * perMb))
    }
    const makeId = () => {
        if (typeof crypto !== "undefined" && "randomUUID" in crypto) {
            return crypto.randomUUID()
        }
        return `${Date.now()}-${Math.random().toString(16).slice(2)}`
    }

    const saveHistoryEntry = (entry: {
        id: string
        type: "file" | "project"
        createdAt: string
        title: string
        data: any
        originalCode?: string
    }) => {
        try {
            const raw = localStorage.getItem(HISTORY_KEY)
            const existing = raw ? JSON.parse(raw) : []
            const next = [entry, ...existing].slice(0, MAX_HISTORY)
            localStorage.setItem(HISTORY_KEY, JSON.stringify(next))
        } catch {
            // Ignore history failures (private mode, storage full, etc.)
        }
        void persistHistoryEntry(entry)
    }

    const persistHistoryEntry = async (entry: {
        id: string
        type: "file" | "project"
        createdAt: string
        title: string
        data: any
        originalCode?: string
    }) => {
        try {
            await fetch(`${BACKEND_URL}/api/history`, {
                method: "POST",
                headers: { "Content-Type": "application/json" },
                body: JSON.stringify(entry),
            })
        } catch {
            // Ignore persistence failures
        }
    }

    const fetchWithTimeout = async (input: RequestInfo | URL, init: RequestInit = {}, timeoutMs = 120000) => {
        if (!Number.isFinite(timeoutMs) || timeoutMs <= 0) {
            return fetch(input, init)
        }
        const controller = new AbortController()
        const timeout = setTimeout(() => controller.abort(), timeoutMs)
        try {
            return await fetch(input, { ...init, signal: controller.signal })
        } finally {
            clearTimeout(timeout)
        }
    }

    const ensureBackendReady = async () => {
        if (typeof navigator !== "undefined" && !navigator.onLine) {
            throw new Error("You appear to be offline. Check your network connection.")
        }
        const res = await fetchWithTimeout(`${BACKEND_URL}/health`, {}, 8000)
        if (!res.ok) {
            throw new Error("Backend is not responding. Make sure FastAPI is running on localhost:8000.")
        }
    }

    React.useEffect(() => {
        const loadModels = async () => {
            try {
                const res = await fetchWithTimeout(`${BACKEND_URL}/api/models`, {}, 8000)
                if (!res.ok) return
                const data = await res.json()
                const list = (data.models || []).map((m: any) => ({
                    name: m.name,
                    size: m.size,
                }))
                setModels(list)
            } catch {
                // Ignore model list failures
            }
        }
        loadModels()
        const loadHistory = async () => {
            try {
                const res = await fetch(`${BACKEND_URL}/api/history?limit=20`)
                if (res.ok) {
                    const data = await res.json()
                    const items = data.items || []
                    setHistoryEntries(items)
                    try {
                        localStorage.setItem(HISTORY_KEY, JSON.stringify(items))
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
                setHistoryEntries(raw ? JSON.parse(raw) : [])
            } catch {
                setHistoryEntries([])
            }
        }
        loadHistory()
    }, [])

    const applyHistoryEntry = (entry: HistoryEntry) => {
        if (entry.type === "project") {
            sessionStorage.setItem("projectReviewData", JSON.stringify(entry.data))
            router.push("/review/project")
            return
        }
        sessionStorage.setItem("reviewData", JSON.stringify(entry.data))
        if (entry.originalCode) {
            sessionStorage.setItem("originalCode", entry.originalCode)
        }
        router.push("/review")
    }

    const pollJob = async (jobId: string, originalCode?: string) => {
        setStatus("Queued…")
        setProgress(0)
        while (true) {
            let res: Response | null = null
            try {
                res = await fetchWithTimeout(`${BACKEND_URL}/api/jobs/${jobId}`, {}, 0)
            } catch (err: any) {
                if (err?.name === "AbortError") {
                    await new Promise((r) => setTimeout(r, 2000))
                    continue
                }
                throw err
            }
            if (!res.ok) {
                throw new Error("Failed to fetch job status.")
            }
            const job = await res.json()
            setProgress(job.progress ?? 0)
            setStatus(job.message || job.status)
            if (job.status === "completed") {
                const result = job.result
                if (job.kind === "project") {
                    sessionStorage.setItem('projectReviewData', JSON.stringify(result))
                    saveHistoryEntry({
                        id: makeId(),
                        type: "project",
                        createdAt: new Date().toISOString(),
                        title: job.meta?.filename || job.meta?.repo_url || "Project review",
                        data: result,
                    })
                    router.push('/review/project')
                } else {
                    sessionStorage.setItem('reviewData', JSON.stringify(result))
                    if (originalCode) {
                        sessionStorage.setItem('originalCode', originalCode)
                    }
                    saveHistoryEntry({
                        id: makeId(),
                        type: "file",
                        createdAt: new Date().toISOString(),
                        title: result?.filename || "File review",
                        data: result,
                        originalCode,
                    })
                    router.push('/review')
                }
                return
            }
            if (job.status === "failed") {
                throw new Error(job.error || "Job failed.")
            }
            await new Promise((r) => setTimeout(r, 2000))
        }
    }

    const handleDrag = (e: React.DragEvent) => {
        e.preventDefault()
        e.stopPropagation()
        if (e.type === "dragenter" || e.type === "dragover") {
            setDragActive(true)
        } else if (e.type === "dragleave") {
            setDragActive(false)
        }
    }

    const handleDrop = (e: React.DragEvent) => {
        e.preventDefault()
        e.stopPropagation()
        setDragActive(false)
        if (e.dataTransfer.files && e.dataTransfer.files.length > 0) {
            handleFilesSelect(e.dataTransfer.files)
        }
    }

    const handleZoneClick = (e: React.MouseEvent) => {
        if (skipZoneClickRef.current) {
            skipZoneClickRef.current = false
            return
        }
        const target = e.target as Element | null
        if (target?.closest?.('[data-folder-button="true"]')) {
            return
        }
        if (!uploading) {
            document.getElementById('file-upload')?.click()
        }
    }

    const handleFile = async (file: File) => {
        setUploading(true)
        setError(null)
        setProgress(null)
        setStatus(null)

        try {
            await ensureBackendReady()
            // Read file content
            const content = await file.text()

            // Determine language from file extension
            const ext = file.name.split('.').pop()?.toLowerCase()
            const languageMap: Record<string, string> = {
                'py': 'python',
                'js': 'javascript',
                'ts': 'typescript',
                'tsx': 'typescript',
                'jsx': 'javascript',
                'java': 'java',
                'cpp': 'cpp',
                'c': 'c',
                'go': 'go',
                'rs': 'rust',
                'rb': 'ruby',
                'php': 'php',
            }
            const language = languageMap[ext || ''] || 'text'

            // Send to FastAPI backend for multi-agent analysis (PrimeMover-style)
            const useAsync = file.size > ASYNC_THRESHOLD_BYTES
            if (useAsync) {
                const uploadTimeout = 0
                const response = await fetchWithTimeout(`${BACKEND_URL}/api/analyze/multi-agent/async`, {
                    method: 'POST',
                    headers: {
                        'Content-Type': 'application/json',
                    },
                    body: JSON.stringify({
                        code: content,
                        filename: file.name,
                        language,
                        mode,
                        model,
                    }),
                }, uploadTimeout)

                if (!response.ok) {
                    const errorData = await response.json().catch(() => ({}));
                    throw new Error(errorData.detail || 'Analysis failed');
                }
                const job = await response.json()
                await pollJob(job.job_id, content)
                return
            }

            const response = await fetchWithTimeout(`${BACKEND_URL}/api/analyze/multi-agent`, {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json',
                },
                body: JSON.stringify({
                    code: content,
                    filename: file.name,
                    language,
                    mode,
                    model,
                }),
            }, 600000)

            if (!response.ok) {
                const errorData = await response.json().catch(() => ({}));
                throw new Error(errorData.detail || 'Analysis failed');
            }

            const result = await response.json()
            saveHistoryEntry({
                id: makeId(),
                type: "file",
                createdAt: new Date().toISOString(),
                title: file.name,
                data: result,
                originalCode: content,
            })

            // Store result in sessionStorage for the review page
            sessionStorage.setItem('reviewData', JSON.stringify(result))
            sessionStorage.setItem('originalCode', content)

            // Navigate to review page
            router.push('/review')
        } catch (err: any) {
            console.error('Upload error:', err)
            const message = err?.name === "AbortError"
                ? "Request timed out. The backend or model may be busy."
                : (err?.message || 'Failed to analyze code. Make sure the FastAPI backend is running on localhost:8000')
            setError(message)
        } finally {
            setUploading(false)
        }
    }

    const handleGitSubmit = async (e: React.FormEvent) => {
        e.preventDefault()
        if (!gitUrl) return

        setUploading(true)
        setError(null)
        setProgress(null)
        setStatus(null)

        try {
            await ensureBackendReady()
            // Call GitHub analysis API
            const response = await fetchWithTimeout(`${BACKEND_URL}/api/analyze/github/async`, {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json',
                },
                body: JSON.stringify({
                    repo_url: gitUrl,
                    mode,
                    model,
                }),
            }, 60000)

            if (!response.ok) {
                const errorData = await response.json()
                throw new Error(errorData.detail || 'GitHub analysis failed')
            }

            const job = await response.json()
            await pollJob(job.job_id)
        } catch (err: any) {
            console.error('GitHub analysis error:', err)
            const message = err?.name === "AbortError"
                ? "Request timed out. The backend or model may be busy."
                : (err?.message || 'Failed to analyze GitHub repository. Make sure the URL is valid and the repo is public.')
            setError(message)
        } finally {
            setUploading(false)
        }
    }

    const handleZipFile = async (file: File) => {
        setUploading(true)
        setError(null)
        setProgress(null)
        setStatus(null)

        try {
            await ensureBackendReady()
            // Create form data
            const formData = new FormData()
            formData.append('file', file)
            formData.append('mode', mode)
            if (model) formData.append('model', model)

            // Send to project analysis API
            const uploadTimeout = 0
            const response = await fetchWithTimeout(`${BACKEND_URL}/api/analyze/project/async`, {
                method: 'POST',
                body: formData,
            }, uploadTimeout)

            if (!response.ok) {
                const errorData = await response.json()
                throw new Error(errorData.detail || 'Project analysis failed')
            }

            const job = await response.json()
            await pollJob(job.job_id)
        } catch (err: any) {
            console.error('ZIP analysis error:', err)
            const message = err?.name === "AbortError"
                ? "Request timed out. The backend or model may be busy."
                : (err?.message || 'Failed to analyze ZIP file. Make sure it\'s a valid project archive.')
            setError(message)
        } finally {
            setUploading(false)
        }
    }

    const handleMultiFiles = async (files: File[]) => {
        if (!files || files.length === 0) return
        setUploading(true)
        setError(null)
        setProgress(null)
        setStatus(null)

        try {
            await ensureBackendReady()
            const formData = new FormData()
            files.forEach((file) => {
                formData.append("files", file)
                formData.append("paths", file.name)
            })
            formData.append("mode", mode)
            formData.append("max_files", String(files.length))
            if (model) formData.append("model", model)

            const response = await fetchWithTimeout(`${BACKEND_URL}/api/analyze/project/folder/async`, {
                method: "POST",
                body: formData,
            }, 0)

            if (!response.ok) {
                const errorData = await response.json().catch(() => ({}))
                throw new Error(errorData.detail || "Multi-file analysis failed")
            }

            const job = await response.json()
            await pollJob(job.job_id)
        } catch (err: any) {
            console.error("Multi-file analysis error:", err)
            const message = err?.name === "AbortError"
                ? "Request timed out. The backend or model may be busy."
                : (err?.message || "Failed to analyze files. Make sure the backend is running.")
            setError(message)
        } finally {
            setUploading(false)
        }
    }

    const handleFolderUpload = async (files: FileList) => {
        if (!files || files.length === 0) return
        setUploading(true)
        setError(null)
        setProgress(null)
        setStatus(null)

        try {
            await ensureBackendReady()
            const formData = new FormData()
            const fileArray = Array.from(files)
            const hasRelativePath = fileArray.some((f) => (f as File & { webkitRelativePath?: string }).webkitRelativePath)
            if (!hasRelativePath) {
                throw new Error("Folder upload is not supported in this browser. Please zip the folder and upload the ZIP.")
            }
            fileArray.forEach((file) => {
                formData.append("files", file)
                const relPath = (file as File & { webkitRelativePath?: string }).webkitRelativePath || file.name
                formData.append("paths", relPath)
            })
            formData.append("mode", mode)
            formData.append("max_files", String(fileArray.length))
            if (model) formData.append("model", model)

            const response = await fetchWithTimeout(`${BACKEND_URL}/api/analyze/project/folder/async`, {
                method: "POST",
                body: formData,
            }, 0)

            if (!response.ok) {
                const errorData = await response.json().catch(() => ({}))
                throw new Error(errorData.detail || "Folder analysis failed")
            }

            const job = await response.json()
            await pollJob(job.job_id)
        } catch (err: any) {
            console.error("Folder analysis error:", err)
            const message = err?.name === "AbortError"
                ? "Request timed out. The backend or model may be busy."
                : (err?.message || "Failed to analyze folder. Make sure the backend is running.")
            setError(message)
        } finally {
            if (folderInputRef.current) {
                folderInputRef.current.value = ""
            }
            setUploading(false)
        }
    }

    const handleFilesSelect = async (files: FileList | File[]) => {
        const fileArray = Array.isArray(files) ? files : Array.from(files)
        if (fileArray.length === 0) return
        if (fileArray.length === 1) {
            const file = fileArray[0]
            if (file.name.endsWith('.zip')) {
                await handleZipFile(file)
            } else {
                await handleFile(file)
            }
            return
        }
        await handleMultiFiles(fileArray)
    }

    return (
        <div className="w-full max-w-5xl mx-auto space-y-8">
            <Card className="p-4 surface-card rounded-3xl">
                <div className="flex items-center gap-2">
                    <button
                        onClick={() => setHomeTab("upload")}
                        className={cn(
                            "px-3 py-1.5 text-xs rounded-full border transition-colors",
                            homeTab === "upload"
                                ? "bg-emerald-500/20 text-emerald-300 border-emerald-500/30"
                                : "bg-slate-800 text-slate-400 border-slate-700 hover:text-slate-200"
                        )}
                    >
                        Upload
                    </button>
                    <button
                        onClick={() => setHomeTab("history")}
                        className={cn(
                            "px-3 py-1.5 text-xs rounded-full border transition-colors",
                            homeTab === "history"
                                ? "bg-emerald-500/20 text-emerald-300 border-emerald-500/30"
                                : "bg-slate-800 text-slate-400 border-slate-700 hover:text-slate-200"
                        )}
                    >
                        History
                    </button>
                    <span className="ml-auto text-[11px] text-slate-500">
                        {historyEntries.length} saved review{historyEntries.length !== 1 ? "s" : ""}
                    </span>
                </div>
            </Card>
            {homeTab === "upload" && (
                <>
            <Card className="p-5 surface-card rounded-3xl">
                <div className="flex flex-col md:flex-row md:items-center gap-4">
                    <div className="flex items-center gap-2">
                        <span className="text-xs text-slate-400">Mode</span>
                        <div className="flex items-center gap-2">
                            <button
                                onClick={() => setMode("fast")}
                                className={cn(
                                    "px-3 py-1 text-xs rounded-full border",
                                    mode === "fast"
                                        ? "bg-emerald-500/20 text-emerald-300 border-emerald-500/30"
                                        : "bg-slate-800 text-slate-400 border-slate-700 hover:text-slate-200"
                                )}
                            >
                                Fast
                            </button>
                            <button
                                onClick={() => setMode("deep")}
                                className={cn(
                                    "px-3 py-1 text-xs rounded-full border",
                                    mode === "deep"
                                        ? "bg-emerald-500/20 text-emerald-300 border-emerald-500/30"
                                        : "bg-slate-800 text-slate-400 border-slate-700 hover:text-slate-200"
                                )}
                            >
                                Deep
                            </button>
                        </div>
                    </div>
                    <div className="flex-1" />
                    <div className="flex items-center gap-2">
                        <span className="text-xs text-slate-400">Model</span>
                        <select
                            value={model}
                            onChange={(e) => setModel(e.target.value)}
                            className="bg-slate-950 border border-slate-700 rounded-lg px-3 py-1 text-xs text-slate-200 focus:outline-none focus:ring-2 focus:ring-emerald-500/50"
                        >
                            <option value="">Auto</option>
                            {models.map((m) => (
                                <option key={m.name} value={m.name}>
                                    {m.name}
                                </option>
                            ))}
                        </select>
                    </div>
                </div>
                <div className="mt-2 text-[11px] text-slate-500">
                    Fast mode uses fewer agents and fewer files for speed. Deep mode is slower but more thorough.
                </div>
            </Card>
            {error && (
                <motion.div
                    initial={{ opacity: 0, y: -10 }}
                    animate={{ opacity: 1, y: 0 }}
                    className="bg-red-500/10 border border-red-500/50 rounded-lg p-4 text-red-400 text-sm"
                >
                    {error}
                </motion.div>
            )}

            <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
                {/* File Upload Option */}
                <div
                    className={cn(
                        "relative group cursor-pointer border-2 border-dashed border-slate-700/70 rounded-3xl p-10 transition-all duration-300 hover:border-emerald-500/50 hover:bg-slate-800/30",
                        dragActive ? "border-emerald-500 bg-emerald-500/10" : "",
                        uploading ? "pointer-events-none" : ""
                    )}
                    onDragEnter={handleDrag}
                    onDragLeave={handleDrag}
                    onDragOver={handleDrag}
                    onDrop={handleDrop}
                    onClick={handleZoneClick}
                >
                    <div className="flex flex-col items-center justify-center space-y-4 text-center">
                        <div className="p-4 rounded-full bg-slate-800/80 group-hover:bg-emerald-500/20 transition-colors">
                            <FolderArchive className="w-8 h-8 text-slate-400 group-hover:text-emerald-400" />
                        </div>
                        <div>
                            <h3 className="text-lg font-semibold text-white">Upload Files</h3>
                            <p className="text-sm text-slate-400 mt-1">Drag code files or ZIP archives here (multiple files supported)</p>
                            <p className="text-xs text-slate-500 mt-1">.py, .js, .ts, .tsx, .jsx, .java, .cpp, .c, .go, .rs, .rb, .php, .html, .css, .json, .md, .yml, .yaml, .toml, .zip</p>
                        </div>
                        <input
                            id="file-upload"
                            type="file"
                            multiple
                            accept=".py,.js,.ts,.tsx,.jsx,.java,.cpp,.c,.go,.rs,.rb,.php,.html,.css,.json,.md,.yml,.yaml,.toml,.zip"
                            className="hidden"
                            onChange={(e) => e.target.files && handleFilesSelect(e.target.files)}
                        />
                        <input
                            id="folder-upload"
                            type="file"
                            ref={folderInputRef}
                            multiple
                            className="hidden"
                            {...({ webkitdirectory: "", directory: "" } as any)}
                            onChange={(e) => e.target.files && handleFolderUpload(e.target.files)}
                        />
                        <button
                            type="button"
                            data-folder-button="true"
                            onMouseDown={(e) => {
                                skipZoneClickRef.current = true
                                e.stopPropagation()
                            }}
                            onClick={(e) => {
                                e.stopPropagation()
                                if (!uploading) {
                                    folderInputRef.current?.click()
                                }
                            }}
                            className="text-xs text-emerald-300 border border-emerald-500/30 rounded-full px-3 py-1 hover:bg-emerald-500/10 transition-colors"
                        >
                            Upload Folder
                        </button>
                    </div>

                    {uploading && (
                        <div className="absolute inset-0 z-10 flex items-center justify-center bg-slate-950/80 rounded-2xl backdrop-blur-sm">
                            <div className="flex flex-col items-center space-y-3">
                                <Loader2 className="w-8 h-8 text-emerald-500 animate-spin" />
                                <span className="text-sm font-medium text-emerald-300">
                                    {status || "Analyzing with PrimeMover AI..."}
                                </span>
                                {typeof progress === "number" && (
                                    <div className="w-40 h-1.5 bg-slate-800 rounded-full overflow-hidden">
                                        <div
                                            className="h-full bg-emerald-500 transition-all"
                                            style={{ width: `${Math.min(100, Math.max(0, progress))}%` }}
                                        />
                                    </div>
                                )}
                                <p className="text-[10px] text-slate-500 max-w-[160px] leading-tight">
                                    Large uploads may take several minutes. You can leave this open while it runs.
                                </p>
                            </div>
                        </div>
                    )}
                </div>

                {/* Git Repo Option */}
                <Card className="p-10 flex flex-col items-center justify-center text-center space-y-6 border-slate-700/70 bg-slate-900/40 hover:border-slate-600 transition-colors rounded-3xl">
                    <div className="p-4 rounded-full bg-slate-800/80">
                        <Github className="w-8 h-8 text-slate-400" />
                    </div>
                    <div>
                        <h3 className="text-lg font-semibold text-white">Public Repository</h3>
                        <p className="text-sm text-slate-400 mt-1">Review any public GitHub repo</p>
                    </div>
                    <form onSubmit={handleGitSubmit} className="w-full relative">
                        <input
                            type="text"
                            placeholder="github.com/username/repo"
                            value={gitUrl}
                            onChange={(e) => setGitUrl(e.target.value)}
                            className="w-full bg-slate-950 border border-slate-700 rounded-lg px-4 py-2 pr-10 text-sm focus:outline-none focus:ring-2 focus:ring-emerald-500/50 focus:border-emerald-500 placeholder:text-slate-600"
                        />
                        <button
                            type="submit"
                            className="absolute right-2 top-1/2 -translate-y-1/2 p-1 rounded-md text-slate-400 hover:text-emerald-400 hover:bg-slate-800 transition-colors"
                        >
                            <ArrowRight className="w-4 h-4" />
                        </button>
                    </form>
                </Card>
            </div>
            </>
            )}

            {homeTab === "history" && (
            <Card className="p-6 surface-card rounded-3xl">
                <div className="flex items-center gap-2 mb-4">
                    <History className="w-4 h-4 text-emerald-400" />
                    <h3 className="text-sm font-semibold text-white">Review History</h3>
                </div>
                {historyEntries.length === 0 ? (
                    <div className="text-xs text-slate-500">No history yet. Run a review to see it here.</div>
                ) : (
                    <div className="space-y-2">
                        {historyEntries.slice(0, 8).map((entry) => {
                            const issueCount = entry.type === "project"
                                ? entry.data?.total_issues || 0
                                : entry.data?.comments?.length || 0
                            return (
                                <button
                                    key={entry.id}
                                    onClick={() => applyHistoryEntry(entry)}
                                    className="w-full flex items-center gap-3 px-3 py-2 rounded-lg text-left text-sm hover:bg-slate-800 transition-colors"
                                >
                                    <div className="p-2 rounded-md bg-slate-800">
                                        {entry.type === "project" ? (
                                            <FolderTree className="w-4 h-4 text-emerald-400" />
                                        ) : (
                                            <FileText className="w-4 h-4 text-emerald-400" />
                                        )}
                                    </div>
                                    <div className="min-w-0 flex-1">
                                        <div className="truncate text-slate-200">{entry.title}</div>
                                        <div className="text-[10px] text-slate-500">
                                            {new Date(entry.createdAt).toLocaleString()}
                                        </div>
                                    </div>
                                    <span className="text-[10px] text-slate-400 border border-slate-700 rounded-full px-2 py-0.5">
                                        {issueCount} issue{issueCount !== 1 ? "s" : ""}
                                    </span>
                                </button>
                            )
                        })}
                    </div>
                )}
            </Card>
            )}
        </div>
    )
}
