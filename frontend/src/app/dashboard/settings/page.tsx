export default function SettingsPage() {
  return (
    <div className="space-y-6">
      <h1 className="text-3xl font-bold">Settings</h1>
      <div className="rounded-xl border bg-white p-6 space-y-4">
        <div>
          <h2 className="font-semibold">AI Provider</h2>
          <p className="text-sm text-slate-500">Configure OPENAI_API_KEY or GEMINI_API_KEY in backend .env</p>
        </div>
        <div>
          <h2 className="font-semibold">Auto Apply</h2>
          <p className="text-sm text-slate-500">AUTO_APPLY_REQUIRE_APPROVAL=true by default for safety</p>
        </div>
        <div>
          <h2 className="font-semibold">n8n Workflows</h2>
          <p className="text-sm text-slate-500">Import workflows from /n8n/workflows at http://localhost:5678</p>
        </div>
      </div>
    </div>
  );
}
