import Link from "next/link";
import { ArrowRight, Bot, FileText, Search, Zap } from "lucide-react";
import { Button } from "@/components/ui/button";

export default function HomePage() {
  return (
    <div className="min-h-screen bg-gradient-to-b from-slate-950 via-slate-900 to-indigo-950 text-white">
      <header className="mx-auto flex max-w-6xl items-center justify-between px-6 py-6">
        <span className="text-xl font-bold">AI Job Agent</span>
        <Link href="/dashboard">
          <Button>Open Dashboard</Button>
        </Link>
      </header>

      <section className="mx-auto max-w-6xl px-6 py-24 text-center">
        <h1 className="text-5xl font-bold tracking-tight sm:text-6xl">
          Automate Your Entire
          <span className="block text-indigo-400">Job Application Lifecycle</span>
        </h1>
        <p className="mx-auto mt-6 max-w-2xl text-lg text-slate-300">
          Search jobs, match against your profile, generate tailored resumes and cover letters,
          auto-apply with approval, and track everything in one dashboard.
        </p>
        <div className="mt-10 flex justify-center gap-4">
          <Link href="/dashboard">
            <Button size="lg" className="gap-2">
              Get Started <ArrowRight className="h-4 w-4" />
            </Button>
          </Link>
          <Link href="/dashboard/jobs">
            <Button size="lg" variant="outline" className="border-slate-600 bg-transparent text-white hover:bg-slate-800">
              Search Jobs
            </Button>
          </Link>
        </div>
      </section>

      <section className="mx-auto grid max-w-6xl gap-6 px-6 pb-24 sm:grid-cols-2 lg:grid-cols-4">
        {[
          { icon: Search, title: "Multi-Platform Search", desc: "LinkedIn, Indeed, Greenhouse, and more" },
          { icon: FileText, title: "Tailored Resumes", desc: "ATS-optimized PDF & DOCX per job" },
          { icon: Bot, title: "AI Matching", desc: "Explainable scores with skill gap analysis" },
          { icon: Zap, title: "Auto Apply", desc: "Playwright automation with approval gates" },
        ].map(({ icon: Icon, title, desc }) => (
          <div key={title} className="rounded-xl border border-slate-700 bg-slate-800/50 p-6">
            <Icon className="h-8 w-8 text-indigo-400" />
            <h3 className="mt-4 font-semibold">{title}</h3>
            <p className="mt-2 text-sm text-slate-400">{desc}</p>
          </div>
        ))}
      </section>
    </div>
  );
}
