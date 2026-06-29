import { type ClassValue, clsx } from "clsx";
import { twMerge } from "tailwind-merge";

export function cn(...inputs: ClassValue[]) {
  return twMerge(clsx(inputs));
}

export const API_URL = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000";
export const DEMO_USER_ID = "00000000-0000-0000-0000-000000000001";

/** Enterprise API wraps payloads as { success, data, meta } */
export interface ApiEnvelope<T> {
  success: boolean;
  data: T;
  meta?: { timestamp?: string; request_id?: string };
  error?: { code: string; message: string };
}

type FetchOptions = RequestInit & { userId?: string; token?: string };

function authHeaders(userId: string, token?: string): Record<string, string> {
  const headers: Record<string, string> = {
    "Content-Type": "application/json",
    "X-User-Id": userId,
  };
  if (token) {
    headers.Authorization = `Bearer ${token}`;
  }
  return headers;
}

export async function apiFetch<T>(path: string, options: FetchOptions = {}): Promise<T> {
  const { userId = DEMO_USER_ID, token, headers, ...rest } = options;
  const response = await fetch(`${API_URL}/api/v1${path}`, {
    ...rest,
    headers: {
      ...authHeaders(userId, token),
      ...headers,
    },
    cache: "no-store",
  });

  if (!response.ok) {
    const error = await response.text();
    throw new Error(error || `API error: ${response.status}`);
  }

  const body = (await response.json()) as ApiEnvelope<T> | T;

  if (body && typeof body === "object" && "success" in body && "data" in body) {
    const envelope = body as ApiEnvelope<T>;
    if (!envelope.success) {
      throw new Error(envelope.error?.message || "API request failed");
    }
    return envelope.data;
  }

  return body as T;
}

/** Map enterprise job search response to dashboard Job[] */
export interface JobSearchResult {
  job_ids?: string[];
  count?: number;
  jobs?: Array<{
    title?: string;
    company?: string;
    location?: string;
    description?: string;
    apply_url?: string;
    skills?: string[];
    source?: string;
    salary?: string;
  }>;
}

export function mapSearchJobsToDashboard(result: JobSearchResult): Job[] {
  const jobs = result.jobs || [];
  return jobs.map((job, index) => ({
    id: result.job_ids?.[index] || `${job.source || "job"}:${job.company}:${job.title}:${index}`,
    title: job.title || "Untitled Role",
    company: job.company || "Unknown",
    location: job.location || "",
    source: job.source || "unknown",
    apply_url: job.apply_url || "",
    required_skills: job.skills || [],
  }));
}

export interface Application {
  id: string;
  job_id: string;
  status: string;
  notes?: string;
  ats_score?: number;
  created_at: string;
  job?: Job;
}

export interface Job {
  id: string;
  title: string;
  company: string;
  location?: string;
  source: string;
  apply_url: string;
  required_skills: string[];
  salary_min?: number;
  salary_max?: number;
}

export interface Analytics {
  total: number;
  by_status: Record<string, number>;
  applications_this_week: number;
  avg_match_score: number;
}

export interface UserProfile {
  desired_titles: string[];
  skills: string[];
  years_experience: number;
  preferred_locations: string[];
  work_mode: string;
  salary_min?: number;
  salary_max?: number;
  master_resume: Record<string, unknown>;
}
