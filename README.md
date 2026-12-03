
# Secure Cloud Image Platform

A containerized image-processing REST API built with FastAPI, Docker, and Amazon S3.

## Features

- Image upload and retrieval through REST endpoints.
- Image format validation (JPEG, PNG, WEBP).
- 5 MB upload limit.
- Corrupted-image and decompression-bomb protection.
- Pluggable storage architecture.
- Local filesystem and Amazon S3 storage.
- Private S3 bucket with AES-256 server-side encryption.
- Docker containerization and Docker Compose.
- Persistent Docker volume.
- Terraform infrastructure configuration.
- Automated unit and API integration tests.

## Architecture

```text
Client / Swagger UI
        |
        v
     FastAPI
        |
        v
 Storage Interface
      /       \
 LocalStorage  S3Storage
      |           |
 Docker Volume  Amazon S3
```

## Technology Stack

| Technology | Purpose |
|---|---|
| Python 3.12 | Application runtime |
| FastAPI | REST API |
| Pillow | Image validation |
| Boto3 | AWS integration |
| Amazon S3 | Cloud object storage |
| Docker | Containerization |
| Docker Compose | Container management |
| Terraform | Infrastructure as Code |
| Pytest | Automated testing |

## API Endpoints

| Method | Endpoint | Description |
|---|---|---|
| GET | `/health` | Service health |
| POST | `/api/v1/images` | Upload an image |
| GET | `/api/v1/images/{image_id}` | Retrieve an image |

## Local Development

Create and activate a virtual environment:

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
```

Install dependencies:

```powershell
python -m pip install -r requirements.txt
python -m pip install -r requirements-dev.txt
```

Start the API:

```powershell
$env:STORAGE_BACKEND = "local"
python -m uvicorn app.main:app --reload --port 8000
```

Swagger documentation:

`http://localhost:8000/docs`

## Docker

Build the image:

```powershell
docker build -t secure-cloud-image-platform:0.1.0 .
```

Start the application:

```powershell
docker compose up --build -d
```

Check container health:

```powershell
docker compose ps
```

## AWS S3 Configuration

The application supports Amazon S3 through Boto3.

Configure the following environment variables:

- `STORAGE_BACKEND=s3`
- `S3_BUCKET`
- `AWS_REGION`
- `AWS_ACCESS_KEY_ID`
- `AWS_SECRET_ACCESS_KEY`
- `AWS_SESSION_TOKEN`

Use temporary AWS credentials or an appropriate IAM role. Never commit credentials to this repository.

## Tests

Run the complete automated test suite:

```powershell
python -m pytest -v
```

The project has currently passed 18 automated tests.

## Terraform

Terraform configuration is maintained in the `infra/` directory.

The existing S3 bucket is currently managed manually through AWS. Terraform import and state management are planned next.

## Security Notes

- S3 public access is blocked.
- S3 default encryption uses AES-256.
- The Docker application runs as a non-root user.
- Secrets and Terraform state must remain outside Git.
- API authentication and authorization must be implemented before public production deployment.

## Project Status

Docker Compose and live AWS S3 image upload and retrieval have been verified.

Terraform infrastructure import and cloud deployment are ongoing.
