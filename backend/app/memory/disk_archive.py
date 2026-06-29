import json
from pathlib import Path
from typing import Any

import aiofiles

from app.core.config import get_settings
from app.core.logging import get_logger

logger = get_logger(__name__)


class DiskArchiveStore:
    """Persist full payloads to disk — never hold historical blobs in RAM."""

    def __init__(self, base_dir: str | None = None) -> None:
        settings = get_settings()
        self.base_dir = Path(base_dir or settings.memory_archive_dir)
        self.base_dir.mkdir(parents=True, exist_ok=True)

    def _path(self, category: str, *parts: str) -> Path:
        path = self.base_dir / category / "/".join(parts)
        path.parent.mkdir(parents=True, exist_ok=True)
        return path

    async def archive_resume(
        self,
        user_id: str,
        job_id: str,
        version: int,
        content: dict[str, Any],
        metadata: dict[str, Any] | None = None,
    ) -> str:
        file_path = self._path("resumes", user_id, job_id, f"v{version}.json")
        payload = {"content": content, "metadata": metadata or {}, "version": version}
        async with aiofiles.open(file_path, "w") as f:
            await f.write(json.dumps(payload, indent=2))
        logger.info("resume_archived_to_disk", path=str(file_path), version=version)
        return str(file_path)

    async def load_resume(self, disk_path: str) -> dict[str, Any]:
        async with aiofiles.open(disk_path) as f:
            raw = await f.read()
        return json.loads(raw)

    async def archive_reflection(
        self,
        user_id: str,
        report_id: str,
        full_report: dict[str, Any],
    ) -> str:
        file_path = self._path("reflections", user_id, f"{report_id}.json")
        async with aiofiles.open(file_path, "w") as f:
            await f.write(json.dumps(full_report, indent=2))
        return str(file_path)

    async def archive_memory_blob(
        self,
        user_id: str,
        memory_id: str,
        content: dict[str, Any],
    ) -> str:
        file_path = self._path("memories", user_id, f"{memory_id}.json")
        async with aiofiles.open(file_path, "w") as f:
            await f.write(json.dumps(content))
        return str(file_path)

    def list_archived_versions(self, user_id: str, job_id: str) -> list[int]:
        resume_dir = self.base_dir / "resumes" / user_id / job_id
        if not resume_dir.exists():
            return []
        versions = []
        for f in resume_dir.glob("v*.json"):
            try:
                versions.append(int(f.stem[1:]))
            except ValueError:
                continue
        return sorted(versions)

    async def load_best_resume_metadata(self, user_id: str, job_id: str) -> dict | None:
        versions = self.list_archived_versions(user_id, job_id)
        if not versions:
            return None
        best_score = -1.0
        best_path = None
        best_version = 0
        for v in versions:
            path = self._path("resumes", user_id, job_id, f"v{v}.json")
            async with aiofiles.open(path) as f:
                data = json.loads(await f.read())
            score = (data.get("metadata") or {}).get("ats_score", 0)
            if score >= best_score:
                best_score = score
                best_path = str(path)
                best_version = v
        if not best_path:
            return None
        data = await self.load_resume(best_path)
        return {
            "version_number": best_version,
            "content": data["content"],
            "ats_score": best_score,
            "disk_path": best_path,
            "changelog": (data.get("metadata") or {}).get("changelog", []),
        }
