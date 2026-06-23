import os
import json
import time
import random
from dotenv import load_dotenv
from groq import Groq, RateLimitError

load_dotenv()

client = Groq(api_key=os.environ.get("GROQ_API_KEY"))

FAST_MODEL = "llama-3.1-8b-instant"
JUDGE_MODEL = "llama-3.3-70b-versatile"


def _get_retry_after_seconds(exc, default=2.0):
    try:
        response = getattr(exc, "response", None)
        if response is not None:
            headers = getattr(response, "headers", {})
            retry_after = headers.get("retry-after") or headers.get("Retry-After")
            if retry_after:
                return max(float(retry_after), 0.5)
    except Exception:
        pass
    return default


def call_llm_json(prompt: str, model: str = FAST_MODEL, max_retries: int = 5) -> dict:
    last_error = None

    for attempt in range(max_retries):
        try:
            response = client.chat.completions.create(
                model=model,
                messages=[{"role": "user", "content": prompt}],
                temperature=0.3,
                response_format={"type": "json_object"},
            )
            raw = response.choices[0].message.content
            return json.loads(raw)

        except RateLimitError as e:
            last_error = e
            if attempt == max_retries - 1:
                raise

            base_wait = _get_retry_after_seconds(e, default=2 ** attempt)
            jitter = random.uniform(0.1, 0.5)
            wait_time = min(base_wait + jitter, 10)
            time.sleep(wait_time)

        except json.JSONDecodeError:
            raise

    raise last_error
