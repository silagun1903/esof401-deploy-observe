# ESOF401 Final Assignment - Notes API (Package, Deploy and Observe)

**Student:** Hatice Sıla Gün - **ID:** 20222022432

A small Flask "notes" service that is packaged with **Docker**, built/tested/packaged automatically with **GitHub Actions**, and monitored with **Prometheus + Grafana**.

## Architecture

```mermaid
flowchart LR
  Dev[Developer] -->|git push| GH[GitHub repo]
  GH --> CI[GitHub Actions: build, test, package]
  CI -->|push image| GHCR[GitHub Container Registry]
  subgraph Compose[docker compose]
    App[notes-app :5000] -->|/metrics| Prom[Prometheus :9090]
    Prom --> Graf[Grafana :3000]
  end
  User[curl / browser] --> App
```

## Requirements

- Docker Desktop (Docker Engine + Compose)
- `curl` (to try the API)

## Run everything

```bash
docker compose up --build
```

| Service | URL | Notes |
|---|---|---|
| Notes API | http://localhost:5001 | host port 5001 maps to container port 5000 (macOS uses 5000 for AirPlay) |
| Prometheus | http://localhost:9090 | check Status > Targets and the Alerts page |
| Grafana | http://localhost:3000 | user `admin`, password `admin` (override with `GRAFANA_USER` / `GRAFANA_PASSWORD`) |

The Grafana dashboard **"ESOF401 - Hatice Sıla Gün - 20222022432 - Notes API"** is provisioned automatically.

Stop everything with `docker compose down`.

## API endpoints

| Method | Path | Description |
|---|---|---|
| GET | `/health` | status of the application |
| GET | `/notes` | list notes |
| POST | `/notes` | create a note, body `{"text": "..."}` |
| GET | `/notes/<id>` | get one note (404 if missing) |
| GET | `/metrics` | Prometheus metrics |
| GET | `/error-demo` | demo helper: always returns 500 and logs an ERROR |

```bash
curl http://localhost:5001/health
curl -X POST http://localhost:5001/notes -H "Content-Type: application/json" -d '{"text":"my first note"}'
curl http://localhost:5001/notes
```

Logs are written to stdout as JSON (levels INFO, WARNING, ERROR) and contain the student name and ID:

```bash
docker logs notes-app --tail 10
```

## Generate traffic (normal requests and errors)

```bash
chmod +x scripts/generate_traffic.sh
./scripts/generate_traffic.sh
```

Then open the Grafana dashboard (time range "Last 5 minutes") and the Prometheus Alerts page.

## Tests

```bash
pip install -r requirements-dev.txt
cd app && pytest -v
```

## CI/CD pipeline

`.github/workflows/ci.yml` runs on every push to `main`:

1. **Build** - install dependencies and compile the code
2. **Test** - run the unit tests with pytest
3. **Package** - build the Docker image, smoke-test `/health`, and push it to GitHub Container Registry (`ghcr.io/silagun1903/esof401-deploy-observe`)

## Configuration files

| File | Purpose |
|---|---|
| `Dockerfile` | image of the app (non-root user, healthcheck, gunicorn) |
| `docker-compose.yml` | starts app, Prometheus and Grafana together |
| `prometheus/prometheus.yml` | scrapes `app:5000/metrics` every 5 seconds |
| `prometheus/alert_rules.yml` | alerts: app down, high server error rate |
| `grafana/provisioning/` | data source and dashboard provisioning |
| `grafana/dashboards/notes-app.json` | dashboard with 6 panels |

## Security

No passwords or tokens are stored in the repository. Grafana credentials come from environment variables, and the pipeline uses the automatic `GITHUB_TOKEN`.
