import { apiFetch, Analytics, Application } from "@/lib/api";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Badge } from "@/components/ui/badge";

async function getAnalytics(): Promise<Analytics> {
  try {
    return await apiFetch<Analytics>("/applications/analytics");
  } catch {
    return { total: 0, by_status: {}, applications_this_week: 0, avg_match_score: 0 };
  }
}

async function getApplications(): Promise<Application[]> {
  try {
    return await apiFetch<Application[]>("/applications");
  } catch {
    return [];
  }
}

const statusVariant = (status: string) => {
  const map: Record<string, "default" | "success" | "warning" | "destructive" | "secondary"> = {
    applied: "default",
    interview: "success",
    offer: "success",
    rejected: "destructive",
    saved: "secondary",
    assessment: "warning",
  };
  return map[status] || "secondary";
};

export default async function DashboardPage() {
  const [analytics, applications] = await Promise.all([getAnalytics(), getApplications()]);

  return (
    <div className="space-y-8">
      <div>
        <h1 className="text-3xl font-bold text-slate-900">Dashboard</h1>
        <p className="mt-1 text-slate-500">Track your job search pipeline and analytics</p>
      </div>

      <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
        <Card>
          <CardHeader className="pb-2">
            <CardTitle className="text-sm font-medium text-slate-500">Total Applications</CardTitle>
          </CardHeader>
          <CardContent>
            <p className="text-3xl font-bold">{analytics.total}</p>
          </CardContent>
        </Card>
        <Card>
          <CardHeader className="pb-2">
            <CardTitle className="text-sm font-medium text-slate-500">This Week</CardTitle>
          </CardHeader>
          <CardContent>
            <p className="text-3xl font-bold">{analytics.applications_this_week}</p>
          </CardContent>
        </Card>
        <Card>
          <CardHeader className="pb-2">
            <CardTitle className="text-sm font-medium text-slate-500">Interviews</CardTitle>
          </CardHeader>
          <CardContent>
            <p className="text-3xl font-bold">{analytics.by_status.interview || 0}</p>
          </CardContent>
        </Card>
        <Card>
          <CardHeader className="pb-2">
            <CardTitle className="text-sm font-medium text-slate-500">Offers</CardTitle>
          </CardHeader>
          <CardContent>
            <p className="text-3xl font-bold">{analytics.by_status.offer || 0}</p>
          </CardContent>
        </Card>
      </div>

      <Card>
        <CardHeader>
          <CardTitle>Recent Applications</CardTitle>
        </CardHeader>
        <CardContent>
          {applications.length === 0 ? (
            <p className="text-slate-500">No applications yet. Search jobs to get started.</p>
          ) : (
            <div className="space-y-3">
              {applications.slice(0, 8).map((app) => (
                <div key={app.id} className="flex items-center justify-between rounded-lg border p-4">
                  <div>
                    <p className="font-medium">{app.job?.title || "Unknown Role"}</p>
                    <p className="text-sm text-slate-500">{app.job?.company}</p>
                  </div>
                  <Badge variant={statusVariant(app.status)}>{app.status}</Badge>
                </div>
              ))}
            </div>
          )}
        </CardContent>
      </Card>
    </div>
  );
}
