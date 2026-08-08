# 🚀 Smart Asset & Data Processing Pipeline API

An asynchronous RESTful API engineered for high-throughput CSV data ingestion, non-blocking background ETL (Extract, Transform, Load) processing, dynamic job state auditing, and role-based data isolation.

Built with **FastAPI**, **Async SQLAlchemy 2.0**, **PostgreSQL**, **Alembic**, and **Bcrypt / JWT Authentication**.

---

## 🏗️ Architecture & System Design

The application is structured to prevent long-running tasks from blocking HTTP request threads. Large file uploads are validated immediately and handed off to background processing workers, returning an instant **`202 Accepted`** response to the client.

```text
[ Client Request ] 
       │ (CSV Upload + Bearer JWT)
       ▼
[ FastAPI Router ] ────(Validates Auth & File Schema)────> [ Immediate 202 Accepted Response ]
       │
       ├──(Queues Async Worker)
       ▼
[ ETL Background Engine ]
       ├── 1. In-Memory Stream Parsing (io.StringIO / csv.DictReader)
       ├── 2. Data Cleaning & Type Conversion
       └── 3. Batch DB Insertion (Async SQLAlchemy 2.0)
       │
       ▼
[ PostgreSQL Database ] ──(Persists Jobs & Transformed Records)

Key Features
Asynchronous Non-Blocking Pipeline: Ingests files and processes dataset transformations in the background using FastAPI BackgroundTasks.

Stateless JWT Security & RBAC: Implements password hashing via bcrypt and role-based authorization rules (admin vs. data_engineer).

Relational Database Design: Multi-table PostgreSQL schemas modeled with async SQLAlchemy 2.0 type annotations and cascade relationships.

Audit Tracking & Error Logging: Maintains real-time job execution states (QUEUED ➔ PROCESSING ➔ COMPLETED / FAILED) along with detailed row-by-row error logs.

Database Migrations: Version-controlled database schemas managed with Alembic.

Type-Safe Configuration: Uses pydantic-settings to manage environment secrets and database connection strings cleanly.

