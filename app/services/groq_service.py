import json
from pathlib import Path
from pydantic import BaseModel
from app.config import settings

try:
    from groq import Groq
except ImportError:
    Groq = None


class ProviderError(RuntimeError):
    pass


class GroqService:
    def __init__(self):
        self.api_key = settings.groq_api_key
        self.model = settings.groq_model

    def _client(self):
        if not self.api_key:
            raise ProviderError("Groq is not configured. Add GROQ_API_KEY to .env.")
        if Groq is None:
            raise ProviderError("The Groq Python SDK is not installed.")
        return Groq(api_key=self.api_key, timeout=settings.groq_timeout_seconds)

    def _prompt(self, name: str) -> str:
        path = Path(__file__).resolve().parents[1] / "prompts" / name
        return path.read_text(encoding="utf-8")

    def chat_json(self, system_prompt: str, user_prompt: str, schema: type[BaseModel]) -> BaseModel:
        client = self._client()
        last_error = None
        for _ in range(2):
            try:
                response = client.chat.completions.create(
                    model=self.model,
                    messages=[
                        {"role": "system", "content": system_prompt},
                        {"role": "user", "content": user_prompt},
                    ],
                    response_format={"type": "json_object"},
                    temperature=0.2,
                )
                content = response.choices[0].message.content
                return schema.model_validate_json(content)
            except ProviderError:
                raise
            except Exception as exc:
                last_error = exc
        raise ProviderError(
            "Groq returned an invalid response or is temporarily unavailable after retry."
        ) from last_error

    def extract_resume_profile(self, resume_text: str, schema: type[BaseModel]) -> BaseModel:
        prompt = self._prompt("resume_extraction.txt")
        return self.chat_json(prompt, f"<resume_text>\n{resume_text}\n</resume_text>", schema)

    def generate_question(self, role: str, profile: dict, history: list[dict], schema: type[BaseModel]) -> BaseModel:
        prompt = self._prompt("interviewer.txt")
        payload = json.dumps({"target_role": role, "resume_profile": profile, "history": history}, ensure_ascii=False)
        return self.chat_json(prompt, payload, schema)

    def evaluate_answers(self, role: str, profile: dict, qa_pairs: list[dict], schema: type[BaseModel]) -> BaseModel:
        prompt = self._prompt("evaluation.txt")
        payload = json.dumps({"target_role": role, "resume_profile": profile, "answers": qa_pairs}, ensure_ascii=False)
        return self.chat_json(prompt, payload, schema)

