# OverAchiever

> Automated video game tracking and metadata enrichment backend.

OverAchiever is a FastAPI backend service that simplifies game tracking by pulling metadata from the **Steam Store API** and completion-time estimates from **HowLongToBeat (HLTB)**, validating payloads with Pydantic, and persisting structured records to **PostgreSQL** via SQLModel.

---

## Key Features

- **Steam Store Search & Details**: Queries Steam's public `storesearch` and `appdetails` endpoints asynchronously using `httpx`.
- **HLTB Playtime Enrichment**: Looks up estimated Main Story, Main + Extra, and Completionist hours via `howlongtobeatpy` (wrapped in `asyncio.to_thread` to avoid blocking the event loop).
- **Single-Step Search & Add**: `POST /games/search-and-add` resolves a game by name, skips duplicate inserts if the Steam AppID is already stored, enriches metadata from Steam and HLTB, and persists the record in one request.
- **Relational Data Model**: Defines SQLModel tables for games, tags, achievements, user game progress, play sessions, unlocked achievements, and tag mastery (auto-created on startup). Currently, API routes cover games and Steam search; user library, session, and achievement routes are planned.
- **Containerized Stack**: Docker Compose provisions PostgreSQL, the FastAPI service, and placeholder infrastructure containers for Redis and Kafka/Zookeeper (planned async sync pipeline).

---

## Architecture & Data Pipeline

Currently implemented request flow:

1. **Ingestion (`app/services/steam_service.py`)**: Asynchronously queries Steam Store endpoints (`storesearch` and `appdetails`) via `httpx.AsyncClient`.
2. **Enrichment (`app/services/hltb_service.py`)**: Runs `howlongtobeatpy` lookups in a worker thread via `asyncio.to_thread` to attach estimated completion times (`hltb_main`, `hltb_extra`, `hltb_comp`).
3. **Validation (`app/schemas.py`)**: Validates request and response JSON payloads with Pydantic v2 schemas.
4. **Persistence (`app/services/game_service.py`, `app/database.py`, `app/models.py`)**: Persists and queries records asynchronously in PostgreSQL using SQLModel and SQLAlchemy (`asyncpg`).

Planned / work-in-progress components:

- **Caching (Redis)**: Container and `REDIS_URL` setting are provisioned in `docker-compose.yml` and `app/config.py`, and `redis` is listed in `requirements.txt`, but Redis is not yet imported or called in `app/`.
- **Event Orchestration (Apache Kafka & Worker)**: Zookeeper, Kafka, and a `worker` service (`python app/worker.py`) are defined in `docker-compose.yml`, and `aiokafka` is listed in `requirements.txt`, but `app/worker.py` and Kafka producer/consumer logic are not yet implemented.
- **User Progress & Achievements API**: Database models (`UserGameProgress`, `Session`, `AchievementSchema`, `UserAchievement`, `UserTagMastery`, `Tag`, `GameTagLink`) exist in `app/models.py`, without corresponding API routes yet.

---

## Technology Stack

| Component | Technology | Status |
| :--- | :--- | :--- |
| **API Framework** | [FastAPI](https://fastapi.tiangolo.com/) (Python 3.12) | Implemented |
| **Database / ORM** | [PostgreSQL 16](https://www.postgresql.org/) / [SQLModel](https://sqlmodel.tiangolo.com/) + `asyncpg` | Implemented |
| **Validation / Config** | [Pydantic](https://docs.pydantic.dev/) / `pydantic-settings` | Implemented |
| **HTTP Client** | [httpx](https://www.python-httpx.org/) | Implemented |
| **Playtime Data** | [howlongtobeatpy](https://github.com/ScrappyCocco/HowLongToBeat-PythonAPI) | Implemented |
| **Containerization** | [Docker](https://www.docker.com/) & Docker Compose | Implemented (`api`, `db`) |
| **Caching** | [Redis 7](https://redis.io/) | Provisioned in Compose (not yet wired into `app/`) |
| **Messaging** | [Apache Kafka 7.4](https://kafka.apache.org/) & Zookeeper | Provisioned in Compose (WIP; `app/worker.py` not yet implemented) |

---

## Getting Started

### Prerequisites

- [Docker Desktop](https://www.docker.com/products/docker-desktop/) (with Docker Compose v2)
- Optional (for local Python development outside Docker): Python 3.12+

### Setup & Launch

1. **Clone the repository**:

   ```bash
   git clone https://github.com/raresmac/OverAchiever.git
   cd OverAchiever
   ```

2. **Configure environment variables**:

   Copy the example environment file and replace the placeholder values:

   ```bash
   cp .env.example .env
   ```

   On Windows PowerShell:

   ```powershell
   Copy-Item .env.example .env
   ```

   > Note: `STEAM_API_KEY` is currently reserved for future Steam Web API integrations; the implemented Steam Store endpoints (`storesearch` and `appdetails`) work without a key.

3. **Build and launch the working services (`db` and `api`)**:

   ```bash
   docker compose up --build -d db api
   ```

   PostgreSQL is exposed on host port `5433` (container port `5432`), and the FastAPI server listens on `http://localhost:8000`.

   > Note: Running `docker compose up --build -d` without specifying services also starts `redis`, `zookeeper`, `kafka`, and `worker`. Because `app/worker.py` has not been implemented yet, the `worker` container will exit until that module is added.

### Local Development Dependencies

On Windows, `requirements-dev.txt` provides a local subset of `requirements.txt` that omits `aiokafka` (which requires a C compiler outside Docker):

```bash
pip install -r requirements-dev.txt
```

---

## API Usage

Interactive OpenAPI (Swagger UI) documentation is served at `http://localhost:8000/docs`.

### Implemented Endpoints

| Method | Path | Description |
| :--- | :--- | :--- |
| `GET` | `/` | Root welcome response with docs path |
| `GET` | `/health` | Health check returning status, project name, and version |
| `GET` | `/steam/search?q=<query>` | Searches the Steam Store and returns matching AppIDs, titles, and icons |
| `POST` | `/games/search-and-add?q=<query>` | Finds the top Steam match, fetches Steam details and HLTB times, and saves the game (`201 Created`, or returns existing record) |
| `POST` | `/games/` | Manually creates a game record from a `GameCreate` JSON body (`201 Created`) |
| `GET` | `/games/?offset=0&limit=100` | Lists games stored in the database with pagination |
| `GET` | `/games/{game_id}` | Fetches a single game by Steam AppID |

### Examples

Search Steam for a game:

```bash
curl "http://localhost:8000/steam/search?q=Portal"
```

Search Steam, enrich with HLTB playtime estimates, and store the game in one request:

```bash
curl -X POST "http://localhost:8000/games/search-and-add?q=The%20Witcher%203"
```

---

## Running Tests

A minimal unit and API test suite lives in `tests/` and mocks PostgreSQL, Steam Store HTTP calls, and HowLongToBeat lookups so it runs without Docker or external network access.

After installing `requirements-dev.txt` (or `requirements.txt`):

```bash
python -m pytest -v
```

GitHub Actions (`.github/workflows/ci.yml`) runs bytecode compilation checks and `python -m pytest -v` on Python 3.12 for pushes and pull requests to `main`.

---

## Project Structure

```text
OverAchiever/
├── .github/
│   └── workflows/
│       └── ci.yml            # GitHub Actions CI (compile check + pytest)
├── app/
│   ├── api/
│   │   ├── __init__.py
│   │   ├── games.py          # /games endpoints
│   │   └── steam.py          # /steam endpoints
│   ├── services/
│   │   ├── __init__.py
│   │   ├── game_service.py   # Game CRUD and search-and-add orchestration
│   │   ├── hltb_service.py   # HowLongToBeat lookup service
│   │   └── steam_service.py  # Steam Store async HTTP client
│   ├── config.py             # Pydantic environment settings
│   ├── database.py           # Async SQLAlchemy engine, session factory, init_db
│   ├── main.py               # FastAPI app bootstrap, lifespan, health routes
│   ├── models.py             # SQLModel database tables and enums
│   └── schemas.py            # Pydantic request/response schemas
├── tests/
│   ├── conftest.py           # Shared TestClient fixture and mocked DB session
│   ├── test_api.py           # Route tests (/, /health, /steam, /games)
│   └── test_services.py      # Service tests (Steam, HLTB, deduplication)
├── .env.example              # Environment variable template (copy to .env)
├── .gitattributes
├── .gitignore
├── Dockerfile                # Python 3.12-slim container image
├── LICENSE                   # MIT License
├── docker-compose.yml        # PostgreSQL, API, plus provisioned Redis/Kafka/worker
├── requirements.txt          # Full container dependencies
└── requirements-dev.txt      # Local dev dependencies (excludes aiokafka)
```

---

## License

This project is licensed under the [MIT License](LICENSE).
