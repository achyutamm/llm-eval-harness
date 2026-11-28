import os
import time

from dotenv import load_dotenv
from openai import OpenAI

# 1. Load settings from .env
load_dotenv()

# 2. Create the client once, using settings (not hard-coded values)
client = OpenAI(
    api_key=os.getenv("LLM_API_KEY"),
    base_url=os.getenv("LLM_BASE_URL"),
)
MODEL = os.getenv("LLM_MODEL")


def call_llm(prompt):
    """Send one prompt. Return (answer, input_tokens, output_tokens, seconds)."""
    start = time.perf_counter()

    response = client.chat.completions.create(
        model=MODEL,
        messages=[{"role": "user", "content": prompt}],
        temperature=0,
    )

    seconds = time.perf_counter() - start
    answer = response.choices[0].message.content
    input_tokens = response.usage.prompt_tokens
    output_tokens = response.usage.completion_tokens

    return answer, input_tokens, output_tokens, seconds


# 3. Quick self-test: runs only when this file is run directly
if __name__ == "__main__":
    answer, input_tokens, output_tokens, seconds = call_llm("Reply with the single word: OK")
    print("Answer:       ", answer)
    print("Input tokens: ", input_tokens)
    print("Output tokens:", output_tokens)
    print("Seconds:      ", round(seconds, 2))