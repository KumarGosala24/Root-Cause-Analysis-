import os
from pathlib import Path
from dotenv import load_dotenv

# Points to the root folder .env
env_path = Path(__file__).resolve().parent.parent / '.env'
load_dotenv(dotenv_path=env_path)

# We use the NAME of the variable, not the key itself
api_key = os.getenv("OPENAI_API_KEY")

if api_key:
    print(f"✅ API Key found: {api_key[:10]}...")
else:
    print("❌ API Key is still None. Check your .env file content!")