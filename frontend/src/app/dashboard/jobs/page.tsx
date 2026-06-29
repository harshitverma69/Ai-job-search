"use client";

import { useState } from "react";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Badge } from "@/components/ui/badge";
import { apiFetch, Job, JobSearchResult, mapSearchJobsToDashboard } from "@/lib/api";

export default function JobsPage() {
  const [jobs, setJobs] = useState<Job[]>([]);
  const [loading, setLoading] = useState(false);
  const [title, setTitle] = useState("Software Engineer");
  const [location, setLocation] = useState("Remote");

  const searchJobs = async () => {
    setLoading(true);
    try {
      const results = await apiFetch<JobSearchResult>("/jobs/search", {
        method: "POST",
        body: JSON.stringify({
          titles: [title],
          locations: [location],
          limit: 20,
        }),
      });
      setJobs(mapSearchJobsToDashboard(results));
    } catch (err) {
      console.error(err);
    } finally {
      setLoading(false);
    }
  };

  const saveApplication = async (jobId: string) => {
    await apiFetch("/applications", {
      method: "POST",
      body: JSON.stringify({ job_id: jobId, status: "saved" }),
    });
    alert("Job saved to applications!");
  };

  return (
    <div className="space-y-8">
      <div>
        <h1 className="text-3xl font-bold">Job Search</h1>
        <p className="text-slate-500">Search across LinkedIn, Indeed, Greenhouse, and more</p>
      </div>

      <Card>
        <CardContent className="flex flex-wrap gap-4 pt-6">
          <input
            className="rounded-md border px-3 py-2"
            value={title}
            onChange={(e) => setTitle(e.target.value)}
            placeholder="Job title"
          />
          <input
            className="rounded-md border px-3 py-2"
            value={location}
            onChange={(e) => setLocation(e.target.value)}
            placeholder="Location"
          />
          <Button onClick={searchJobs} disabled={loading}>
            {loading ? "Searching..." : "Search Jobs"}
          </Button>
        </CardContent>
      </Card>

      <div className="grid gap-4">
        {jobs.map((job) => (
          <Card key={job.id}>
            <CardHeader className="flex flex-row items-start justify-between">
              <div>
                <CardTitle>{job.title}</CardTitle>
                <p className="text-sm text-slate-500">
                  {job.company} · {job.location} · {job.source}
                </p>
              </div>
              {job.salary_min && (
                <Badge>${job.salary_min.toLocaleString()} - ${job.salary_max?.toLocaleString()}</Badge>
              )}
            </CardHeader>
            <CardContent>
              <div className="mb-4 flex flex-wrap gap-2">
                {job.required_skills?.map((skill) => (
                  <Badge key={skill} variant="secondary">
                    {skill}
                  </Badge>
                ))}
              </div>
              <div className="flex gap-2">
                <Button size="sm" onClick={() => saveApplication(job.id)}>
                  Save
                </Button>
                <Button size="sm" variant="outline" asChild>
                  <a href={job.apply_url} target="_blank" rel="noopener noreferrer">
                    View
                  </a>
                </Button>
              </div>
            </CardContent>
          </Card>
        ))}
      </div>
    </div>
  );
}
