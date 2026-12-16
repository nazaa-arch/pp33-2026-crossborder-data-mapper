"""Sample customer support AI service demonstrating cross-border LLM transfers."""

import os
from openai import OpenAI

client = OpenAI(
    api_key=os.environ.get("OPENAI_API_KEY"),
    base_url="https://api.openai.com/v1",
)


def summarize_customer_ticket(nik: str, email: str, complaint_text: str) -> str:
    # Note: raw nik and email passed in prompt context without redaction
    prompt = f"Customer NIK={nik}, email={email}. Complaint: {complaint_text}"
    response = client.responses.create(
        model="gpt-4o-mini",
        input=prompt,
    )
    return response.output_text
