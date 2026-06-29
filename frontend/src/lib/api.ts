import { API_URL, DEMO_USER_ID } from "./utils";

type FetchOptions = RequestInit & { userId?: string };

export async function apiFetch<T>(path: string, options: FetchOptions = {}): Promise<T> {
  const { userId = DEMO_USER_ID, headers, ...rest } = options;
  const response = await fetch(`${API_URL}/api/v1${path}`, {
    ...rest,
    headers: {
      "Content-Type": "application/json",
      "X-User-Id": userId,
      ...headers,
    },
    cache: "no-store",
  });

  if (!response.ok) {
    const error = await response.text();
    throw new Error(error || `API error: ${response.status}`);
  }

  return response.json();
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
