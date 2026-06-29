from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession

from app.domain.models import MemoryType
from app.repositories.memory_repository import MemoryRepository
from app.services.memory_service import MemoryService


class RecruiterFeedbackLearner:
    """Learn from recruiter responses to improve future applications."""

    FEEDBACK_PATTERNS = {
        "positive": ["move forward", "schedule", "interview", "impressed", "great fit"],
        "rejection": ["not moving forward", "other candidates", "unfortunately", "decline"],
        "interview": ["interview", "call", "speak with", "meet the team"],
    }

    def __init__(self, session: AsyncSession) -> None:
        self.repo = MemoryRepository(session)
        self.memory = MemoryService(session)

    async def process_feedback(
        self,
        user_id: UUID,
        application_id: UUID,
        company: str,
        message: str,
        resume_version_id: UUID | None = None,
    ) -> dict:
        message_lower = message.lower()
        feedback_type = self._classify(message_lower)
        reason = None
        patterns_learned: list[str] = []

        if feedback_type == "rejection":
            reason = message
            patterns_learned.append("Analyze rejection for skill gaps")
            memory_type = MemoryType.REJECTION_REASON
        elif feedback_type == "interview":
            patterns_learned.append("Resume/cover letter approach worked — replicate pattern")
            memory_type = MemoryType.INTERVIEW
            existing = await self.repo.get_company_knowledge(company)
            await self.repo.upsert_company_knowledge(company, {
                "interview_count": (existing.interview_count if existing else 0) + 1,
            })
        else:
            patterns_learned.append("Positive signal — store successful patterns")
            memory_type = MemoryType.RECRUITER_RESPONSE

        feedback = await self.repo.save_recruiter_feedback(user_id, {
            "application_id": application_id,
            "company": company,
            "feedback_type": feedback_type,
            "reason": reason,
            "patterns_learned": patterns_learned,
            "resume_version_id": resume_version_id,
        })

        await self.memory.remember(
            user_id=user_id,
            memory_type=memory_type,
            content={"message": message, "feedback_type": feedback_type, "patterns": patterns_learned},
            summary=f"{feedback_type} from {company}: {message[:200]}",
            company=company,
            resource_id=str(feedback.id),
        )

        if feedback_type == "interview":
            company_knowledge = await self.repo.get_company_knowledge(company)
            if company_knowledge and resume_version_id:
                successful = list(company_knowledge.successful_patterns or [])
                successful.append({"resume_version_id": str(resume_version_id), "outcome": "interview"})
                await self.repo.upsert_company_knowledge(company, {"successful_patterns": successful})

        return {
            "feedback_id": str(feedback.id),
            "feedback_type": feedback_type,
            "patterns_learned": patterns_learned,
            "reason": reason,
        }

    def _classify(self, message: str) -> str:
        for fb_type in ("rejection", "interview", "positive"):
            patterns = self.FEEDBACK_PATTERNS[fb_type]
            if any(p in message for p in patterns):
                return fb_type
        if any(w in message for w in ["thank", "interest", "review"]):
            return "positive"
        return "neutral"
