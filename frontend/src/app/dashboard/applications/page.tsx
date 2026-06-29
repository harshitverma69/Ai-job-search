import { apiFetch, Application } from "@/lib/api";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Badge } from "@/components/ui/badge";

const STATUSES = ["saved", "applied", "interview", "assessment", "offer", "rejected", "withdrawn"];

export default async function ApplicationsPage() {
  let applications: Application[] = [];
  try {
    applications = await apiFetch<Application[]>("/applications");
  } catch {
    applications = [];
  }

  const grouped = STATUSES.reduce(
    (acc, status) => {
      acc[status] = applications.filter((a) => a.status === status);
      return acc;
    },
    {} as Record<string, Application[]>
  );

  return (
    <div className="space-y-8">
      <div>
        <h1 className="text-3xl font-bold">Applications</h1>
        <p className="text-slate-500">Kanban-style pipeline tracking</p>
      </div>

      <div className="grid gap-4 overflow-x-auto lg:grid-cols-4 xl:grid-cols-7">
        {STATUSES.map((status) => (
          <Card key={status} className="min-w-[200px]">
            <CardHeader className="pb-2">
              <CardTitle className="flex items-center justify-between text-sm capitalize">
                {status}
                <Badge variant="secondary">{grouped[status]?.length || 0}</Badge>
              </CardTitle>
            </CardHeader>
            <CardContent className="space-y-2">
              {(grouped[status] || []).map((app) => (
                <div key={app.id} className="rounded-lg border bg-slate-50 p-3 text-sm">
                  <p className="font-medium">{app.job?.title || "Role"}</p>
                  <p className="text-xs text-slate-500">{app.job?.company}</p>
                  {app.ats_score && (
                    <p className="mt-1 text-xs text-indigo-600">ATS: {app.ats_score}%</p>
                  )}
                </div>
              ))}
            </CardContent>
          </Card>
        ))}
      </div>
    </div>
  );
}
