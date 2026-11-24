import os
from dotenv import load_dotenv

# 2. Load the .env file
load_dotenv()

# 3. Print a "setup works" message
print("LLM eval harness: setup OK")

# 4. Check the API key and print yes/no only
api_key = os.getenv("OPENAI_API_KEY")

if api_key:
    print("API key set: yes")
else:
    print("API key set: no")