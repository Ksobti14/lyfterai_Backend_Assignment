# Lyftr AI – Backend Assignment

This repository contains a FastAPI-based backend service built for the Lyftr AI Backend Assignment.

The service ingests webhook messages securely, stores them idempotently, and exposes APIs for querying, analytics, health checks, and metrics.

---

## Tech Stack

- Python 3.11
- FastAPI
- SQLite
- Docker & Docker Compose

---

## How to Run

Make sure Docker Desktop is running.

```bash
docker compose up -d --build
