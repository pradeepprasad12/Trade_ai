# Sector Analysis API

This project provides a secure FastAPI-based backend that:
- Authenticates users with JWT  
- Fetches latest sector-specific news using Tavily  
- Generates structured analysis using Gemini AI  
- Enforces per-user rate limiting  
- Returns AI-generated reports as downloadable Markdown files  

---

## 🚀 Features
### 1. **JWT Authentication**
- `/login` endpoint authenticates users.
- Returns a JWT token.
- Token required to access protected routes.

### 2. **Sector Analysis Generation**
- Protected endpoint `/analyze/{sector}`
- Fetches latest news from Tavily related to that sector.
- Builds a prompt for Gemini.
- Generates AI markdown analysis.
- Saves result to `/reports/`.
- Returns downloadable `.md` file.

### 3. **Rate Limiting**
- Simple in-memory rate limit.
- Only **1 request per minute per user**.

### 4. **Environment Variables**
Create a `.env` file:

```
GEMINI_API_KEY=your_gemini_key
TAVILY_NEWS=your_tavily_api_key
JWT_SECRET=your_secret_key
```

---

## 📦 Installation

### 1. Clone repository
```
git clone <your-repo-url>
cd project-folder
```

### 2. Install dependencies
```
pip install -r requirements.txt
```

### 3. Run FastAPI server
```
uvicorn main:app --reload
```

---

## 🔐 Authentication

### **Login**
```
POST /login
Content-Type: application/x-www-form-urlencoded
```

**Body:**
```
username=admin
password=admin123
```

**Response:**
```
{
  "access_token": "<token>",
  "token_type": "bearer"
}
```

---

## 📊 Analyze Sector

```
GET /analyze/{sector}
Authorization: Bearer <token>
```

**Output:**  
A downloadable `.md` file containing Gemini AI’s analysis.

---

## 🧪 Example

```
GET /analyze/technology
```

Returns:
```
technology_analysis_<uuid>.md
```

---

## 📁 Project Structure
```
/reports           # AI-generated markdown files
main.py            # Main FastAPI application
.env               # Environment variables
requirements.txt   # Dependencies
```

---

## 📜 License
MIT (Modify as needed)
