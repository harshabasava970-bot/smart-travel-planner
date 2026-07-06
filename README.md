# Smart Travel Planner 🧳

An AI-powered travel planning assistant using RAG (Retrieval-Augmented Generation), FastAPI, Groq's Llama 3.3 70B, FAISS vector search, and HuggingFace embeddings.

**Live Demo:** https://smart-travel-planner.onrender.com

---

## Features

- Real-time weather forecast for your travel date (OpenWeatherMap)
- AI-generated travel plans using RAG + Groq Llama 3.3 70B (free)
- Local FAISS vector search over knowledge base (routes, tips, weather)
- HuggingFace sentence embeddings (completely free, no API key needed)
- Beautiful single-page HTML frontend served from FastAPI
- Security headers, rate limiting, input validation

---

## Tech Stack

| Layer | Technology |
|---|---|
| Backend | Python · FastAPI · Uvicorn |
| AI / LLM | Groq Llama 3.3 70B (free) |
| Embeddings | HuggingFace sentence-transformers (free, local) |
| Vector DB | FAISS (in-memory, local) |
| RAG | LangChain |
| Weather | OpenWeatherMap API (free) |
| Frontend | HTML/CSS/JS (served by FastAPI) |
| Deployment | Render.com (free) |

---

## Supported Routes

- Krishnankoil ↔ Madurai
- Krishnankoil ↔ Chennai
- Krishnankoil ↔ Vuyyuru
- Krishnankoil ↔ Vijayawada
- Krishnankoil ↔ Hyderabad
- And all combinations between these cities

---

## API Endpoints

| Method | Path | Description |
|---|---|---|
| GET | `/` | Serve frontend HTML |
| GET | `/health` | Health check |
| GET | `/locations` | List valid locations |
| POST | `/plan` | Generate travel plan |

**POST /plan request body:**
```json
{
  "source": "Krishnankoil",
  "destination": "Chennai",
  "travel_date": "2026-07-10"
}
```

---

## Deploy on Render (Free)

1. Go to [render.com](https://render.com) → New → Web Service
2. Connect GitHub → select `harshabasava970-bot/smart-travel-planner`
3. Configure:
   - **Name:** `smart-travel-planner`
   - **Runtime:** Python
   - **Build Command:** `pip install -r requirements.txt`
   - **Start Command:** `uvicorn main:app --host 0.0.0.0 --port $PORT`
   - **Plan:** Free
4. Add Environment Variables:

| Key | Value |
|---|---|
| `GROQ_API_KEY` | your key from [console.groq.com/keys](https://console.groq.com/keys) |
| `OPENWEATHER_API_KEY` | your key from [openweathermap.org](https://openweathermap.org/api) |

5. Click **Create Web Service** → live in ~5 min

> **Note:** First request takes ~30s (Render cold start + FAISS index build). Subsequent requests are fast.

---

## Local Development

```bash
git clone https://github.com/harshabasava970-bot/smart-travel-planner
cd smart-travel-planner
pip install -r requirements.txt

# Create .env file
echo "GROQ_API_KEY=your_key_here" > .env
echo "OPENWEATHER_API_KEY=your_key_here" >> .env

python main.py
# Open http://localhost:8000
```

---

## Author

**Basava Harsha** — CSE (AI & ML), Kalasalingam Academy  
GitHub: [@harshabasava970-bot](https://github.com/harshabasava970-bot)
