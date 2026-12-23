import { FormEvent, useState } from "react";
import { api, errorMessage, Question } from "../../api";
import { Alert, Button, Card, PriorityBadge, Textarea, Input } from "../../ui";

interface Props {
  question: Question;
  onChanged: () => void;
}

export function QuestionCard({ question, onChanged }: Props) {
  const [answer, setAnswer] = useState("");
  const [editing, setEditing] = useState(false);
  const [text, setText] = useState(question.text);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const resolved = question.status === "resolved";

  async function run(action: () => Promise<unknown>) {
    setBusy(true);
    setError(null);
    try {
      await action();
      onChanged();
    } catch (e) {
      setError(errorMessage(e));
    } finally {
      setBusy(false);
    }
  }

  function submitAnswer(e: FormEvent<HTMLFormElement>) {
    e.preventDefault();
    if (!answer.trim()) return setError("Write an answer before submitting.");
    run(async () => {
      await api.post(`/questions/${question.id}/answer`, { answer: answer.trim() });
      setAnswer("");
    });
  }

  function saveText() {
    run(async () => {
      await api.put(`/questions/${question.id}`, { text: text.trim() });
      setEditing(false);
    });
  }

  return (
    <Card className={resolved ? "opacity-80" : ""}>
      <div className="flex flex-wrap items-center gap-2">
        <PriorityBadge value={question.priority} />
        <span className="rounded-full border border-gold/40 px-2.5 py-0.5 text-xs capitalize">{question.category}</span>
        <span className={`rounded-full px-2.5 py-0.5 text-xs ${resolved ? "bg-forest text-ivory" : "bg-gold/15 text-[#7a6236]"}`}>
          {resolved ? "Resolved" : "Open"}
        </span>
      </div>

      {editing ? (
        <div className="mt-3 space-y-2">
          <Input value={text} onChange={(e) => setText(e.target.value)} />
          <div className="flex gap-2">
            <Button onClick={saveText} disabled={busy}>Save question</Button>
            <Button variant="ghost" onClick={() => { setEditing(false); setText(question.text); }}>Cancel</Button>
          </div>
        </div>
      ) : (
        <p className="mt-3 font-medium text-forest">{question.text}</p>
      )}

      {error && <div className="mt-3"><Alert>{error}</Alert></div>}

      {question.answer_history.length > 0 && (
        <ul className="mt-3 space-y-1 border-l-2 border-gold pl-3 text-sm">
          {question.answer_history.map((h, i) => (
            <li key={i}><span className="font-medium">{h.answer}</span> <span className="text-xs text-charcoal/50">by {h.by}</span></li>
          ))}
        </ul>
      )}

      {!resolved && (
        <form onSubmit={submitAnswer} className="mt-4 space-y-3">
          <Textarea rows={2} placeholder="Write the answer" value={answer} onChange={(e) => setAnswer(e.target.value)} />
          <div className="flex flex-wrap gap-2">
            <Button type="submit" disabled={busy}>Submit answer</Button>
            <Button type="button" variant="outline" disabled={busy} onClick={() => run(() => api.put(`/questions/${question.id}`, { status: "resolved" }))}>
              Mark resolved
            </Button>
            {!editing && <Button type="button" variant="ghost" onClick={() => setEditing(true)}>Edit wording</Button>}
          </div>
        </form>
      )}
      {resolved && (
        <div className="mt-3">
          <Button variant="ghost" disabled={busy} onClick={() => run(() => api.put(`/questions/${question.id}`, { status: "open" }))}>Reopen</Button>
        </div>
      )}
    </Card>
  );
}
