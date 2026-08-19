# Business Requirement Document (BRD)

**Project Name**: Toddler/Kids Smart Calculator Web Service & OpenAPI 3.0 Mock MCP Backend  
**Date**: 2026-08-20  
**Author**: Calculator Project Engineering & Product Team  
**Version**: v1.0  
**Target Cloud Project**: `cholho-proj`  
**Target Repository**: GitHub (with GitHub Actions CI/CD)  

---

## 1. Executive Summary

- **Purpose**: Develop an intuitive, toddler-friendly web calculator supporting four fundamental arithmetic operations (addition, subtraction, multiplication, and division), equipped with calculation history tracking, an OpenAPI 3.0-compliant FastAPI mock database MCP (Model Context Protocol) server, role-based security access control, and automated GitHub Actions CI/CD pipelines deployed to Google Cloud project `cholho-proj`.
- **Background**: Early childhood educational tools require simple, engaging, and error-tolerant user interfaces. Furthermore, parents and educators require visibility into a child's learning history while preventing accidental data tampering or deletion through parental controls. The backend services need to be architected with modern standards—exposing an OpenAPI 3.0 mock backend via FastAPI and Model Context Protocol (MCP) server tools—enabling seamless integration with AI agents, fast prototyping (< 3.0s SLA), multi-language internationalization (English, Korean, Chinese, Japanese), and automated GitHub Actions delivery.

---

## 2. Business Objectives & Success Metrics

- **Objective 1 (Toddler-Friendly Learning Experience)**: Deliver a simplified, colorful, and engaging calculation interface tailored for toddlers and young children, supporting addition (`+`), subtraction (`-`), multiplication (`×`), and division (`÷`) with instant visual feedback.
- **Objective 2 (Persistent History & Zero-DB Mock Prototype)**: Automatically record all performed calculations and allow authorized querying via an OpenAPI 3.0 FastAPI mock service acting as the data management backend and MCP tool layer without physical database overhead.
- **Objective 3 (Parental Gate & Role-Based Security)**: Restrict calculation history deletion strictly to parents/guardians via a parental gate mechanism. Restrict history reading strictly to the record creator (the active child/session profile) and authorized IT Administrators.
- **Objective 4 (Performance SLA)**: Guarantee sub-3-second end-to-end response times (< 3.0s) for all history storage, retrieval, and deletion operations across web and MCP interfaces.
- **Objective 5 (Global Accessibility & i18n)**: Provide out-of-the-box multilingual support with English as the default language, alongside full localization for Korean (한국어), Chinese (中文), and Japanese (日本語).
- **Objective 6 (Automated CI/CD & Delivery)**: Automate source code linting, unit testing, container build, and deployment to Google Cloud project `cholho-proj` via GitHub Actions on every commit and pull request.

### Success Metrics (KPIs)
| Metric | Target | Description |
| :--- | :--- | :--- |
| **History Query/Delete Latency** | `< 3.0 seconds` (P95 < 500ms) | Sub-3-second SLA for history retrieval and deletion |
| **Parental Deletion Protection** | `100%` | Zero unauthorized deletions by non-parent users |
| **Data Privacy Isolation** | `0.0%` unauthorized leakage | Strict creator & IT Admin isolation for history access |
| **CI/CD Pipeline Success Rate** | `100%` automated verification | GitHub Actions automated test & lint pass before merge |
| **Language Coverage** | `4 Languages` (EN, KO, ZH, JA) | 100% UI and prompt strings localized |
| **Operation Accuracy** | `100%` | Accurate arithmetic handling with safe divide-by-zero guards |

---

## 3. Target Personas & Stakeholders

1. **Toddler / Child (Primary User)**:
   - Uses the web calculator to perform basic arithmetic operations (`+`, `-`, `×`, `÷`).
   - Views their own calculation history with friendly, colorful visual representations.
2. **Parent / Guardian (Administrative User)**:
   - Superintends the child's learning progress.
   - Clears or deletes calculation history records after passing a secure Parental Gate (e.g., math challenge or PIN verification).
3. **IT Administrator / IT Support (System Operator)**:
   - Manages and monitors system health, API endpoints, OpenAPI 3.0 schema compliance, and MCP server tools.
   - Authorized to inspect diagnostic logs and manage calculation records across all profiles.
4. **DevOps / Cloud Engineer**:
   - Maintains GitHub repository source code and GitHub Actions CI/CD workflows.
   - Oversees containerized deployment to Google Cloud project `cholho-proj`.

---

## 4. Project Scope

### In-Scope
- **Toddler Calculator Web Application**:
  - Simplified, high-contrast, large-button UI designed for toddlers/children.
  - 4 basic arithmetic operations: Addition (`+`), Subtraction (`-`), Multiplication (`*` / `×`), Division (`/` / `÷`).
  - Divide-by-zero protection and friendly error handling.
  - Multi-language localization switcher: English (Default), Korean, Chinese, Japanese.
- **Calculation History Management**:
  - Automatic saving of calculation formulas, operands, operators, results, and timestamps.
  - Interactive history drawer/view with creator-only scope.
- **FastAPI Mockup & OpenAPI 3.0 Backend**:
  - FastAPI application providing in-memory mock storage for calculation history (CRUD).
  - Full OpenAPI 3.0 specification generation (`/openapi.json`) and Swagger UI (`/docs`).
- **Model Context Protocol (MCP) Server**:
  - MCP server implementation exposing tools for calculation execution, history retrieval, history saving, and history deletion.
- **Parental Security & RBAC**:
  - Parental gate authentication for history deletion endpoints.
  - Creator and IT Admin isolation for history retrieval endpoints.
- **CI/CD & Cloud Deployment**:
  - GitHub Actions automated workflow for test execution, linting, Docker containerization, and Cloud Run deployment on `cholho-proj`.

### Out-of-Scope (Future Enhancements)
- Scientific/Engineering calculation modes (trigonometry, calculus, logarithms).
- Permanent external relational database instances (PostgreSQL/Cloud SQL) — prototype uses FastAPI thread-safe in-memory mock.
- Third-party OAuth2 social logins (Google/Apple login deferred to future release).
- Native iOS / Android binary packaging (web responsive layout used for mobile/tablet).

---

## 5. Business Requirements (Key Capabilities & Rules)

- **BR-1 (Four Basic Arithmetic Operations)**: The system shall provide an intuitive calculator capable of performing addition, subtraction, multiplication, and division on integers and floating-point numbers with clear visual output suitable for toddlers.
- **BR-2 (Automated History Logging)**: Every completed calculation must be recorded with expression details (`operand1`, `operator`, `operand2`, `result`), `creator_id` (session/user identifier), and UTC timestamp.
- **BR-3 (OpenAPI 3.0 Mock Backend)**: The backend service shall be built using FastAPI, implementing mock in-memory history storage and retrieval while strictly adhering to the OpenAPI 3.0 standard.
- **BR-4 (Model Context Protocol - MCP Integration)**: An MCP server interface shall expose standardized tool contracts to allow LLM agents to perform calculations, query history, and request deletions.
- **BR-5 (Parental Deletion Authorization)**: Deletion of calculation history (individual or bulk) must be strictly restricted to parents. The system shall enforce a parental validation check (role `PARENT` or parent security gate) before executing any deletion.
- **BR-6 (Creator and IT Admin Data Isolation)**: Calculation history records shall only be readable by the creator who generated the record and authorized IT Administrators. Standard users cannot view another user's calculation history (HTTP 403 Forbidden).
- **BR-7 (Performance & Latency SLA < 3.0s)**: All history query and deletion operations must respond within 3.0 seconds under standard network conditions (target P95 < 500ms).
- **BR-8 (Multilingual UI Support)**: The user interface must support English as the default language (`en`), with on-the-fly switching to Korean (`ko`), Chinese (`zh`), and Japanese (`ja`).
- **BR-9 (GitHub Actions Automated CI/CD)**: Every commit and pull request pushed to the GitHub repository must automatically trigger a GitHub Actions workflow that executes linting, unit testing, container build, and continuous deployment to Google Cloud project `cholho-proj`.

---

## 6. Assumptions & Constraints

- **Assumptions**:
  - Prototype uses an in-memory thread-safe mock storage inside FastAPI; external database provisioning is not required for this phase.
  - Toddlers interact via mouse click or touch on tablet/desktop web browsers.
  - Parent role is validated via a parental gate challenge (e.g., multiplication challenge or parental PIN) or request header authorization.
- **Constraints**:
  - Response time must remain strictly under 3.0 seconds.
  - Backend must be implemented in Python FastAPI with OpenAPI 3.0 schema export.
  - Cloud infrastructure is constrained to Google Cloud project `cholho-proj`.
- **Dependencies**:
  - Google Cloud project `cholho-proj` (Artifact Registry, Cloud Run).
  - GitHub repository with GitHub Actions runner access and secrets configuration.

---

## 7. Risks & Mitigation Strategies

| Risk | Severity / Likelihood | Mitigation Strategy |
| :--- | :--- | :--- |
| **Accidental Child History Deletion** | High / High | Enforce mandatory Parental Gate modal/header validation for all delete API calls and UI buttons. |
| **Cross-User Data Leakage** | High / Low | Middleware-level tenant/creator isolation: compare `creator_id` with session tokens; restrict global visibility to `IT_ADMIN` only. |
| **Latency SLA Breach (> 3.0s)** | Medium / Low | In-memory FastAPI data structure delivers sub-20ms database simulation, ensuring total latency stays well below 3.0 seconds. |
| **Broken Code Deployment** | High / Low | GitHub Actions CI gate blocks container build and deployment if any automated test fails during commit or PR. |
| **Missing Localization Keys** | Low / Medium | Centralized JSON translation dictionaries with English fallback for missing keys across all 4 languages. |
