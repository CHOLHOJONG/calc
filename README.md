# Kids Smart Calculator & OpenAPI 3.0 Mock MCP Backend

A cheerful, toddler-friendly calculator web service and OpenAPI 3.0-compliant FastAPI mock database server with Model Context Protocol (MCP) tool support, parental security controls, 4-language i18n localization, and GitHub Actions CI/CD for Google Cloud project `cholho-proj`.

---

## 🌟 Key Features

1. **Toddler-Friendly UI**:
   - 4 basic arithmetic operations: Addition (`+`), Subtraction (`-`), Multiplication (`×`), and Division (`÷`).
   - Large tactile buttons, high-contrast LCD screen, audio feedback, and divide-by-zero protection.
2. **Multilingual Support (i18n)**:
   - English (US) — *Default*
   - 한국어 (Korean)
   - 中文 (Chinese)
   - 日本語 (Japanese)
3. **OpenAPI 3.0 FastAPI Mock Backend**:
   - Thread-safe in-memory calculation history storage.
   - Interactive Swagger documentation at `/docs` and OpenAPI schema at `/openapi.json`.
4. **Model Context Protocol (MCP) Server**:
   - Standardized MCP tool endpoints at `/api/v1/mcp/tools` and `/api/v1/mcp/call`.
   - Tools: `perform_calculation`, `get_calculation_history`, `delete_calculation_history`, `clear_all_calculation_history`.
5. **Security & Role-Based Access Control (RBAC)**:
   - **Creator & IT Admin Isolation**: Users can only view their own calculations; IT Admins can inspect all records.
   - **Parental Gate**: Deleting history requires Parental authentication (PIN: `1234` or math puzzle `7 × 8 = 56`).
6. **Performance SLA**:
   - Sub-3.0 second latency guaranteed for all history retrieval and deletion requests (actual P95 < 50ms).
7. **CI/CD & Cloud Infrastructure**:
   - Automated GitHub Actions workflow for linting, testing, Docker container build, and Cloud Run deployment on `cholho-proj`.

---

## 🚀 Quick Start

### 1. Install Dependencies
```bash
pip install -r requirements.txt
```

### 2. Run the Service Locally
```bash
uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload
```
Open your browser at:
- **Web App**: `http://localhost:8000`
- **Swagger Docs**: `http://localhost:8000/docs`
- **OpenAPI Schema**: `http://localhost:8000/openapi.json`
- **MCP Tool List**: `http://localhost:8000/api/v1/mcp/tools`

### 3. Run Automated Tests & Linting
```bash
# Run pytest test suite
pytest tests/ -v

# Run flake8 code linter
flake8 app/ tests/ --max-line-length=120 --ignore=E501,W503
```

---

## 🐳 Docker Containerization

```bash
# Build Docker image
docker build -t kids-calc-service:latest .

# Run container
docker run -p 8080:8080 kids-calc-service:latest
```

---

## 📂 Project Structure

```
.
├── BRD_Calc.md                  # Business Requirements Document (English)
├── SDD_Calc.md                  # Software Design Document (English)
├── Dockerfile                   # Cloud Run container definition
├── requirements.txt             # Python dependencies
├── README.md                    # Project documentation
├── .github/
│   └── workflows/
│       └── ci-cd.yml            # GitHub Actions CI/CD for cholho-proj
├── app/
│   ├── __init__.py
│   ├── main.py                  # FastAPI entry point & OpenAPI 3.0 configuration
│   ├── models.py                # Pydantic data models & schemas
│   ├── mock_db.py               # In-memory mock database & RBAC logic
│   ├── mcp_server.py            # Model Context Protocol (MCP) tool adapter
│   ├── routes/
│   │   ├── __init__.py
│   │   └── calc_routes.py       # REST API endpoints (/api/v1/calculate, /api/v1/history)
│   └── static/
│       ├── index.html           # Toddler calculator web interface
│       ├── styles.css           # Bright pastel styling & responsive layout
│       ├── i18n.js              # Localization dictionary (EN, KO, ZH, JA)
│       └── app.js               # Web app logic, audio synthesis & Parental Gate
└── tests/
    ├── __init__.py
    ├── test_calc_api.py         # API, RBAC, Parental Gate & SLA tests
    └── test_mcp.py              # MCP tool contract tests
```
