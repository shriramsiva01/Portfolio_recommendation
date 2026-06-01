# 🤖 AI Portfolio Recommendation & Risk Analysis System

> **Intelligent investment recommendations powered by Machine Learning, FastAPI, and Streamlit.**

An end-to-end AI financial advisor that generates personalized portfolio recommendations based on user risk profiles, provides real-time stock market data, ML-powered trend predictions, and professional AI-generated investment narratives.

---

## 📋 Table of Contents

- [Features](#-features)
- [Architecture](#-architecture)
- [Tech Stack](#-tech-stack)
- [Project Structure](#-project-structure)
- [Setup Instructions](#-setup-instructions)
- [Running the Application](#-running-the-application)
- [API Documentation](#-api-documentation)
- [Frontend Pages](#-frontend-pages)
- [ML Workflow](#-ml-workflow)
- [Database Schema](#-database-schema)
- [Deployment](#-deployment)
- [Testing](#-testing)
- [Screenshots](#-screenshots)
- [Project Workflow](#-project-workflow)
- [License](#-license)

---

## ✨ Features

| Feature | Description |
|---------|-------------|
| 📋 **Risk Profiling** | 6-question assessment + quick slider to determine Low/Medium/High risk tolerance |
| 📊 **Portfolio Recommendation** | AI-generated diversified portfolios with dollar allocations across 5 asset classes |
| 📈 **Real-Time Market Data** | Live stock prices, candlestick/line charts, and market overview via Yahoo Finance |
| 🔮 **ML Trend Predictions** | Random Forest classifier using 7 technical indicators (RSI, MACD, MA, etc.) |
| 📈 **Stock Trend Analysis** | Momentum scoring, volatility profiling, support/resistance, and 30-day forecasts |
| 🏆 **Portfolio Quality Scoring** | 5-dimension scoring (Diversification, Risk-Return, Concentration, Balance, Size) |
| 🤖 **AI Investment Narratives** | Professional natural-language explanations for every portfolio recommendation |
| ⚠️ **Risk Dashboard** | Portfolio risk metrics including volatility, Sharpe ratio, and drawdown analysis |
| 💡 **AI Stock Insights** | Rule-based analysis with recommendations, key metrics, and risk factors |
| 💾 **Portfolio History** | Persistent storage with SQLite — track all recommendations over time |
| 📥 **CSV Export** | Download portfolio allocations as CSV for spreadsheet analysis |

---

## 🏗️ Architecture

```
┌─────────────────────────────────────────────────────────────┐
│                    STREAMLIT FRONTEND                        │
│         (Multi-Page Dashboard — Port 8501)                   │
│                                                             │
│  ┌─────────┐ ┌──────────┐ ┌──────────┐ ┌─────────────────┐ │
│  │  Risk   │ │Portfolio │ │ Market  │ │  ML Predictions │ │
│  │ Profile │ │Dashboard │ │  Data   │ │& Trend Analysis │ │
│  └────┬────┘ └────┬─────┘ └────┬────┘ └───────┬─────────┘ │
│       │           │            │               │            │
│       └───────────┴────────────┴───────────────┘            │
│                         │ HTTP (requests)                    │
└─────────────────────────┼───────────────────────────────────┘
                          │
                          ▼
┌─────────────────────────────────────────────────────────────┐
│                    FASTAPI BACKEND                           │
│              (REST API — Port 8000)                          │
│                                                             │
│  ┌──────────────────────────────────────────────────┐       │
│  │              API ROUTERS (4 modules)              │       │
│  │  /api/users/*      → User management & risk      │       │
│  │  /api/portfolio/*   → Portfolio recommendations   │       │
│  │  /api/stocks/*      → Stock market data           │       │
│  │  /api/insights/*    → AI insights & predictions   │       │
│  └──────────┬───────────────────────────┬────────────┘       │
│             │                           │                    │
│  ┌──────────▼──────────┐  ┌─────────────▼────────────┐      │
│  │   SERVICES LAYER    │  │      ML ENGINE           │      │
│  │  • portfolio_engine │  │  • ml_predictor          │      │
│  │  • risk_profiler    │  │  • feature_engineering   │      │
│  │  • stock_service    │  │  • portfolio_scorer      │      │
│  │  • insight_generator│  │  • trend_analyzer        │      │
│  │  • ai_narrator      │  │  • train_model           │      │
│  └──────────┬──────────┘  └──────────────────────────┘      │
│             │                                                │
│  ┌──────────▼──────────┐  ┌──────────────────────────┐      │
│  │   SQLite + ORM      │  │    Yahoo Finance API     │      │
│  │   (SQLAlchemy)      │  │    (yfinance)            │      │
│  └─────────────────────┘  └──────────────────────────┘      │
└─────────────────────────────────────────────────────────────┘
```

**Data Flow:**
1. User fills risk profile form on Streamlit frontend
2. Frontend sends HTTP POST to FastAPI backend
3. Backend computes risk score → selects allocation template → generates portfolio
4. Portfolio saved to SQLite via SQLAlchemy ORM
5. AI Narrator generates professional narrative explanations
6. Frontend displays portfolio donut chart, dollar allocations, quality score, and narratives

---

## 🛠️ Tech Stack

| Layer | Technology | Purpose |
|-------|-----------|---------|
| **Frontend** | Streamlit 1.38 | Multi-page dashboard with interactive widgets |
| **Charts** | Plotly 5.24 | Donut charts, candlesticks, gauges, radar charts |
| **Backend** | FastAPI 0.115 | High-performance REST API with auto-generated Swagger docs |
| **Database** | SQLite + SQLAlchemy 2.0 | ORM-based persistence with 5 tables |
| **ML/Data** | Scikit-learn 1.5, Pandas 2.2, NumPy 1.26 | Random Forest, feature engineering, data processing |
| **Stock Data** | yfinance 0.2.43 | Real-time and historical stock data from Yahoo Finance |
| **Validation** | Pydantic 2.9 | Request/response schema validation |
| **Server** | Uvicorn 0.30 | ASGI server for FastAPI |
| **Testing** | Pytest 8.3 | 57 unit & integration tests |

---

## 📁 Project Structure

```
portfolio_rec/
│
├── backend/                          # FastAPI Backend
│   ├── main.py                       # App entry point, CORS, router registration
│   ├── config.py                     # Settings from environment variables
│   ├── database.py                   # SQLAlchemy engine & session factory
│   │
│   ├── models/                       # SQLAlchemy ORM Models (database tables)
│   │   ├── user.py                   # User model (id, name, email, risk_level)
│   │   ├── portfolio.py              # Portfolio & Allocation models
│   │   └── stock.py                  # StockCache & Prediction models
│   │
│   ├── schemas/                      # Pydantic Schemas (request/response validation)
│   │   ├── user.py                   # UserCreate, UserResponse, RiskProfileRequest
│   │   ├── portfolio.py              # PortfolioResponse, AllocationResponse
│   │   └── stock.py                  # StockInfo, PredictionResponse, InsightResponse
│   │
│   ├── routers/                      # API Route Handlers (endpoints)
│   │   ├── users.py                  # /api/users/* — registration & risk profiling
│   │   ├── portfolio.py              # /api/portfolio/* — portfolio recommendations
│   │   ├── stocks.py                 # /api/stocks/* — market data
│   │   └── insights.py              # /api/insights/* — AI insights, ML predictions
│   │
│   ├── services/                     # Business Logic Layer
│   │   ├── portfolio_engine.py       # Allocation templates & portfolio generation
│   │   ├── risk_profiler.py          # Risk score calculation (6-question + slider)
│   │   ├── stock_service.py          # Yahoo Finance API wrapper
│   │   ├── ml_predictor.py           # Random Forest inference engine
│   │   ├── insight_generator.py      # Rule-based stock & portfolio insights
│   │   └── ai_narrator.py           # AI natural-language narrative generator
│   │
│   └── utils/
│       └── helpers.py                # Ticker validation, formatting utilities
│
├── frontend/                         # Streamlit Frontend
│   ├── app.py                        # Home page — hero section, feature cards
│   ├── components/
│   │   ├── charts.py                 # 9 Plotly chart builders (donut, gauge, radar, etc.)
│   │   └── sidebar.py               # Shared sidebar with user info & API URL
│   └── pages/
│       ├── 1_Risk_Profile.py         # Risk assessment with slider & 6-question form
│       ├── 2_Portfolio.py            # Portfolio recommendation + AI narrative tabs
│       ├── 3_Market_Data.py          # Stock search, candlestick charts, market overview
│       ├── 4_Risk_Dashboard.py       # Portfolio risk metrics & analysis
│       ├── 5_Predictions.py          # ML predictions + AI stock insights
│       └── 6_Trend_Analysis.py       # Momentum, volatility, forecast, signals
│
├── ml/                               # Machine Learning Engine
│   ├── train_model.py                # Random Forest training pipeline
│   ├── feature_engineering.py        # Technical indicator computation (7 features)
│   ├── portfolio_scorer.py           # 5-dimension portfolio quality scoring
│   └── trend_analyzer.py            # Momentum, volatility, support/resistance
│
├── tests/                            # Test Suite (57 tests)
│   ├── test_api.py                   # API integration tests
│   ├── test_portfolio_engine.py      # Portfolio generation tests
│   ├── test_portfolio_scorer.py      # Scoring engine tests
│   └── test_risk_profiler.py         # Risk calculation tests
│
├── data/                             # Database files (auto-created)
│   └── portfolio_rec.db              # SQLite database
│
├── requirements.txt                  # Python dependencies
├── .env                              # Environment variables (local)
├── .env.example                      # Environment variables template
└── README.md                         # This file
```

**Total:** ~9,800 lines of Python across 50 files.

---

## 🚀 Setup Instructions

### Prerequisites

- **Python 3.10+** (tested with 3.10, 3.11, 3.12)
- **pip** (Python package manager)
- **Internet connection** (for yfinance stock data)

### 1. Clone the Repository

```bash
git clone https://github.com/yourusername/portfolio_rec.git
cd portfolio_rec
```

### 2. Create Virtual Environment

```bash
# Create a virtual environment named 'venv'
python3 -m venv venv

# Activate the virtual environment
# macOS/Linux:
source venv/bin/activate
# Windows:
venv\Scripts\activate
```

### 3. Install Dependencies

```bash
pip install -r requirements.txt
```

### 4. Configure Environment Variables

```bash
# Copy the template
cp .env.example .env

# Edit .env if needed (defaults work for local development)
```

### 5. Create Data Directory

```bash
mkdir -p data
```

### 6. (Optional) Train the ML Model

```bash
# Train the Random Forest on historical stock data
python -m ml.train_model

# This creates: ml/models/trend_model.joblib
# If skipped, predictions use a heuristic fallback
```

---

## 🖥️ Running the Application

### Start Both Servers

Open **two terminal windows**:

**Terminal 1 — Backend (FastAPI):**
```bash
source venv/bin/activate
uvicorn backend.main:app --reload --port 8000
```

**Terminal 2 — Frontend (Streamlit):**
```bash
source venv/bin/activate
streamlit run frontend/app.py --server.port 8501
```

### Access the Application

| Service | URL | Description |
|---------|-----|-------------|
| **Frontend** | http://localhost:8501 | Streamlit dashboard |
| **API Docs** | http://localhost:8000/docs | Swagger interactive docs |
| **ReDoc** | http://localhost:8000/redoc | Alternative API docs |
| **Health Check** | http://localhost:8000/ | API status |

### Quick Test (command line)

```bash
# Register a user
curl -X POST http://localhost:8000/api/users/register \
  -H "Content-Type: application/json" \
  -d '{"name": "Alice", "email": "alice@test.com", "investment_amount": 50000, "risk_tolerance": "high"}'

# Generate portfolio
curl -X POST http://localhost:8000/api/portfolio/recommend/1 \
  -H "Content-Type: application/json" \
  -d '{"investment_amount": 50000}'

# Get AI narrative
curl http://localhost:8000/api/insights/portfolio/1/narrative
```

---

## 📡 API Documentation

### User Management

| Method | Endpoint | Description |
|--------|----------|-------------|
| `POST` | `/api/users/register` | Register user (name, email, investment_amount, risk_tolerance) |
| `GET` | `/api/users/{user_id}` | Get user profile |
| `POST` | `/api/users/{user_id}/risk-tolerance` | Set quick risk level (low/medium/high) |
| `POST` | `/api/users/{user_id}/risk-profile` | Submit 6-question risk assessment |
| `GET` | `/api/users/{user_id}/risk-profile` | Get computed risk profile |

### Portfolio Recommendations

| Method | Endpoint | Description |
|--------|----------|-------------|
| `POST` | `/api/portfolio/recommend/{user_id}` | Generate AI portfolio with dollar allocations |
| `GET` | `/api/portfolio/{user_id}` | Get user's latest portfolio |
| `GET` | `/api/portfolio/detail/{portfolio_id}` | Get specific portfolio details |
| `GET` | `/api/portfolio/history/{user_id}` | Get all portfolio history |

### Stock Market Data

| Method | Endpoint | Description |
|--------|----------|-------------|
| `GET` | `/api/stocks/market-overview` | Major indices overview (S&P 500, NASDAQ, etc.) |
| `GET` | `/api/stocks/{ticker}` | Current stock info (price, volume, market cap) |
| `GET` | `/api/stocks/{ticker}/history` | Historical OHLCV data for charting |

### AI Insights & ML Predictions

| Method | Endpoint | Description |
|--------|----------|-------------|
| `GET` | `/api/insights/{ticker}` | AI-generated stock analysis |
| `GET` | `/api/insights/portfolio/{id}` | Portfolio insight summary |
| `GET` | `/api/insights/portfolio/{id}/narrative` | **Full AI investment narrative** |
| `POST` | `/api/predictions/{ticker}` | Run ML trend prediction (up/down/neutral) |
| `GET` | `/api/predictions/{ticker}/latest` | Get latest stored prediction |
| `GET` | `/api/analysis/trend/{ticker}` | Comprehensive trend analysis |
| `GET` | `/api/analysis/score/{portfolio_id}` | Portfolio quality score (0-100) |

### Example Response: AI Narrative

```json
{
  "portfolio_overview": "The \"Balanced Growth\" is a balanced investment strategy designed to deliver an estimated 10.5% annual return...",
  "risk_explanation": "**Risk Profile: Balanced**\n\nBased on your risk assessment (score: 5.5/10)...",
  "diversification_rationale": "The portfolio is diversified across 5 asset classes...",
  "allocation_reasoning": [
    {
      "ticker": "AAPL",
      "weight": 15.0,
      "asset_class": "Large-Cap Equities",
      "dollar_amount": 7500.0,
      "reasoning": "Apple's ecosystem strength, massive cash reserves..."
    }
  ],
  "strengths_summary": "1. Excellent diversification across 5 asset classes...",
  "weaknesses_summary": "1. As an aggressive strategy, the portfolio is susceptible...",
  "full_narrative": "# Portfolio Investment Report\n\n## Executive Summary\n\n..."
}
```

---

## 🖼️ Frontend Pages

| # | Page | Key Features |
|---|------|--------------|
| 🏠 | **Home** | Hero section, feature cards, getting started guide |
| 📋 | **Risk Profile** | Investment amount input, risk slider, 6-question assessment, gauge chart |
| 📊 | **Portfolio** | Donut chart, dollar allocations table, quality score radar, AI narrative tabs |
| 📈 | **Market Data** | Market overview, stock search, candlestick/line toggle, time period selector |
| ⚠️ | **Risk Dashboard** | Portfolio risk metrics, volatility analysis, Sharpe ratio |
| 🔮 | **Predictions** | ML trend prediction with confidence bar, AI stock insights |
| 📈 | **Trend Analysis** | Momentum gauge, volatility profile, support/resistance, forecast chart, signals |

---

## 🧠 ML Workflow

```
  Historical Stock Data (yfinance)
           │
           ▼
  ┌────────────────────┐
  │ Feature Engineering│  ← 7 technical indicators:
  │ (ml/feature_       │     SMA-5, SMA-20, RSI, MACD,
  │  engineering.py)   │     Volatility, Volume Ratio,
  └────────┬───────────┘     Daily Returns
           │
           ▼
  ┌────────────────────┐
  │  Model Training    │  ← Random Forest Classifier
  │  (ml/train_model.  │     100 trees, max_depth=10
  │   py)              │     Trained on 6 months of data
  └────────┬───────────┘
           │
           ▼
  ┌────────────────────┐
  │  Prediction        │  → "up" / "down" / "neutral"
  │  (backend/services/│     + confidence (0.0 - 1.0)
  │   ml_predictor.py) │
  └────────────────────┘
```

### Additional ML Modules

- **Portfolio Scorer** (`ml/portfolio_scorer.py`): 5-dimension scoring (0-100) with letter grades (A/B/C/D)
- **Trend Analyzer** (`ml/trend_analyzer.py`): Momentum scoring, volatility profiling, support/resistance, 30-day forecast

---

## 🗄️ Database Schema

```
┌──────────────┐     ┌────────────────┐     ┌───────────────┐
│    users     │     │   portfolios   │     │  allocations  │
├──────────────┤     ├────────────────┤     ├───────────────┤
│ id (PK)      │──┐  │ id (PK)        │──┐  │ id (PK)       │
│ name         │  │  │ user_id (FK)   │  │  │ portfolio_id  │
│ email        │  └─>│ portfolio_name │  └─>│   (FK)        │
│ risk_level   │     │ expected_return│     │ ticker        │
│ risk_score   │     │ risk_metric    │     │ asset_class   │
│ investment_  │     │ investment_    │     │ weight        │
│   amount     │     │   amount       │     │ dollar_amount │
│ created_at   │     │ created_at     │     └───────────────┘
└──────────────┘     └────────────────┘
                                              ┌───────────────┐
                                              │  predictions  │
                                              ├───────────────┤
                                              │ id (PK)       │
                                              │ ticker        │
                                              │ trend         │
                                              │ confidence    │
                                              │ model_version │
                                              │ created_at    │
                                              └───────────────┘
```

---

## 🚢 Deployment

### Option A: Backend on Render + Frontend on Streamlit Cloud

#### 1. Deploy Backend to Render

1. Push your code to GitHub
2. Go to [render.com](https://render.com) → **New Web Service**
3. Connect your GitHub repo
4. Configure:
   ```
   Name:           portfolio-rec-api
   Runtime:        Python 3
   Build Command:  pip install -r requirements.txt
   Start Command:  uvicorn backend.main:app --host 0.0.0.0 --port $PORT
   ```
5. Add environment variables:
   ```
   DATABASE_URL=sqlite:///./data/portfolio_rec.db
   APP_NAME=AI Portfolio Recommendation System
   APP_VERSION=1.0.0
   DEBUG=False
   ```
6. Deploy — your API will be live at `https://portfolio-rec-api.onrender.com`

#### 2. Deploy Frontend to Streamlit Cloud

1. Go to [share.streamlit.io](https://share.streamlit.io)
2. Connect your GitHub repo
3. Set main file path: `frontend/app.py`
4. Add a **secret** in Streamlit Cloud settings:
   ```toml
   # .streamlit/secrets.toml
   BACKEND_URL = "https://portfolio-rec-api.onrender.com"
   ```
5. Update `frontend/components/sidebar.py` to use the secret:
   ```python
   import os
   API_BASE_URL = os.getenv("BACKEND_URL", "http://localhost:8000")
   ```
6. Deploy — your dashboard will be at `https://yourapp.streamlit.app`

---

### Option B: Backend on Railway

1. Go to [railway.app](https://railway.app) → **New Project from GitHub**
2. Railway auto-detects Python and installs `requirements.txt`
3. Set the start command:
   ```
   uvicorn backend.main:app --host 0.0.0.0 --port $PORT
   ```
4. Add environment variables in Railway dashboard
5. Railway provides a public URL like `https://portfolio-rec.up.railway.app`

---

### Production Checklist

| Step | Action |
|------|--------|
| ✅ | Set `DEBUG=False` in `.env` |
| ✅ | Restrict CORS origins in `main.py` (replace `"*"` with your frontend URL) |
| ✅ | Use PostgreSQL instead of SQLite for production (update `DATABASE_URL`) |
| ✅ | Add rate limiting to stock data endpoints (yfinance has request limits) |
| ✅ | Set `API_BASE_URL` in frontend to your deployed backend URL |
| ✅ | Add error monitoring (Sentry, LogRocket, etc.) |
| ✅ | Pre-train the ML model before deploying (`python -m ml.train_model`) |

---

## 🧪 Testing

```bash
# Run all 57 tests
python -m pytest tests/ -v

# Run specific test file
python -m pytest tests/test_portfolio_engine.py -v

# Run with coverage
python -m pytest tests/ --cov=backend --cov=ml --cov-report=term-missing
```

### Test Coverage

| Module | Tests | Covers |
|--------|-------|--------|
| `test_api.py` | 19 | All API endpoints via TestClient |
| `test_portfolio_engine.py` | 12 | Asset selection, weight calculation, metrics |
| `test_portfolio_scorer.py` | 22 | 5-dimension scoring, edge cases |
| `test_risk_profiler.py` | 7 | Risk score computation, level categorization |

---

## 📸 Screenshots

> **Note:** Take screenshots of each page and add them to a `screenshots/` folder.

```
screenshots/
├── home_page.png
├── risk_profile.png
├── portfolio_dashboard.png
├── market_data.png
├── risk_dashboard.png
├── predictions.png
├── trend_analysis.png
└── api_docs.png
```

Add screenshots to this README like:
```markdown
### Home Page
![Home Page](screenshots/home_page.png)

### Portfolio Dashboard with AI Narrative
![Portfolio](screenshots/portfolio_dashboard.png)
```

---

## 🔄 Project Workflow

```
                        USER JOURNEY
                        ============

  1. REGISTER              2. RISK ASSESSMENT         3. PORTFOLIO
  ┌─────────────┐         ┌─────────────────┐        ┌────────────────┐
  │ Name, Email │         │ Slider: Low/    │        │ AI-generated   │
  │ Investment  │───────>│ Medium/High     │──────>│ portfolio with │
  │ Amount ($)  │         │ OR 6 questions  │        │ $ allocations  │
  └─────────────┘         └─────────────────┘        └────────┬───────┘
                                                              │
                    ┌─────────────────────────────────────────┘
                    │
                    ▼
  4. AI NARRATIVE          5. MARKET DATA             6. ML PREDICTIONS
  ┌─────────────────┐     ┌─────────────────┐        ┌────────────────┐
  │ Risk explanation│     │ Live stock      │        │ Trend: Up/Down │
  │ Diversification │     │ prices, charts, │        │ Confidence: 78%│
  │ Stock reasoning │     │ market overview │        │ AI Insights    │
  │ Strengths/Weak  │     └─────────────────┘        └────────────────┘
  └─────────────────┘

  7. TREND ANALYSIS        8. RISK DASHBOARD          9. EXPORT
  ┌─────────────────┐     ┌─────────────────┐        ┌────────────────┐
  │ Momentum score  │     │ Volatility      │        │ Download CSV   │
  │ Support/Resist  │     │ Sharpe ratio    │        │ View history   │
  │ 30-day forecast │     │ Max drawdown    │        │ Compare ports  │
  │ 5 tech signals  │     └─────────────────┘        └────────────────┘
  └─────────────────┘
```

### How Each Component Connects

1. **User registers** → saved to `users` table → risk level computed
2. **Portfolio generated** → `portfolio_engine.py` selects from 17-ticker universe → saved to `portfolios` + `allocations` tables
3. **AI Narrative created** → `ai_narrator.py` reads portfolio + user data → generates 7 narrative sections
4. **ML Predictions** → `yfinance` fetches data → `feature_engineering.py` computes indicators → `ml_predictor.py` runs Random Forest
5. **Trend Analysis** → `trend_analyzer.py` computes momentum, volatility, support/resistance, forecast
6. **Portfolio Score** → `portfolio_scorer.py` evaluates 5 dimensions → letter grade A/B/C/D

---

## 📄 License

This project is built for **educational and portfolio demonstration purposes**.

It is **NOT** financial advice. Always consult a qualified financial advisor before making investment decisions.

---

<p align="center">
  Built with ❤️ using Python, FastAPI, Streamlit, and Scikit-learn
</p>
