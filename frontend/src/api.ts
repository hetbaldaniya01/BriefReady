import axios from "axios";

export const TOKEN_KEY = "briefready_token";
export const api = axios.create({ baseURL: "/api" });

api.interceptors.request.use((config) => {
  const token = localStorage.getItem(TOKEN_KEY);
  if (token) config.headers.Authorization = `Bearer ${token}`;
  return config;
});

export const CLASSIFICATIONS = ["confirmed", "unclear", "missing", "conflict"] as const;
export const CATEGORIES = [
  "deliverable", "feature", "functional", "technical", "constraint",
  "deadline", "responsibility", "budget", "acceptance", "dependency",
] as const;
export type Classification = (typeof CLASSIFICATIONS)[number];

export function errorMessage(err: unknown): string {
  if (axios.isAxiosError(err)) {
    if (!err.response) return "The server could not be reached. Check that the backend is running.";
    const detail = err.response.data?.detail;
    if (typeof detail === "string") return detail;
    if (Array.isArray(detail)) return detail.map((d: { msg: string }) => d.msg).join(" ");
  }
  return "Something went wrong. Please try again.";
}

export function isStatus(err: unknown, status: number): boolean {
  return axios.isAxiosError(err) && err.response?.status === status;
}

export async function downloadFile(url: string, filename: string): Promise<void> {
  const res = await api.get(url, { responseType: "blob" });
  const href = URL.createObjectURL(res.data as Blob);
  const link = document.createElement("a");
  link.href = href;
  link.download = filename;
  link.click();
  URL.revokeObjectURL(href);
}

export function formatDate(value: string | null | undefined): string {
  if (!value) return "-";
  return new Date(value).toLocaleString(undefined, { dateStyle: "medium", timeStyle: "short" });
}

export interface User { id: number; name: string; email: string }
export interface Counts { confirmed: number; unclear: number; missing: number; conflict: number }

export interface ProjectSummary {
  id: number;
  name: string;
  description: string;
  client_name: string;
  category: string;
  deadline: string;
  status: string;
  analysis_mode: string;
  analysed_at: string | null;
  created_at: string | null;
  updated_at: string | null;
  counts: Counts;
  open_questions: number;
  has_brief: boolean;
}
export interface ProjectDetail extends ProjectSummary {
  original_request: string;
  source_filename: string | null;
}

export interface Evidence { quote: string; start: number; end: number }
export interface Requirement {
  id: number;
  project_id: number;
  title: string;
  description: string;
  category: string;
  classification: Classification;
  explanation: string;
  confidence: number;
  origin: string;
  user_edited: boolean;
  evidence: Evidence[];
  history: Record<string, string>[];
  position: number;
  updated_at: string | null;
}
export interface Question {
  id: number;
  project_id: number;
  requirement_id: number | null;
  text: string;
  priority: string;
  category: string;
  about: string;
  status: string;
  answer: string;
  answer_history: { answer: string; by: string; at: string }[];
  updated_at: string | null;
  project_name?: string;
}
export interface Analysis { project: ProjectSummary; requirements: Requirement[]; questions: Question[] }

export interface Comment {
  id: number;
  author_role: string;
  author_name: string;
  kind: string;
  body: string;
  created_at: string | null;
}
export interface Share {
  id: number;
  project_id: number;
  token: string;
  status: string;
  revoked: boolean;
  expires_at: string | null;
  created_at: string | null;
  decided_at: string | null;
  comments: Comment[];
  project_name?: string;
}

export interface Brief {
  id: number;
  project_id: number;
  revision: number;
  updated_at: string | null;
  sections: Record<string, string>;
  section_titles: { key: string; label: string }[];
}

export interface ScopeItem { title: string; category: string; classification: string; quotes: string[] }
export interface ScopeChange {
  id: number;
  project_id: number;
  request_text: string;
  created_at: string | null;
  result: {
    new: ScopeItem[];
    removed: { title: string; quotes: string[] }[];
    modified: { title: string; before: string[]; after: ScopeItem }[];
    unchanged: { title: string; quotes: string[] }[];
    potential_scope_change: boolean;
  };
}

export interface Activity { id: number; message: string; created_at: string | null; project_id: number | null }
export interface DashboardData {
  stats: {
    total_projects: number;
    completed_analyses: number;
    pending_clarifications: number;
    approved_briefs: number;
  };
  classification_totals: Counts;
  recent_projects: ProjectSummary[];
  activity: Activity[];
}

export interface SharedView {
  project: { name: string; client_name: string; category: string; deadline: string; description: string };
  share: { id: number; status: string; expires_at: string | null; decided_at: string | null };
  brief: Brief | null;
  requirements: {
    id: number;
    title: string;
    description: string;
    category: string;
    classification: Classification;
    explanation: string;
    evidence: string[];
  }[];
  questions: Question[];
  comments: Comment[];
}
