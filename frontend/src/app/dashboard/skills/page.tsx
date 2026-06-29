export default function SkillsPage() {
  return (
    <div className="space-y-6">
      <h1 className="text-3xl font-bold">Skills & Interview Prep</h1>
      <p className="text-slate-500">
        Select a job from Applications to run skill gap analysis and generate interview preparation
        materials via the API endpoints <code>/jobs/&#123;id&#125;/skill-gap</code> and{" "}
        <code>/applications/&#123;id&#125;/interview-prep</code>.
      </p>
      <div className="rounded-xl border bg-white p-8 text-center text-slate-500">
        Skill gap analysis and interview prep are generated per-job through the backend AI services.
      </div>
    </div>
  );
}
