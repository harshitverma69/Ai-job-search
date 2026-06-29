"use client";

import { useEffect, useState } from "react";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { apiFetch, UserProfile } from "@/lib/api";

export default function ProfilePage() {
  const [profile, setProfile] = useState<Partial<UserProfile>>({
    desired_titles: [],
    skills: [],
    years_experience: 0,
    preferred_locations: [],
    work_mode: "remote",
    master_resume: {},
  });
  const [skillsInput, setSkillsInput] = useState("");
  const [saving, setSaving] = useState(false);

  useEffect(() => {
    apiFetch<UserProfile>("/profile")
      .then((data) => {
        setProfile(data);
        setSkillsInput(data.skills?.join(", ") || "");
      })
      .catch(() => {});
  }, []);

  const save = async () => {
    setSaving(true);
    try {
      await apiFetch("/profile", {
        method: "PUT",
        body: JSON.stringify({
          ...profile,
          skills: skillsInput.split(",").map((s) => s.trim()).filter(Boolean),
        }),
      });
      alert("Profile saved!");
    } finally {
      setSaving(false);
    }
  };

  return (
    <div className="mx-auto max-w-3xl space-y-6">
      <h1 className="text-3xl font-bold">Profile Configuration</h1>

      <Card>
        <CardHeader>
          <CardTitle>Job Preferences</CardTitle>
        </CardHeader>
        <CardContent className="space-y-4">
          <label className="block">
            <span className="text-sm font-medium">Desired Titles (comma-separated)</span>
            <input
              className="mt-1 w-full rounded-md border px-3 py-2"
              value={profile.desired_titles?.join(", ") || ""}
              onChange={(e) =>
                setProfile({ ...profile, desired_titles: e.target.value.split(",").map((s) => s.trim()) })
              }
            />
          </label>
          <label className="block">
            <span className="text-sm font-medium">Skills</span>
            <input
              className="mt-1 w-full rounded-md border px-3 py-2"
              value={skillsInput}
              onChange={(e) => setSkillsInput(e.target.value)}
            />
          </label>
          <label className="block">
            <span className="text-sm font-medium">Years of Experience</span>
            <input
              type="number"
              className="mt-1 w-full rounded-md border px-3 py-2"
              value={profile.years_experience || 0}
              onChange={(e) => setProfile({ ...profile, years_experience: parseInt(e.target.value) || 0 })}
            />
          </label>
          <label className="block">
            <span className="text-sm font-medium">Preferred Locations</span>
            <input
              className="mt-1 w-full rounded-md border px-3 py-2"
              value={profile.preferred_locations?.join(", ") || ""}
              onChange={(e) =>
                setProfile({ ...profile, preferred_locations: e.target.value.split(",").map((s) => s.trim()) })
              }
            />
          </label>
          <label className="block">
            <span className="text-sm font-medium">Work Mode</span>
            <select
              className="mt-1 w-full rounded-md border px-3 py-2"
              value={profile.work_mode || "remote"}
              onChange={(e) => setProfile({ ...profile, work_mode: e.target.value })}
            >
              <option value="remote">Remote</option>
              <option value="hybrid">Hybrid</option>
              <option value="onsite">Onsite</option>
            </select>
          </label>
          <div className="grid grid-cols-2 gap-4">
            <label className="block">
              <span className="text-sm font-medium">Salary Min</span>
              <input
                type="number"
                className="mt-1 w-full rounded-md border px-3 py-2"
                value={profile.salary_min || ""}
                onChange={(e) => setProfile({ ...profile, salary_min: parseInt(e.target.value) || undefined })}
              />
            </label>
            <label className="block">
              <span className="text-sm font-medium">Salary Max</span>
              <input
                type="number"
                className="mt-1 w-full rounded-md border px-3 py-2"
                value={profile.salary_max || ""}
                onChange={(e) => setProfile({ ...profile, salary_max: parseInt(e.target.value) || undefined })}
              />
            </label>
          </div>
          <Button onClick={save} disabled={saving}>
            {saving ? "Saving..." : "Save Profile"}
          </Button>
        </CardContent>
      </Card>
    </div>
  );
}
