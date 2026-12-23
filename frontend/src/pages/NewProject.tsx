import { FormEvent, useState } from "react";
import { useNavigate } from "react-router-dom";
import { Upload, FileText } from "lucide-react";
import { api, errorMessage, ProjectDetail } from "../api";
import { Alert, Button, Card, Field, Input, PageHeader, Select, Textarea } from "../ui";

const CATEGORIES = ["Website", "Web app", "Mobile app", "Branding", "Content", "Research", "Other"];
const ALLOWED_EXTENSIONS = ["pdf", "txt"];
const MAX_BYTES = 5 * 1024 * 1024;

interface FormState {
  name: string;
  description: string;
  client_name: string;
  category: string;
  deadline: string;
  original_request: string;
}

export default function NewProject() {
  const navigate = useNavigate();
  const [mode, setMode] = useState<"paste" | "upload">("paste");
  const [form, setForm] = useState<FormState>({
    name: "", description: "", client_name: "", category: "", deadline: "", original_request: "",
  });
  const [file, setFile] = useState<File | null>(null);
  const [errors, setErrors] = useState<Record<string, string>>({});
  const [formError, setFormError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);

  const set = (key: keyof FormState) => (e: React.ChangeEvent<HTMLInputElement | HTMLTextAreaElement | HTMLSelectElement>) =>
    setForm((f) => ({ ...f, [key]: e.target.value }));

  function validate(): Record<string, string> {
    const found: Record<string, string> = {};
    if (!form.name.trim()) found.name = "Give the project a name.";
    if (mode === "paste") {
      if (!form.original_request.trim()) found.original_request = "Paste the project request before analysing.";
    } else if (!file) {
      found.file = "Choose a PDF or TXT file.";
    } else {
      const ext = file.name.split(".").pop()?.toLowerCase() ?? "";
      if (!ALLOWED_EXTENSIONS.includes(ext)) found.file = "Unsupported file type. Use a PDF or TXT file.";
      else if (file.size > MAX_BYTES) found.file = "The file is larger than 5 MB.";
      else if (file.size === 0) found.file = "The file is empty.";
    }
    return found;
  }

  async function submit(e: FormEvent<HTMLFormElement>) {
    e.preventDefault();
    setFormError(null);
    const found = validate();
    setErrors(found);
    if (Object.keys(found).length > 0) return;

    setBusy(true);
    try {
      let id: number;
      if (mode === "paste") {
        const { data } = await api.post<ProjectDetail>("/projects", form);
        id = data.id;
      } else {
        const body = new FormData();
        body.append("name", form.name);
        body.append("description", form.description);
        body.append("client_name", form.client_name);
        body.append("category", form.category);
        body.append("deadline", form.deadline);
        body.append("file", file as File);
        const { data } = await api.post<ProjectDetail>("/projects/upload", body);
        id = data.id;
      }
      navigate(`/app/projects/${id}`);
    } catch (err) {
      setFormError(errorMessage(err));
    } finally {
      setBusy(false);
    }
  }

  return (
    <div>
      <PageHeader title="New Analysis" subtitle="Describe the project and paste the client's request or upload it. The original text is kept exactly as written." />
      <form onSubmit={submit} className="grid gap-6 xl:grid-cols-3">
        <Card className="space-y-4 xl:col-span-1">
          <h2 className="text-lg text-forest">Project details</h2>
          <Field label="Project name" error={errors.name}>
            <Input value={form.name} onChange={set("name")} placeholder="e.g. Acme online shop" />
          </Field>
          <Field label="Client name" hint="Optional">
            <Input value={form.client_name} onChange={set("client_name")} />
          </Field>
          <Field label="Category">
            <Select value={form.category} onChange={set("category")}>
              <option value="">Select a category</option>
              {CATEGORIES.map((c) => <option key={c} value={c}>{c}</option>)}
            </Select>
          </Field>
          <Field label="Deadline" hint="Optional. Leave blank if the client has not given one.">
            <Input type="date" value={form.deadline} onChange={set("deadline")} />
          </Field>
          <Field label="Short description" hint="Optional">
            <Textarea rows={3} value={form.description} onChange={set("description")} />
          </Field>
        </Card>

        <Card className="space-y-4 xl:col-span-2">
          <div className="flex gap-2">
            <Button variant={mode === "paste" ? "primary" : "outline"} type="button" onClick={() => setMode("paste")}>
              <FileText className="h-4 w-4" /> Paste requirements
            </Button>
            <Button variant={mode === "upload" ? "primary" : "outline"} type="button" onClick={() => setMode("upload")}>
              <Upload className="h-4 w-4" /> Upload PDF or TXT
            </Button>
          </div>

          {formError && <Alert>{formError}</Alert>}

          {mode === "paste" ? (
            <Field label="Original project request" error={errors.original_request} hint="Paste the client's email, brief or notes.">
              <Textarea
                rows={16}
                value={form.original_request}
                onChange={set("original_request")}
                placeholder="Build a modern e-commerce website quickly. We need around 20 product pages..."
              />
            </Field>
          ) : (
            <Field label="Document" error={errors.file} hint="PDF or TXT, up to 5 MB. Scanned PDFs need OCR first.">
              <input
                type="file"
                accept=".pdf,.txt,application/pdf,text/plain"
                onChange={(e) => setFile(e.target.files?.[0] ?? null)}
                className="block w-full rounded-xl border border-dashed border-gold/60 bg-white p-6 text-sm"
              />
              {file && <p className="text-sm text-charcoal/70">Selected: {file.name} ({Math.round(file.size / 1024)} KB)</p>}
            </Field>
          )}

          <div className="flex justify-end">
            <Button type="submit" disabled={busy}>{busy ? "Analysing..." : "Analyse Requirements"}</Button>
          </div>
        </Card>
      </form>
    </div>
  );
}
