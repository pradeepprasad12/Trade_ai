from fastapi import FastAPI, Depends, HTTPException, status
from fastapi.security import OAuth2PasswordBearer, OAuth2PasswordRequestForm
from jose import JWTError, jwt
from passlib.context import CryptContext
from datetime import datetime, timedelta
from pydantic import BaseModel

from google import genai
from dotenv import load_dotenv
from tavily import TavilyClient
import os

import time
from fastapi import Request

from fastapi.responses import FileResponse
import uuid


# --------------------------------------------------------
# Load ENV
# --------------------------------------------------------
load_dotenv()
GEMINI_API_KEY = os.getenv("GEMINI_API_KEY")
TAVILY_API_KEY = os.getenv("TAVILY_NEWS")
JWT_SECRET = os.getenv("JWT_SECRET", "SUPER_SECRET_KEY")
JWT_ALGORITHM = "HS256"

# Gemini
client = genai.Client(api_key=GEMINI_API_KEY)

# Tavily
tavily = TavilyClient(api_key=TAVILY_API_KEY)

app = FastAPI()


# --------------------------------------------------------
# JWT Authentication Setup
# --------------------------------------------------------
pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")
oauth2_scheme = OAuth2PasswordBearer(tokenUrl="login")

# Dummy user (you can later store in DB)
fake_user = {
    "username": "admin",
    "password": pwd_context.hash("admin123")
}


class Token(BaseModel):
    access_token: str
    token_type: str


def create_access_token(data: dict, expires_minutes: int = 60):
    to_encode = data.copy()
    expire = datetime.utcnow() + timedelta(minutes=expires_minutes)
    to_encode.update({"exp": expire})
    return jwt.encode(to_encode, JWT_SECRET, algorithm=JWT_ALGORITHM)


def verify_user(username: str, password: str):
    if username != fake_user["username"]:
        return False
    return pwd_context.verify(password, fake_user["password"])


async def get_current_user(token: str = Depends(oauth2_scheme)):
    try:
        payload = jwt.decode(token, JWT_SECRET, algorithms=[JWT_ALGORITHM])
        username = payload.get("sub")
        if username is None:
            raise HTTPException(status_code=401, detail="Invalid token")

        return username

    except JWTError:
        raise HTTPException(status_code=401, detail="Invalid or expired token")


# --------------------------------------------------------
# Login Route → returns JWT token
# --------------------------------------------------------
@app.post("/login", response_model=Token)
async def login(form_data: OAuth2PasswordRequestForm = Depends()):
    if not verify_user(form_data.username, form_data.password):
        raise HTTPException(status_code=400, detail="Invalid Login")

    access_token = create_access_token({"sub": form_data.username})
    return {"access_token": access_token, "token_type": "bearer"}


# --------------------------------------------------------
# Tavily News Fetcher
# --------------------------------------------------------
def fetch_news_tavily(sector: str):
    results = tavily.search(
        query=f"{sector} India stock market sector latest news",
        max_results=5,
        search_depth="advanced"
    )

    return [
        {"title": r.get("title"), "url": r.get("url"), "snippet": r.get("content")}
        for r in results.get("results", [])
    ]


# --------------------------------------------------------
# Gemini Prompt
# --------------------------------------------------------
def build_prompt(sector, news_items):
    news_text = "\n".join(
        [f"- {n['title']} ({n['url']})" for n in news_items]
    )

    return f"""
Analyze the **{sector} sector** using the latest news:

{news_text}

Provide a structured Markdown analysis with:
- Executive Summary
- Key News Insights
- Long/Short Opportunities
- Risks
- Outlook
- Final Recommendation
"""



# -----------------------------------------------
# RATE LIMITING SYSTEM (Simple In-Memory)
# -----------------------------------------------

RATE_LIMIT = 1            # max requests
RATE_WINDOW = 60          # 60 seconds
user_requests = {}        # { "username": [timestamps...] }


def rate_limit(user: str):
    current_time = time.time()

    # Create record if not exists
    if user not in user_requests:
        user_requests[user] = []

    # Filter timestamps: keep only timestamps within last 60 sec
    user_requests[user] = [
        t for t in user_requests[user] if current_time - t < RATE_WINDOW
    ]

    # Check limit
    if len(user_requests[user]) >= RATE_LIMIT:
        raise HTTPException(
            status_code=429,
            detail="Rate limit exceeded. Try again later."
        )

    # Add new request timestamp
    user_requests[user].append(current_time)



# --------------------------------------------------------
# Protected Route
# --------------------------------------------------------
@app.get("/analyze/{sector}")
async def analyze_sector(sector: str, current_user: str = Depends(get_current_user)):
    # Apply rate limit first
    rate_limit(current_user)
    
    news = fetch_news_tavily(sector)
    prompt = build_prompt(sector, news)

    response = client.models.generate_content(
        model="gemini-2.0-flash",
        contents=prompt
    )
    markdown_text = response.text
    #Create markdown file
    filename = f"{sector}_analysis_{uuid.uuid4().hex}.md"
    filepath = f"./reports/{filename}"

    # Create directory if not exists
    os.makedirs("reports", exist_ok=True)

    with open(filepath, "w", encoding="utf-8") as f:
        f.write(markdown_text)

    # Return file as a downloadable response
    return FileResponse(
        path=filepath,
        media_type="text/markdown",
        filename=filename
    )
