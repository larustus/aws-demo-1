# Flask Comments API

A Python 3.12 Flask demo with a SQLite-backed comments API and two internal
microservices for moderation and comment statistics.

## Multi-Service Architecture

The project contains three Flask services:

| Service | Port | Purpose |
| --- | --- | --- |
| `comments-api` | `5000` | Public API that stores comments in SQLite |
| `moderation-api` | `5001` | Rejects comments containing blocked phrases |
| `stats-api` | `5002` | Calculates comment length and word count |

Before saving a comment, `comments-api` calls `moderation-api`. If moderation is
unavailable, the request fails closed with HTTP `503`. After saving an allowed
comment, `comments-api` calls `stats-api`. If stats is unavailable, the saved
comment is still returned with a `warning` field.

In Kubernetes, SQLite remains mounted from the existing PVC. The public
`flask-comments-api` Service remains a NodePort Service. The `moderation-api`
and `stats-api` Services are internal ClusterIP Services.

## Configuration

`comments-api` reads these environment variables:

| Variable | Purpose |
| --- | --- |
| `DB_PATH` | SQLite database file path |
| `MODERATION_API_URL` | Moderation endpoint URL |
| `STATS_API_URL` | Stats endpoint URL |

If `DB_PATH` is not set, the app uses `comments.db` in the project root.
Database tables are created automatically when the app starts.

## Run Locally

Create and activate a Windows virtual environment, then install dependencies:

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
```

Run the three services in separate terminals:

```powershell
python moderation_api.py
python stats_api.py
$env:MODERATION_API_URL = "http://127.0.0.1:5001/moderate"
$env:STATS_API_URL = "http://127.0.0.1:5002/stats/analyze"
python run.py
```

## Docker

Build all three images:

```powershell
docker build -t flask-comments-api:1.0 .
docker build -f Dockerfile.moderation -t moderation-api:1.0 .
docker build -f Dockerfile.stats -t stats-api:1.0 .
```

Run the complete stack with Docker Compose:

```powershell
docker compose up --build
```

Stop the stack with `docker compose down`. Add `-v` to remove the named SQLite
data volume as well.

## Kubernetes

The manifests reference `larustus/flask-comments-api:1.0`,
`larustus/moderation-api:1.0`, and `larustus/stats-api:1.0`. Build, tag, and
publish equivalent images for the cluster you use, then update the manifest
image values if needed.

Apply all resources:

```powershell
kubectl apply -f k8s/
kubectl get all -n flask-demo
kubectl get pvc -n flask-demo
```

Remove them:

```powershell
kubectl delete -f k8s/
```

## Helm

Render the chart locally:

```powershell
helm template flask-comments-api .\helm\flask-comments-api
```

Install or upgrade it:

```powershell
helm install flask-comments-api .\helm\flask-comments-api
helm upgrade flask-comments-api .\helm\flask-comments-api
```

Image repositories, tags, and service ports can be overridden in
`helm/flask-comments-api/values.yaml`.

## Test Commands

The public comments API is available through its NodePort:

```powershell
curl.exe http://localhost:30080/health
```

Port-forward the internal services in separate terminals:

```powershell
kubectl port-forward -n flask-demo service/moderation-api 5001:5001
kubectl port-forward -n flask-demo service/stats-api 5002:5002
```

Check their health endpoints:

```powershell
curl.exe http://127.0.0.1:5001/health
curl.exe http://127.0.0.1:5002/health
```

Create an allowed comment:

```powershell
Invoke-RestMethod `
  -Method Post `
  -Uri http://localhost:30080/comments `
  -ContentType "application/json" `
  -Body '{"author":"Aleks","content":"Hello Kubernetes"}'
```

Create a blocked comment:

```powershell
Invoke-RestMethod `
  -Method Post `
  -Uri http://localhost:30080/comments `
  -ContentType "application/json" `
  -Body '{"author":"Aleks","content":"This is spam"}'
```

List stored comments:

```powershell
curl.exe http://localhost:30080/comments
```

Invalid requests return HTTP `400` when `author` or `content` is missing or
blank. Blocked comments also return HTTP `400` and are not saved.
