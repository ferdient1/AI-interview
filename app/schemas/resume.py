from pydantic import BaseModel, Field, model_validator


class ResumeProfile(BaseModel):
    name: str | None = None
    contact: str | None = None
    education: list[str] = Field(default_factory=list)
    skills: list[str] = Field(default_factory=list)
    projects: list[str] = Field(default_factory=list)
    experience: list[str] = Field(default_factory=list)
    certifications: list[str] = Field(default_factory=list)
    achievements: list[str] = Field(default_factory=list)
    summary: str = ""

    @model_validator(mode="before")
    @classmethod
    def normalize_profile(cls, value):
        if not isinstance(value, dict):
            return value
        normalized = dict(value)
        for field_name in ("name", "contact"):
            item = normalized.get(field_name)
            if item is None or item == "" or item == []:
                normalized[field_name] = None
            elif not isinstance(item, str):
                normalized[field_name] = cls._stringify_item(item) or None
        for field_name in (
            "education",
            "skills",
            "projects",
            "experience",
            "certifications",
            "achievements",
        ):
            items = normalized.get(field_name)
            if items is None:
                normalized[field_name] = []
                continue
            if not isinstance(items, list):
                normalized[field_name] = [str(items)]
                continue
            normalized[field_name] = [
                cls._stringify_item(item)
                for item in items
                if item is not None
            ]
        return normalized

    @model_validator(mode="after")
    def add_summary_fallback(self):
        if self.summary:
            return self
        parts = []
        if self.education:
            parts.append(f"Education: {', '.join(self.education)}.")
        if self.skills:
            parts.append(f"Skills: {', '.join(self.skills)}.")
        if self.projects:
            parts.append(f"Projects: {', '.join(self.projects)}.")
        if self.experience:
            parts.append(f"Experience: {', '.join(self.experience)}.")
        if parts:
            return self.model_copy(update={"summary": " ".join(parts)})
        return self

    @staticmethod
    def _stringify_item(item) -> str:
        if isinstance(item, str):
            return item
        if isinstance(item, dict):
            parts = [
                str(value).strip()
                for value in item.values()
                if value is not None and str(value).strip()
            ]
            return ", ".join(parts)
        return str(item)


class ResumeResponse(BaseModel):
    status: str
    profile: ResumeProfile
    summary: str
    warnings: list[str] = Field(default_factory=list)

