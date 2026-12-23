import { FormEvent, useCallback, useEffect, useState } from "react";
import { api, CATEGORIES, errorMessage, Question } from "../../api";
import { Alert, Button, Card, Empty, Field, Input, Select, Spinner } from "../../ui";
import { QuestionCard } from "./QuestionCard";

interface Props {
  projectId: number;
  onChanged: () => void;
}

export default function QuestionsTab({ projectId, onChanged }: Props) {
  const [questions, setQuestions] = useState<Question[] | null>(null);
  const [filter, setFilter] = useState<"open" | "resolved" | "all">("open");
  const [error, setError] = useState<string | null>(null);
  const [newText, setNewText] = useState("");
  const [priority, setPriority] = useState("medium");
  const [category, setCategory] = useState("functional");

  const load = useCallback(() => {
    const params = filter === "all" ? {} : { status: filter };
    return api.get<Question[]>(`/projects/${projectId}/questions`, { params })
      .then((r) => { setQuestions(r.data); setError(null); })
      .catch((e) => setError(errorMessage(e)));
  }, [projectId, filter]);

  useEffect(() => { load(); }, [load]);

  function refresh() {
    load();
    onChanged();
  }

  async function addQuestion(e: FormEvent<HTMLFormElement>) {
    e.preventDefault();
    if (newText.trim().length < 3) return setError("Write the question in at least 3 characters.");
    try {
      await api.post(`/projects/${projectId}/questions`, { text: newText.trim(), priority, category });
      setNewText("");
      refresh();
    } catch (err) {
      setError(errorMessage(err));
    }
  }

  return (
    <div className="space-y-6">
      {error && <Alert>{error}</Alert>}
      <Alert tone="info">
        Answering a question marks its requirement as confirmed, records who answered and when, and refreshes the brief's pending decisions.
      </Alert>

      <Card>
        <form onSubmit={addQuestion} className="grid gap-4 md:grid-cols-[1fr_180px_180px_auto] md:items-end">
          <Field label="Add a custom question"><Input value={newText} onChange={(e) => setNewText(e.target.value)} placeholder="e.g. Who signs off the final design?" /></Field>
          <Field label="Priority">
            <Select value={priority} onChange={(e) => setPriority(e.target.value)}>
              <option value="high">High</option>
              <option value="medium">Medium</option>
              <option value="low">Low</option>
            </Select>
          </Field>
          <Field label="Category">
            <Select value={category} onChange={(e) => setCategory(e.target.value)}>
              {CATEGORIES.map((c) => <option key={c} value={c}>{c}</option>)}
            </Select>
          </Field>
          <Button type="submit">Add question</Button>
        </form>
      </Card>

      <div className="flex gap-2">
        {(["open", "resolved", "all"] as const).map((f) => (
          <button
            key={f}
            onClick={() => setFilter(f)}
            className={`rounded-full border px-3 py-1 text-sm capitalize ${filter === f ? "border-forest bg-forest text-ivory" : "border-gold/40 bg-white"}`}
          >
            {f}
          </button>
        ))}
      </div>

      {!questions && !error && <Spinner />}
      {questions && questions.length === 0 && (
        <Empty title={filter === "open" ? "No open questions" : "No questions here"}>
          Questions are generated from unclear, missing and conflicting requirements.
        </Empty>
      )}
      <div className="space-y-4">
        {questions?.map((q) => <QuestionCard key={q.id} question={q} onChanged={refresh} />)}
      </div>
    </div>
  );
}
