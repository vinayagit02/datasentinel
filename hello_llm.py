from dotenv import load_dotenv
from openai import OpenAI

load_dotenv()          # loads OPENAI_API_KEY from .env
client = OpenAI()      # finds the key automatically

resp = client.chat.completions.create(
    model="gpt-4o-mini",
    messages=[{"role": "user", "content": "Say hi to DataSentinel in one line."}],
)
print(resp.choices[0].message.content)