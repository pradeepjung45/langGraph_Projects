import os
from dotenv import load_dotenv
from langchain_google_genai import ChatGoogleGenerativeAI

load_dotenv()

def get_model():
    api_key = os.getenv("GEMINI_API_KEY")
    if not api_key or api_key == "your_gemini_api_key_here":
        raise ValueError("Please set your GEMINI_API_KEY in the .env file.")
    
    return ChatGoogleGenerativeAI(
        model="gemini-2.5-flash", # or gemini-1.5-pro
        google_api_key=api_key,
        temperature=0
    )
