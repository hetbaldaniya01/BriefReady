import { Link } from "react-router-dom";
import {
  AlertTriangle, ArrowRight, Briefcase, CheckCircle2, ClipboardList, FileSearch,
  GraduationCap, Mail, Search, Share2, ShieldCheck, Sparkles, Upload, Users, XCircle,
} from "lucide-react";

const STEPS = [
  { icon: Upload, title: "Submit the request", body: "Paste the client's message or upload a PDF or TXT file. The original text is stored exactly as written." },
  { icon: FileSearch, title: "Analyse with evidence", body: "Each requirement is linked to the words that support it, so nothing is invented." },
  { icon: ClipboardList, title: "Clarify the gaps", body: "Unclear, missing and conflicting items become prioritised questions. Each answer updates the brief." },
  { icon: Share2, title: "Agree with the client", body: "Share a private review link. The client comments, requests changes or approves the scope." },
];

const CLASSES = [
  { icon: CheckCircle2, title: "Confirmed", body: "Stated explicitly in the request, with the supporting quote shown beside it." },
  { icon: Search, title: "Unclear", body: "Mentioned but ambiguous, such as 'quickly' or 'modern'. The exact phrase is highlighted." },
  { icon: XCircle, title: "Missing", body: "Not in the request at all. Marked 'To be confirmed' and never filled with a guessed value." },
  { icon: AlertTriangle, title: "Conflict", body: "Two statements disagree, such as a 10-day deadline and a launch next month. Both are shown." },
];

const FEATURES = [
  "Evidence-linked requirement extraction",
  "Four-way classification with visual cues",
  "Prioritised clarification questions",
  "Editable project brief with revision history",
  "Private client review links with comments and approvals",
  "Scope change comparison against the approved brief",
];

const BENEFITS = [
  { icon: Briefcase, title: "For freelancers", body: "Turn vague briefs into a scope you can price and defend before work starts." },
  { icon: Users, title: "For agencies", body: "Give every project one shared, approved brief that the whole team and the client can see." },
  { icon: GraduationCap, title: "For students", body: "Show your team and supervisor exactly what the project must deliver, and what is still open." },
];

const FAQS = [
  { q: "Does BriefReady invent requirements?", a: "No. Every extracted item must quote the original text. Quotes that cannot be found in the request are removed." },
  { q: "Do I need an AI key?", a: "No. The rules engine works on its own. Add an LLM key to enable richer extraction; the app says which mode it used." },
  { q: "Can clients change the brief?", a: "Clients can comment, answer questions, request changes or approve. Nothing is approved automatically." },
  { q: "Is my data private?", a: "Projects are visible only to their owner. Client links are random, expire, and can be revoked at any time." },
];

export default function Landing() {
  return (
    <div className="min-h-screen bg-ivory text-charcoal">
      <header className="sticky top-0 z-10 border-b border-gold/30 bg-ivory/90 backdrop-blur">
        <div className="mx-auto flex max-w-6xl items-center justify-between gap-4 px-6 py-4">
          <Link to="/" className="font-serif text-2xl text-forest">BriefReady</Link>
          <nav className="hidden gap-6 text-sm md:flex">
            <Link to="/" className="hover:text-forest">Home</Link>
            <a href="#features" className="hover:text-forest">Features</a>
            <a href="#how" className="hover:text-forest">How It Works</a>
            <a href="#pricing" className="hover:text-forest">Pricing</a>
            <a href="#faq" className="hover:text-forest">FAQ</a>
          </nav>
          <div className="flex items-center gap-2">
            <Link to="/login" className="rounded-xl px-4 py-2 text-sm text-forest hover:bg-forest/5">Login</Link>
            <Link to="/register" className="rounded-xl bg-forest px-4 py-2 text-sm text-ivory hover:bg-forest/90">Get Started</Link>
          </div>
        </div>
      </header>

      <section className="mx-auto grid max-w-6xl items-center gap-12 px-6 py-20 md:grid-cols-2">
        <div>
          <p className="mb-4 text-sm uppercase tracking-[0.2em] text-gold">From unclear requests to approved requirements</p>
          <h1 className="text-4xl leading-tight text-forest md:text-5xl">Turn Unclear Requests Into Clear Project Requirements.</h1>
          <p className="mt-5 text-lg text-charcoal/75">
            BriefReady analyses client requests, finds what is missing or contradictory, asks the right questions, and produces a brief your client can review and approve.
          </p>
          <div className="mt-8 flex flex-wrap gap-3">
            <Link to="/register" className="inline-flex items-center gap-2 rounded-xl bg-forest px-6 py-3 text-ivory hover:bg-forest/90">
              Start Analysing <ArrowRight className="h-4 w-4" />
            </Link>
            <a href="#features" className="inline-flex items-center rounded-xl border border-gold px-6 py-3 text-forest hover:bg-gold/10">
              Explore Features
            </a>
          </div>
        </div>

        <div className="rounded-3xl border border-gold/40 bg-white p-6 shadow-lg">
          <p className="mb-4 text-xs uppercase tracking-wide text-charcoal/50">Illustrative preview</p>
          <div className="space-y-3">
            {[
              { cls: "bg-forest/10 text-forest", label: "Confirmed", text: "Budget: $4,500" },
              { cls: "bg-gold/15 text-[#7a6236]", label: "Unclear", text: "\"quickly\" has no measurable deadline" },
              { cls: "bg-charcoal/10 text-charcoal", label: "Missing", text: "Acceptance criteria: To be confirmed" },
              { cls: "bg-red-50 text-red-800", label: "Conflict", text: "\"within 10 days\" vs \"next month\"" },
            ].map((row) => (
              <div key={row.label} className="flex items-center gap-3 rounded-xl border border-gold/20 p-3">
                <span className={`rounded-full px-2.5 py-0.5 text-xs font-medium ${row.cls}`}>{row.label}</span>
                <span className="text-sm">{row.text}</span>
              </div>
            ))}
          </div>
        </div>
      </section>

      <section className="bg-white/60 py-16">
        <div className="mx-auto max-w-6xl px-6">
          <h2 className="text-3xl text-forest">The problem with vague briefs</h2>
          <p className="mt-4 max-w-3xl text-charcoal/75">
            Scope is discovered halfway through a project, not at the start. Deadlines contradict each other, budgets are missing, and nobody agrees on what done looks like. BriefReady surfaces those gaps before you commit.
          </p>
        </div>
      </section>

      <section id="how" className="mx-auto max-w-6xl px-6 py-16">
        <h2 className="text-3xl text-forest">How BriefReady Works</h2>
        <div className="mt-8 grid gap-5 md:grid-cols-4">
          {STEPS.map((step, i) => (
            <div key={step.title} className="rounded-2xl border border-gold/30 bg-white p-5">
              <step.icon className="h-6 w-6 text-gold" />
              <p className="mt-3 text-xs text-charcoal/50">Step {i + 1}</p>
              <h3 className="mt-1 text-lg text-forest">{step.title}</h3>
              <p className="mt-2 text-sm text-charcoal/75">{step.body}</p>
            </div>
          ))}
        </div>
      </section>

      <section className="bg-forest py-16 text-ivory">
        <div className="mx-auto max-w-6xl px-6">
          <h2 className="text-3xl">Four evidence classifications</h2>
          <div className="mt-8 grid gap-5 md:grid-cols-4">
            {CLASSES.map((c) => (
              <div key={c.title} className="rounded-2xl border border-gold/40 bg-ivory/5 p-5">
                <c.icon className="h-6 w-6 text-lightgold" />
                <h3 className="mt-3 text-lg text-lightgold">{c.title}</h3>
                <p className="mt-2 text-sm text-ivory/80">{c.body}</p>
              </div>
            ))}
          </div>
        </div>
      </section>

      <section id="features" className="mx-auto max-w-6xl px-6 py-16">
        <h2 className="text-3xl text-forest">Main features</h2>
        <ul className="mt-6 grid gap-3 md:grid-cols-2">
          {FEATURES.map((f) => (
            <li key={f} className="flex items-center gap-3 rounded-xl border border-gold/30 bg-white p-4">
              <ShieldCheck className="h-5 w-5 shrink-0 text-gold" />
              <span>{f}</span>
            </li>
          ))}
        </ul>
      </section>

      <section className="bg-white/60 py-16">
        <div className="mx-auto max-w-6xl px-6">
          <h2 className="text-3xl text-forest">Built for freelancers, agencies and students</h2>
          <div className="mt-8 grid gap-5 md:grid-cols-3">
            {BENEFITS.map((b) => (
              <div key={b.title} className="rounded-2xl border border-gold/30 bg-ivory p-6">
                <b.icon className="h-6 w-6 text-gold" />
                <h3 className="mt-3 text-lg text-forest">{b.title}</h3>
                <p className="mt-2 text-sm text-charcoal/75">{b.body}</p>
              </div>
            ))}
          </div>
        </div>
      </section>

      <section id="pricing" className="mx-auto max-w-6xl px-6 py-16">
        <h2 className="text-3xl text-forest">Pricing</h2>
        <div className="mt-6 max-w-md rounded-2xl border border-gold/40 bg-white p-6 shadow-sm">
          <Sparkles className="h-6 w-6 text-gold" />
          <h3 className="mt-3 text-xl text-forest">Hackathon preview</h3>
          <p className="mt-2 text-sm text-charcoal/75">Full access to analysis, clarifications, briefs, sharing and scope checks while the preview runs.</p>
          <Link to="/register" className="mt-5 inline-block rounded-xl bg-forest px-5 py-2.5 text-sm text-ivory hover:bg-forest/90">Create a free account</Link>
        </div>
      </section>

      <section id="faq" className="bg-white/60 py-16">
        <div className="mx-auto max-w-4xl px-6">
          <h2 className="text-3xl text-forest">Frequently asked questions</h2>
          <div className="mt-6 space-y-3">
            {FAQS.map((f) => (
              <details key={f.q} className="group rounded-xl border border-gold/30 bg-ivory p-4">
                <summary className="cursor-pointer list-none font-medium text-forest">{f.q}</summary>
                <p className="mt-3 text-sm text-charcoal/75">{f.a}</p>
              </details>
            ))}
          </div>
        </div>
      </section>

      <footer className="border-t border-gold/30 bg-forest text-ivory">
        <div className="mx-auto grid max-w-6xl gap-8 px-6 py-10 md:grid-cols-3">
          <div>
            <p className="font-serif text-xl text-lightgold">BriefReady</p>
            <p className="mt-2 text-sm text-ivory/70">From unclear requests to approved project requirements.</p>
          </div>
          <div className="text-sm">
            <p className="mb-2 text-lightgold">Contact</p>
            <a className="inline-flex items-center gap-2 hover:text-gold" href="mailto:hello@briefready.app">
              <Mail className="h-4 w-4" /> hello@briefready.app
            </a>
          </div>
          <div className="text-sm">
            <p className="mb-2 text-lightgold">Links</p>
            <div className="flex flex-col gap-1">
              <a className="hover:text-gold" href="https://github.com" target="_blank" rel="noreferrer">GitHub</a>
              <a className="hover:text-gold" href="https://www.linkedin.com" target="_blank" rel="noreferrer">LinkedIn</a>
              <Link className="hover:text-gold" to="/login">Login</Link>
            </div>
          </div>
        </div>
        <p className="border-t border-ivory/10 py-4 text-center text-xs text-ivory/60">© BriefReady. All rights reserved.</p>
      </footer>
    </div>
  );
}
