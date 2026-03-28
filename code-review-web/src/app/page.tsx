import { UploadZone } from "@/components/upload-zone";
import { Sparkles, Zap, Shield } from "lucide-react";

export default function Home() {
  return (
    <main className="min-h-screen text-white overflow-hidden relative aurora-bg selection:bg-emerald-500/20">
      <div className="absolute inset-0 pointer-events-none opacity-60">
        <div className="absolute inset-0 bg-[radial-gradient(circle_at_top,_rgba(59,130,246,0.12),transparent_55%)]" />
        <div className="absolute inset-0 bg-[radial-gradient(circle_at_15%_35%,_rgba(43,214,196,0.18),transparent_55%)]" />
        <div className="absolute inset-0 bg-[radial-gradient(circle_at_85%_20%,_rgba(247,201,107,0.16),transparent_45%)]" />
      </div>

      <div className="relative z-10 max-w-7xl mx-auto px-6 pt-10 pb-24">
        <header className="flex flex-col gap-4 md:flex-row md:items-center md:justify-between">
          <div className="flex items-center gap-4">
            <div className="p-4 rounded-full bg-white border border-slate-200/10">
              <img
                src="/primemover-logo.png"
                alt="PrimeMover logo"
                className="w-9 h-9 object-contain"
              />
            </div>
            <div>
              <div className="text-2xl md:text-3xl font-display font-semibold tracking-tight text-slate-100">
                PrimeMover
              </div>
              <div className="text-base text-slate-200">AI Code Review Studio</div>
            </div>
          </div>
          <div className="flex flex-wrap items-center gap-2 text-xs text-slate-400">
            <span className="px-3 py-1 rounded-full border border-slate-700 bg-slate-900/40">Local LLM</span>
            <span className="px-3 py-1 rounded-full border border-slate-700 bg-slate-900/40">Privacy-first</span>
            <span className="px-3 py-1 rounded-full border border-slate-700 bg-slate-900/40">Multi-agent</span>
          </div>
        </header>

        <div className="mt-14 grid grid-cols-1 lg:grid-cols-[1.1fr_0.9fr] gap-12 items-start">
          <section className="space-y-8">
            <div className="inline-flex items-center gap-2 rounded-full border border-emerald-500/30 bg-emerald-500/10 px-4 py-1.5 text-emerald-200 text-sm">
              <Sparkles className="w-4 h-4" />
              AI-Powered Code Reviews
            </div>

            <h1 className="text-5xl md:text-7xl font-display font-semibold leading-[0.95] text-white">
              Precision code review,
              <span className="block text-emerald-400">delivered in minutes.</span>
            </h1>

            <p className="text-lg text-slate-300 max-w-xl leading-relaxed">
              PrimeMover blends specialist AI reviewers with human-grade summaries. Get bugs, security gaps,
              and performance risks flagged with actionable, committable fixes.
            </p>

            <div className="flex flex-wrap items-center gap-6 text-slate-400 text-sm">
              <div className="flex items-center gap-2">
                <Zap className="w-5 h-5 text-amber-300" />
                <span>Instant multi-agent analysis</span>
              </div>
              <div className="flex items-center gap-2">
                <Shield className="w-5 h-5 text-emerald-400" />
                <span>Security-first reviews</span>
              </div>
            </div>
          </section>

          <section className="surface-card rounded-3xl p-8 space-y-6">
            <div className="text-xs uppercase tracking-[0.2em] text-slate-400">How it works</div>
            <div className="space-y-4">
              {[
                { title: "Upload code or repo", text: "ZIPs, folders, and GitHub repos with nested trees." },
                { title: "AI agents go to work", text: "Security, correctness, performance, style, i18n." },
                { title: "Export actionable fixes", text: "PDF/Markdown reports and committable snippets." },
              ].map((item) => (
                <div key={item.title} className="flex items-start gap-3">
                  <div className="w-2.5 h-2.5 rounded-full bg-emerald-400 mt-2" />
                  <div>
                    <div className="text-slate-100 font-medium">{item.title}</div>
                    <div className="text-sm text-slate-400">{item.text}</div>
                  </div>
                </div>
              ))}
            </div>
            <div className="grid grid-cols-3 gap-4 text-center">
              <div className="rounded-2xl border border-slate-800 bg-slate-900/40 py-4">
                <div className="text-2xl font-semibold text-white">6</div>
                <div className="text-xs text-slate-500">Agents</div>
              </div>
              <div className="rounded-2xl border border-slate-800 bg-slate-900/40 py-4">
                <div className="text-2xl font-semibold text-white">3</div>
                <div className="text-xs text-slate-500">Export formats</div>
              </div>
              <div className="rounded-2xl border border-slate-800 bg-slate-900/40 py-4">
                <div className="text-2xl font-semibold text-white">Local</div>
                <div className="text-xs text-slate-500">Inference</div>
              </div>
            </div>
          </section>
        </div>

        <div className="mt-16">
          <UploadZone />
        </div>
      </div>
    </main>
  );
}
