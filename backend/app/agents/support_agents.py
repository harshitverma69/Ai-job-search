import ast
from pathlib import Path
from typing import Any

from app.agents.base import AgentMessage, AgentResponse, AgentRole, BaseAgent


class CodeReviewAgent(BaseAgent):
    role = AgentRole.CODE_REVIEW

    async def handle(self, message: AgentMessage) -> AgentResponse:
        if message.task_type == "review":
            path = message.payload.get("path", "app/")
            findings = self._review_directory(path)
            return AgentResponse(
                success=len(findings.get("critical", [])) == 0,
                data={"review": findings},
                agent=self.role,
            )
        return AgentResponse(success=False, errors=["Unknown task"], agent=self.role)

    def _review_directory(self, base_path: str) -> dict[str, Any]:
        findings: dict[str, list] = {
            "critical": [], "warnings": [], "suggestions": [],
            "unused_imports": [], "complexity": [],
        }
        root = Path(base_path)
        if not root.exists():
            return findings

        for py_file in root.rglob("*.py"):
            if ".venv" in str(py_file):
                continue
            content = py_file.read_text()
            self._check_file(py_file, content, findings)
        return findings

    def _check_file(self, path: Path, content: str, findings: dict) -> None:
        if "password" in content.lower() and "plain" in content.lower():
            findings["critical"].append(f"{path}: Possible plain-text password reference")
        if "eval(" in content:
            findings["critical"].append(f"{path}: Use of eval() detected")
        if "except:" in content or "except Exception:" in content and "pass" in content:
            findings["warnings"].append(f"{path}: Bare/broad exception handling")
        if len(content.splitlines()) > 400:
            findings["complexity"].append(f"{path}: File exceeds 400 lines — consider splitting")
        try:
            tree = ast.parse(content)
            for node in ast.walk(tree):
                if isinstance(node, ast.Import):
                    for alias in node.names:
                        name = alias.asname or alias.name
                        if name.split(".")[0] not in content.split(name, 1)[-1]:
                            pass  # simplified check
        except SyntaxError:
            findings["critical"].append(f"{path}: Syntax error")


class SecurityAgent(BaseAgent):
    role = AgentRole.SECURITY

    async def handle(self, message: AgentMessage) -> AgentResponse:
        if message.task_type == "scan":
            issues = []
            env_example = Path(".env.example")
            if env_example.exists():
                text = env_example.read_text()
                if "change-me" in text:
                    issues.append("Default secrets in .env.example — ensure production rotation")
            return AgentResponse(success=len(issues) == 0, data={"issues": issues}, agent=self.role)
        return AgentResponse(success=False, errors=["Unknown task"], agent=self.role)


class TestingAgent(BaseAgent):
    role = AgentRole.TESTING

    async def handle(self, message: AgentMessage) -> AgentResponse:
        if message.task_type == "suggest_tests":
            module = message.payload.get("module", "app/services/")
            suggestions = self._generate_test_suggestions(module)
            return AgentResponse(success=True, data={"suggestions": suggestions}, agent=self.role)
        if message.task_type == "self_heal":
            failure = message.payload.get("failure", "")
            fix = self._analyze_failure(failure)
            return AgentResponse(success=True, data={"diagnosis": fix}, agent=self.role)
        return AgentResponse(success=False, errors=["Unknown task"], agent=self.role)

    def _generate_test_suggestions(self, module: str) -> list[dict]:
        suggestions = []
        root = Path(module)
        for py_file in root.rglob("*.py") if root.exists() else []:
            if py_file.name.startswith("test_"):
                continue
            test_path = Path("tests") / f"test_{py_file.stem}.py"
            if not test_path.exists():
                suggestions.append({
                    "module": str(py_file),
                    "suggested_test": str(test_path),
                    "types": ["unit", "integration", "edge_case", "negative"],
                })
        return suggestions

    def _analyze_failure(self, failure: str) -> dict:
        diagnosis = {"root_cause": "Unknown", "suggested_fix": "Review stack trace", "retry": True}
        if "AssertionError" in failure:
            diagnosis["root_cause"] = "Test assertion failed"
            diagnosis["suggested_fix"] = "Verify expected vs actual values"
        elif "ImportError" in failure or "ModuleNotFoundError" in failure:
            diagnosis["root_cause"] = "Missing import or dependency"
            diagnosis["suggested_fix"] = "Check requirements.txt and import paths"
        elif "Connection" in failure:
            diagnosis["root_cause"] = "External service unavailable"
            diagnosis["suggested_fix"] = "Mock external dependencies in tests"
        return diagnosis


class DocumentationAgent(BaseAgent):
    role = AgentRole.DOCUMENTATION

    async def handle(self, message: AgentMessage) -> AgentResponse:
        if message.task_type == "generate_changelog":
            feature = message.payload.get("feature", "unknown")
            changelog = f"## {feature}\n- Added self-improving agent capability\n- Memory layer integration\n- Reflection engine\n- Quality evaluation pipeline"
            return AgentResponse(success=True, data={"changelog": changelog}, agent=self.role)
        return AgentResponse(success=False, errors=["Unknown task"], agent=self.role)


class MonitoringAgent(BaseAgent):
    role = AgentRole.MONITORING

    async def handle(self, message: AgentMessage) -> AgentResponse:
        if message.task_type == "health_report":
            return AgentResponse(
                success=True,
                data={
                    "agents_registered": message.payload.get("agent_count", 0),
                    "status": "operational",
                },
                agent=self.role,
            )
        return AgentResponse(success=False, errors=["Unknown task"], agent=self.role)
