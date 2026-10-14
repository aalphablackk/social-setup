import time

from django.conf import settings
from google import genai
from google.genai import errors
from openai import OpenAI


class GeminiProvider:
    MAX_ATTEMPTS = 3

    def __init__(self):
        api_key = settings.GEMINI_API_KEY

        if not api_key:
            raise ValueError("GEMINI_API_KEY is not configured.")

        self.client = genai.Client(api_key=api_key)

    def _generate_with_model(self, prompt, model):
        for attempt in range(self.MAX_ATTEMPTS):
            try:
                response = self.client.models.generate_content(
                    model=model,
                    contents=prompt,
                    config={
                        "response_mime_type": "application/json",
                    },
                )

                text = response.text

                if not text or not text.strip():
                    raise ValueError(
                        "Gemini returned an empty response."
                    )

                return text.strip()

            except errors.ServerError:
                # Retry temporary server errors, such as HTTP 503.
                if attempt == self.MAX_ATTEMPTS - 1:
                    raise

                time.sleep(2 ** attempt)

        raise RuntimeError("Gemini request failed.")

    def generate_text(self, prompt):
        primary_model = getattr(
            settings,
            "GEMINI_MODEL",
            "gemini-3.8-flash",
        )

        fallback_model = getattr(
            settings,
            "GEMINI_FALLBACK_MODEL",
            "",
        )

        try:
            return self._generate_with_model(
                prompt,
                primary_model,
            )

        except errors.ServerError:
            if (
                not fallback_model
                or fallback_model == primary_model
            ):
                raise

            return self._generate_with_model(
                prompt,
                fallback_model,
            )


class OpenAIProvider:
    def __init__(self):
        api_key = settings.OPENAI_API_KEY

        if not api_key:
            raise ValueError("OPENAI_API_KEY is not configured.")

        self.client = OpenAI(api_key=api_key)

    
    def generate_text(self, prompt):
        response = self.client.responses.create(
            model=getattr(settings, "OPENAI_MODEL", "gpt-5.6"),
            input=prompt,
            text={
                "format": {
                    "type": "json_object",
                }
            },
        )

        text = response.output_text

        if not text or not text.strip():
            raise ValueError("OpenAI returned an empty response.")

        return text.strip()

