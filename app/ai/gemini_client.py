from dotenv import load_dotenv
from pathlib import Path
from google.genai import Client
import os

env_path = Path(__file__).resolve().parent.parent / ".env"
load_dotenv(env_path)

client = Client(
    api_key=os.getenv("GEMINI_API_KEY")
)

def generate_text(prompt: str, model: str = "gemini-2.5-flash"):
    response = client.models.generate_content(
        model=model,
        contents=prompt
    )
    return response.text