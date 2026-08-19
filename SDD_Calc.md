# Software Design Document (SDD)

**Project Name**: Toddler/Kids Smart Calculator Web Service & OpenAPI 3.0 Mock MCP Backend  
**Date**: 2026-08-20  
**Author**: Calculator Engineering Team  
**Version**: v1.0  
**Target Cloud Project**: `cholho-proj`  
**Target Repository**: GitHub (with GitHub Actions CI/CD)  

---

## 1. System Architecture Overview

- **Architecture Pattern**: Decoupled Multi-Tier Architecture comprising a Multilingual Frontend Web Application, a Model Context Protocol (MCP) Tool Interface, and a FastAPI Mock Service implementing OpenAPI 3.0.
- **Frontend Layer**: Responsive, accessible web UI with toddler-friendly large buttons, visual animation feedback, and client-side i18n engine supporting English (default), Korean, Chinese, and Japanese.
- **Integration Layer (MCP)**: Model Context Protocol (MCP) server exposing standardized tool specifications for LLM agent interaction (calculation, history retrieval, parental deletion).
- **Backend Mock Layer**: Python FastAPI application exposing OpenAPI 3.0 REST endpoints with a thread-safe in-memory calculation history store simulating database persistence.
- **Security & Authorization Layer**: Role-Based Access Control (RBAC) enforcing:
  - **Creator & IT Admin Only**: Access to view calculation histories.
  - **Parent Only**: Access to delete calculation histories.
- **CI/CD & Delivery Layer**: GitHub Actions automated pipeline for linting, testing, Docker containerization, and continuous deployment to Google Cloud project `cholho-proj`.
- **Target Cloud Platform**: Google Cloud Run in project `cholho-proj` (Region: `asia-northeast3`).

```mermaid
flowchart TD
    subgraph Client ["Client & Agent Layer"]
        WebUI["Web Calculator UI\n(i18n: EN / KO / ZH / JA)"]
        Agent["AI Assistant / MCP Client"]
    end

    subgraph Security ["Security & Access Control"]
        ParentGate["Parental Gate Validation\n(Role: PARENT / PIN Check)"]
        RBAC["Creator & IT Admin Isolation\n(Role: CREATOR / IT_ADMIN)"]
    end

    subgraph Backend ["FastAPI & MCP Backend (cholho-proj)"]
        MCPServer["MCP Tool Adapter\n(JSON-RPC / SSE / stdio)"]
        FastAPI["FastAPI App (OpenAPI 3.0)\n/api/v1/calculate\n/api/v1/history"]
        MockDB[("Thread-Safe In-Memory Mock DB\nCalculation History Store")]
    end

    subgraph DevOps ["DevOps & CI/CD"]
        GitHub["GitHub Repository"]
        GHActions["GitHub Actions CI/CD"]
        GCR["GCP Artifact Registry / Cloud Run\n(Project: cholho-proj)"]
    end

    WebUI -->|HTTP / JSON| FastAPI
    Agent -->|Tool Calls| MCPServer
    MCPServer -->|Internal Router| FastAPI
    FastAPI --> RBAC
    FastAPI --> ParentGate
    RBAC --> MockDB
    ParentGate --> MockDB
    GitHub -->|Commit / PR| GHActions
    GHActions -->|Build & Deploy| GCR
```

---

## 2. Data Models & OpenAPI 3.0 Schema

### 2.1 Enums & Types
- **OperatorType**: `ADD` (`+`), `SUBTRACT` (`-`), `MULTIPLY` (`*`), `DIVIDE` (`/`)
- **UserRole**: `CHILD` (or `CREATOR`), `PARENT`, `IT_ADMIN`

### 2.2 Calculation History Entity (`CalculationHistoryItem`)
```json
{
  "history_id": "calc_20260820_0001",
  "creator_id": "user_child_01",
  "operand1": 12.0,
  "operator": "+",
  "operand2": 8.0,
  "expression": "12 + 8 = 20",
  "result": 20.0,
  "created_at": "2026-08-20T08:20:00Z"
}
```

### 2.3 Calculation Request Schema (`CalculationRequest`)
```json
{
  "operand1": 10.0,
  "operator": "*",
  "operand2": 5.0,
  "creator_id": "user_child_01"
}
```

### 2.4 History Deletion Request Schema (`HistoryDeleteRequest`)
```json
{
  "history_id": "calc_20260820_0001",
  "requester_id": "parent_01",
  "role": "PARENT",
  "parent_pin": "1234"
}
```

### 2.5 Error Response Schema (`ErrorResponse`)
```json
{
  "error_code": "FORBIDDEN_OPERATION",
  "message": "Only parents are authorized to delete calculation history.",
  "timestamp": "2026-08-20T08:20:01Z"
}
```

---

## 3. REST API Specification (OpenAPI 3.0 Endpoints)

| Method | Endpoint | Description | Required Role / Header |
| :--- | :--- | :--- | :--- |
| **POST** | `/api/v1/calculate` | Performs math operation and logs history | `CHILD`, `PARENT`, `IT_ADMIN` |
| **GET** | `/api/v1/history` | Retrieves calculation history (scoped) | `CREATOR` (own) or `IT_ADMIN` (all) |
| **GET** | `/api/v1/history/{history_id}` | Retrieves a single calculation record | `CREATOR` or `IT_ADMIN` |
| **DELETE**| `/api/v1/history/{history_id}` | Deletes a single calculation record | `PARENT` only (Parental Gate verified) |
| **DELETE**| `/api/v1/history` | Purges all calculation history for creator | `PARENT` only (Parental Gate verified) |
| **GET** | `/api/v1/health` | Health and readiness check probe | Public |
| **GET** | `/openapi.json` | OpenAPI 3.0 JSON specification schema | Public |
| **GET** | `/docs` | Interactive Swagger UI API documentation | Public |

### Detailed Endpoint Specifications

#### 1. Perform Calculation & Save History
- **`POST /api/v1/calculate`**
- **Request Body**:
  ```json
  {
    "operand1": 6,
    "operator": "/",
    "operand2": 2,
    "creator_id": "child_session_1"
  }
  ```
- **Response (200 OK)**:
  ```json
  {
    "history_id": "calc_a1b2c3d4",
    "creator_id": "child_session_1",
    "operand1": 6.0,
    "operator": "/",
    "operand2": 2.0,
    "expression": "6 ÷ 2 = 3",
    "result": 3.0,
    "created_at": "2026-08-20T08:20:00Z"
  }
  ```

#### 2. Query Calculation History
- **`GET /api/v1/history?creator_id=child_session_1&limit=20`**
- **Headers**: `X-User-Id: child_session_1`, `X-User-Role: CHILD` (or `IT_ADMIN`)
- **Access Rule**:
  - If `X-User-Role == "CHILD"`, only records where `item.creator_id == X-User-Id` are returned.
  - If `X-User-Role == "IT_ADMIN"`, all requested history records are viewable.
  - Any attempt by another child/user to access someone else's ID returns `403 Forbidden`.
- **Response (200 OK)**:
  ```json
  {
    "total_count": 1,
    "items": [
      {
        "history_id": "calc_a1b2c3d4",
        "creator_id": "child_session_1",
        "operand1": 6.0,
        "operator": "/",
        "operand2": 2.0,
        "expression": "6 ÷ 2 = 3",
        "result": 3.0,
        "created_at": "2026-08-20T08:20:00Z"
      }
    ]
  }
  ```

#### 3. Delete Calculation History (Parent Only)
- **`DELETE /api/v1/history/{history_id}`**
- **Headers / Body**: `X-User-Role: PARENT`, `X-Parent-Pin: 1234` (or payload validation)
- **Access Rule**:
  - If `X-User-Role != "PARENT"`, return `403 Forbidden` (`Only parents can delete history`).
  - If parent pin/gate challenge is invalid, return `401 Unauthorized`.
- **Response (200 OK)**:
  ```json
  {
    "success": true,
    "deleted_history_id": "calc_a1b2c3d4",
    "message": "Calculation history record deleted successfully."
  }
  ```

---

## 4. MCP (Model Context Protocol) Tool Specifications

The FastAPI service exposes standard MCP tool interfaces (and JSON-RPC/SSE transport) for AI agents:

1. **`perform_calculation`**:
   - **Parameters**: `operand1` (float), `operator` (string: `+`, `-`, `*`, `/`), `operand2` (float), `creator_id` (string).
   - **Description**: Executes arithmetic calculation for kids and automatically persists result into mock history.
2. **`get_calculation_history`**:
   - **Parameters**: `creator_id` (string), `requester_role` (string: `CHILD` | `IT_ADMIN`), `limit` (int, default: 10).
   - **Description**: Fetches calculation history scoped strictly to the creator or full access for IT administrators.
3. **`delete_calculation_history`**:
   - **Parameters**: `history_id` (string), `requester_role` (string: must be `PARENT`), `parent_pin` (string).
   - **Description**: Securely deletes a specific calculation record upon successful parental validation.
4. **`clear_all_calculation_history`**:
   - **Parameters**: `creator_id` (string), `requester_role` (string: must be `PARENT`), `parent_pin` (string).
   - **Description**: Clears all history for a given creator profile upon parental validation.

---

## 5. Security & Access Control Design (RBAC)

### 5.1 Role Matrix
| Action | Child / Creator | Parent | IT Admin | Unauthorized User |
| :--- | :---: | :---: | :---: | :---: |
| **Perform Calculations (`+`, `-`, `×`, `÷`)** | Allow | Allow | Allow | Allow |
| **View Own History** | Allow | Allow | Allow | Deny (403) |
| **View Others' History** | Deny (403) | Deny (403) | Allow | Deny (403) |
| **Delete History Item** | Deny (403) | Allow | Deny / Guarded | Deny (403) |
| **Purge Full History** | Deny (403) | Allow | Deny / Guarded | Deny (403) |
| **View OpenAPI 3.0 /docs** | Allow | Allow | Allow | Allow |

### 5.2 Parental Gate Design
To prevent accidental or unauthorized history erasure by toddlers:
1. **Interactive Math Gate**: E.g., solving a multiplication problem (e.g., "What is 7 × 8?") or entering a configurable 4-digit PIN.
2. **Server-Side Enforcement**: All `DELETE` endpoints and MCP delete tools evaluate the parental authorization header and token before performing mock DB operations.

---

## 6. Latency & Performance Design (< 3.0s SLA)

The system is designed for high responsiveness:

| Processing Step | Expected Duration |
| :--- | :--- |
| **Network & Ingress Gateway** | ~50ms |
| **FastAPI Routing & Header Validation** | < 10ms |
| **Thread-Safe In-Memory Mock CRUD** | < 5ms |
| **MCP Tool Serialization & JSON Schema Validation** | < 15ms |
| **Response Egress & Rendering** | ~50ms |
| **Total End-to-End Latency** | **< 150ms** *(Well within the < 3.0s SLA threshold)* |

---

## 7. Internationalization (i18n) Architecture

The frontend and API support four languages with English (`en`) as the default:

```json
{
  "en": {
    "title": "Kids Calculator",
    "history": "Calculation History",
    "clear_history": "Clear History",
    "parent_gate_prompt": "Parents Only: Please enter PIN",
    "error_divide_zero": "Cannot divide by zero!",
    "delete_success": "History deleted successfully"
  },
  "ko": {
    "title": "유아용 계산기",
    "history": "계산 기록",
    "clear_history": "기록 삭제",
    "parent_gate_prompt": "부모님 전용: PIN 번호를 입력하세요",
    "error_divide_zero": "0으로 나눌 수 없어요!",
    "delete_success": "기록이 성공적으로 삭제되었습니다"
  },
  "zh": {
    "title": "儿童计算器",
    "history": "计算历史",
    "clear_history": "清除历史",
    "parent_gate_prompt": "家长专区：请输入密码",
    "error_divide_zero": "不能除以零！",
    "delete_success": "历史记录已成功删除"
  },
  "ja": {
    "title": "こどもけいさんき",
    "history": "けいさんりれき",
    "clear_history": "りれきをさくじょ",
    "parent_gate_prompt": "ほごしゃのかたへ: PINコードをにゅうりょくしてください",
    "error_divide_zero": "0ではわれません！",
    "delete_success": "りれきをさくじょしました"
  }
}
```

---

## 8. Deployment & DevOps Architecture (GitHub Actions CI/CD)

### 8.1 CI/CD Workflow Overview
- **Source Control**: GitHub repository.
- **Continuous Integration (CI)**:
  - Runs automatically on every `push` and `pull_request` to `main` and `develop`.
  - Executes Python syntax/style checking (`flake8`, `ruff`).
  - Executes unit and integration test suite (`pytest`) validating arithmetic operations, OpenAPI 3.0 schema generation, RBAC policies, and parental gate deletion security.
- **Continuous Deployment (CD)**:
  - Runs automatically on merge/push to `main`.
  - Authenticates to Google Cloud project `cholho-proj`.
  - Builds and tags container image in Google Cloud Artifact Registry (`asia-northeast3-docker.pkg.dev/cholho-proj/calc-repo/kids-calc-service:${{ github.sha }}`).
  - Deploys container to Google Cloud Run in project `cholho-proj`.

### 8.2 GitHub Actions Workflow Specification (`.github/workflows/ci-cd.yml`)

```yaml
name: CI/CD Pipeline - Kids Calculator Service

on:
  push:
    branches: [ "main", "develop" ]
  pull_request:
    branches: [ "main" ]

jobs:
  test:
    name: Code Quality & Unit Tests
    runs-on: ubuntu-latest
    steps:
      - name: Checkout Source Code
        uses: actions/checkout@v4

      - name: Set up Python 3.11
        uses: actions/setup-python@v5
        with:
          python-version: "3.11"
          cache: "pip"

      - name: Install Dependencies
        run: |
          python -m pip install --upgrade pip
          pip install -r requirements.txt
          pip install pytest pytest-asyncio flake8 httpx

      - name: Code Quality & Linting
        run: |
          flake8 app/ --max-line-length=120 --ignore=E501,W503

      - name: Run Automated Unit & Security Tests
        run: |
          pytest tests/ -v

  deploy:
    name: Build & Deploy to Google Cloud (cholho-proj)
    needs: test
    if: github.ref == 'refs/heads/main' && github.event_name == 'push'
    runs-on: ubuntu-latest
    steps:
      - name: Checkout Source Code
        uses: actions/checkout@v4

      - name: Authenticate with Google Cloud
        uses: google-github-actions/auth@v2
        with:
          credentials_json: ${{ secrets.GCP_SA_KEY }}

      - name: Set up Google Cloud SDK
        uses: google-github-actions/setup-gcloud@v2
        with:
          project_id: "cholho-proj"

      - name: Configure Docker for Artifact Registry
        run: |
          gcloud auth configure-docker asia-northeast3-docker.pkg.dev

      - name: Build & Push Container Image
        run: |
          IMAGE_TAG="asia-northeast3-docker.pkg.dev/cholho-proj/calc-repo/kids-calc-service:${{ github.sha }}"
          docker build -t $IMAGE_TAG .
          docker push $IMAGE_TAG

      - name: Deploy to Cloud Run (cholho-proj)
        run: |
          IMAGE_TAG="asia-northeast3-docker.pkg.dev/cholho-proj/calc-repo/kids-calc-service:${{ github.sha }}"
          gcloud run deploy kids-calc-service \
            --image $IMAGE_TAG \
            --platform managed \
            --region asia-northeast3 \
            --project cholho-proj \
            --allow-unauthenticated \
            --set-env-vars ENVIRONMENT=production,DEFAULT_LANGUAGE=en
```

---

## 9. Verification & Testing Strategy

1. **Unit Tests**:
   - `test_arithmetic_operations`: Addition, subtraction, multiplication, safe division by non-zero, and zero-division exception handling.
   - `test_history_inmemory_mock`: In-memory save, retrieve, and delete operations.
2. **Security & RBAC Tests**:
   - `test_parental_deletion_guard`: Verify that non-parent requests or invalid PINs receive `403 Forbidden` / `401 Unauthorized`.
   - `test_creator_data_isolation`: Verify that User B cannot read User A's history records.
   - `test_it_admin_queue_access`: Verify that IT Admin can view calculation logs for diagnostic purposes.
3. **OpenAPI 3.0 & MCP Compliance Tests**:
   - `test_openapi_schema_endpoint`: Validate `/openapi.json` against OpenAPI 3.0 specification schemas.
   - `test_mcp_tool_definitions`: Validate that MCP tool parameters adhere strictly to JSON-RPC / schema contracts.
4. **Performance Benchmark**:
   - Verify all API calls respond within < 100ms, well below the 3.0s SLA requirement.
