import { FormEvent, ReactNode, useState } from "react";
import { Link, useLocation, useNavigate, useSearchParams } from "react-router-dom";
import { api, errorMessage, User } from "../api";
import { useAuth } from "../auth";
import { Alert, Button, Field, Input } from "../ui";

function AuthShell({ title, subtitle, children }: { title: string; subtitle: string; children: ReactNode }) {
  return (
    <div className="grid min-h-screen place-items-center bg-ivory p-6">
      <div className="w-full max-w-md">
        <Link to="/" className="mb-6 block text-center font-serif text-3xl text-forest">BriefReady</Link>
        <div className="rounded-3xl border border-gold/40 bg-white p-8 shadow-lg">
          <h1 className="text-2xl text-forest">{title}</h1>
          <p className="mb-6 mt-1 text-sm text-charcoal/70">{subtitle}</p>
          {children}
        </div>
      </div>
    </div>
  );
}

export function Login() {
  const { signIn } = useAuth();
  const navigate = useNavigate();
  const location = useLocation();
  const from = (location.state as { from?: string } | null)?.from ?? "/app";
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);

  async function submit(e: FormEvent<HTMLFormElement>) {
    e.preventDefault();
    setError(null);
    if (!email.trim() || !password) {
      setError("Enter your email and password.");
      return;
    }
    setBusy(true);
    try {
      const { data } = await api.post<{ access_token: string; user: User }>("/auth/login", { email, password });
      signIn(data.access_token, data.user);
      navigate(from, { replace: true });
    } catch (err) {
      setError(errorMessage(err));
    } finally {
      setBusy(false);
    }
  }

  return (
    <AuthShell title="Welcome back" subtitle="Log in to continue your analyses.">
      <form onSubmit={submit} className="space-y-4">
        {error && <Alert>{error}</Alert>}
        <Field label="Email">
          <Input type="email" autoComplete="email" value={email} onChange={(e) => setEmail(e.target.value)} />
        </Field>
        <Field label="Password">
          <Input type="password" autoComplete="current-password" value={password} onChange={(e) => setPassword(e.target.value)} />
        </Field>
        <Button type="submit" disabled={busy} className="w-full">{busy ? "Logging in..." : "Log in"}</Button>
      </form>
      <div className="mt-5 flex justify-between text-sm">
        <Link className="text-forest hover:underline" to="/forgot-password">Forgot password?</Link>
        <Link className="text-forest hover:underline" to="/register">Create an account</Link>
      </div>
    </AuthShell>
  );
}

export function Register() {
  const { signIn } = useAuth();
  const navigate = useNavigate();
  const [form, setForm] = useState({ name: "", email: "", password: "", confirm: "" });
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);

  async function submit(e: FormEvent<HTMLFormElement>) {
    e.preventDefault();
    setError(null);
    if (!form.name.trim()) return setError("Enter your name.");
    if (!/^[^@\s]+@[^@\s]+\.[^@\s]+$/.test(form.email)) return setError("Enter a valid email address.");
    if (form.password.length < 8) return setError("Use at least 8 characters for your password.");
    if (form.password !== form.confirm) return setError("The passwords do not match.");
    setBusy(true);
    try {
      const { data } = await api.post<{ access_token: string; user: User }>("/auth/register", {
        name: form.name, email: form.email, password: form.password,
      });
      signIn(data.access_token, data.user);
      navigate("/app", { replace: true });
    } catch (err) {
      setError(errorMessage(err));
    } finally {
      setBusy(false);
    }
  }

  const set = (key: keyof typeof form) => (e: React.ChangeEvent<HTMLInputElement>) =>
    setForm((f) => ({ ...f, [key]: e.target.value }));

  return (
    <AuthShell title="Create your account" subtitle="Start turning client requests into clear briefs.">
      <form onSubmit={submit} className="space-y-4">
        {error && <Alert>{error}</Alert>}
        <Field label="Full name"><Input value={form.name} onChange={set("name")} /></Field>
        <Field label="Email"><Input type="email" value={form.email} onChange={set("email")} /></Field>
        <Field label="Password" hint="At least 8 characters.">
          <Input type="password" autoComplete="new-password" value={form.password} onChange={set("password")} />
        </Field>
        <Field label="Confirm password">
          <Input type="password" autoComplete="new-password" value={form.confirm} onChange={set("confirm")} />
        </Field>
        <Button type="submit" disabled={busy} className="w-full">{busy ? "Creating account..." : "Create account"}</Button>
      </form>
      <p className="mt-5 text-center text-sm">
        Already registered? <Link className="text-forest hover:underline" to="/login">Log in</Link>
      </p>
    </AuthShell>
  );
}

export function ForgotPassword() {
  const [email, setEmail] = useState("");
  const [message, setMessage] = useState<string | null>(null);
  const [devToken, setDevToken] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);

  async function submit(e: FormEvent<HTMLFormElement>) {
    e.preventDefault();
    setError(null);
    setBusy(true);
    try {
      const { data } = await api.post<{ message: string; dev_reset_token?: string }>("/auth/forgot-password", { email });
      setMessage(data.message);
      setDevToken(data.dev_reset_token ?? null);
    } catch (err) {
      setError(errorMessage(err));
    } finally {
      setBusy(false);
    }
  }

  return (
    <AuthShell title="Forgot your password?" subtitle="We will create a reset link for your account.">
      <form onSubmit={submit} className="space-y-4">
        {error && <Alert>{error}</Alert>}
        {message && <Alert tone="success">{message}</Alert>}
        {devToken && (
          <Alert tone="info">
            Development mode has no email service, so here is your reset link:{" "}
            <Link className="font-medium text-forest underline" to={`/reset-password?token=${devToken}`}>Reset your password</Link>
          </Alert>
        )}
        <Field label="Email"><Input type="email" value={email} onChange={(e) => setEmail(e.target.value)} /></Field>
        <Button type="submit" disabled={busy} className="w-full">Send reset link</Button>
      </form>
      <p className="mt-5 text-center text-sm"><Link className="text-forest hover:underline" to="/login">Back to login</Link></p>
    </AuthShell>
  );
}

export function ResetPassword() {
  const [params] = useSearchParams();
  const token = params.get("token") ?? "";
  const [password, setPassword] = useState("");
  const [confirm, setConfirm] = useState("");
  const [message, setMessage] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);

  async function submit(e: FormEvent<HTMLFormElement>) {
    e.preventDefault();
    setError(null);
    if (password.length < 8) return setError("Use at least 8 characters.");
    if (password !== confirm) return setError("The passwords do not match.");
    setBusy(true);
    try {
      const { data } = await api.post<{ message: string }>("/auth/reset-password", { token, password });
      setMessage(data.message);
    } catch (err) {
      setError(errorMessage(err));
    } finally {
      setBusy(false);
    }
  }

  return (
    <AuthShell title="Choose a new password" subtitle="Reset links expire after 30 minutes.">
      <form onSubmit={submit} className="space-y-4">
        {!token && <Alert>This page needs a reset link from your email.</Alert>}
        {error && <Alert>{error}</Alert>}
        {message && (
          <Alert tone="success">
            {message} <Link className="font-medium underline" to="/login">Log in</Link>
          </Alert>
        )}
        <Field label="New password"><Input type="password" value={password} onChange={(e) => setPassword(e.target.value)} /></Field>
        <Field label="Confirm new password"><Input type="password" value={confirm} onChange={(e) => setConfirm(e.target.value)} /></Field>
        <Button type="submit" disabled={busy || !token} className="w-full">Update password</Button>
      </form>
    </AuthShell>
  );
}
