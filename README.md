# Secure Cloud Image Platform

A containerized image-storage REST API built with **FastAPI, Docker, Amazon EC2, and Amazon S3**. The service validates uploaded images and stores them in a private S3 bucket, with a pluggable local-filesystem backend for development.

## Features

- Upload and retrieve images through REST API endpoints.
- Validate JPEG, PNG, and WEBP image formats.
- Enforce a 5 MB upload limit.
- Reject corrupted images and protect against decompression-bomb files.
- Pluggable storage interface with local-filesystem and Amazon S3 implementations.
- Private S3 object storage with public access blocked and AES-256 server-side encryption.
- Docker image runs as a non-root application user.
- Docker Compose support for local development.
- Health-check endpoint and automated unit/API tests.
- Terraform configuration for selected S3 security controls.
- Verified AWS deployment using an EC2 instance profile instead of embedding AWS credentials in the application container.

## Architecture

### Local development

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
 Local filesystem Amazon S3
```

### AWS deployment (verified)

```text
Browser / Swagger UI
        |
        | HTTP (demo endpoint; source-IP restricted)
        v
Amazon EC2 (Amazon Linux 2023)
  Docker container
  FastAPI + Uvicorn
        |
        v
  S3Storage / Boto3
        |
        | temporary credentials from EC2 instance profile
        v
Amazon S3 (private bucket, SSE-S3 AES-256)
```

The deployed container uses the EC2 instance profile (`LabRole`) to obtain temporary AWS credentials through the AWS SDK credential provider chain. AWS access keys are not baked into the image or passed to the production container.

## Technology Stack

| Technology | Purpose |
|---|---|
| Python 3.12 | Application runtime |
| FastAPI | REST API framework |
| Uvicorn | ASGI server |
| Pillow | Image decoding and validation |
| Boto3 | AWS SDK for Python |
| Amazon EC2 | Hosts the deployed API container |
| Amazon S3 | Cloud object storage |
| AWS IAM instance profile | Supplies temporary credentials to the EC2 workload |
| AWS Systems Manager Session Manager | Administrative access to EC2 without inbound SSH |
| Docker | Containerization |
| Docker Compose | Local container management |
| Terraform | Infrastructure as Code for selected S3 security controls |
| Pytest | Automated testing |

## API Endpoints

| Method | Endpoint | Description | Verified response |
|---|---|---|---|
| GET | `/health` | Service health check | `200 OK` |
| POST | `/api/v1/images` | Upload an image | `201 Created` |
| GET | `/api/v1/images/{image_id}` | Retrieve an image | `200 OK` |

Interactive API documentation is available at `/docs` when the service is running.

## Local Development

Create and activate a virtual environment:

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
```

Install application and development dependencies:

```powershell
python -m pip install -r requirements.txt
python -m pip install -r requirements-dev.txt
```

Run the API using local filesystem storage:

```powershell
$env:STORAGE_BACKEND = "local"
python -m uvicorn app.main:app --reload --port 8000
```

Open the API documentation:

`http://localhost:8000/docs`

### Configure S3 storage locally

Set the application configuration:

```powershell
$env:STORAGE_BACKEND = "s3"
$env:S3_BUCKET = "<your-s3-bucket-name>"
$env:AWS_REGION = "us-east-1"
$env:AWS_DEFAULT_REGION = "us-east-1"
```

Configure AWS credentials using an approved AWS CLI profile or temporary credentials in your local environment. Do not hardcode credentials in source code, Dockerfiles, Compose files, or committed environment files. The AWS SDK uses its default credential provider chain.

The example environment file (`.env.example`) contains configuration placeholders only. Keep real credentials out of Git.

## Docker

Build the image locally:

```powershell
docker build -t secure-cloud-image-platform:0.1.0 .
```

Start the local application:

```powershell
docker compose up --build -d
```

Check container status and logs:

```powershell
docker compose ps
docker compose logs --tail 100 api
```

Stop the local application:

```powershell
docker compose down
```

The production deployment image used in the AWS demonstration was tagged `secure-cloud-image-processing-platform:0.1.1` and built for `linux/amd64`.

## AWS Deployment

The application was deployed and tested on Amazon EC2 in `us-east-1` using Amazon Linux 2023 and Docker.

### Deployment approach

1. Build the Docker image locally for `linux/amd64`.
2. Save the image as a tar archive.
3. Transfer the archive to the private S3 bucket.
4. Download the archive from S3 onto EC2 using the instance profile.
5. Load and run the image with Docker.
6. Configure `STORAGE_BACKEND=s3`, `S3_BUCKET`, and `AWS_REGION` in the container.
7. Let Boto3 obtain temporary credentials from the EC2 instance profile.

Example image build:

```powershell
docker build --platform linux/amd64 -t secure-cloud-image-processing-platform:0.1.1 .
```

The production container is configured with:

- `STORAGE_BACKEND=s3`
- `S3_BUCKET=<your-s3-bucket-name>`
- `AWS_REGION=us-east-1`
- `AWS_DEFAULT_REGION=us-east-1`

No static AWS credentials are passed to the production container. The EC2 instance profile must grant the application the required S3 permissions for its object prefix (at minimum, `s3:PutObject` and `s3:GetObject` on the relevant objects).

For this demonstration, the container used EC2 host networking to reach the instance metadata service. The EC2 security group allowed inbound TCP port `8000` only from the operator's public IP address (`/32`); SSH was not opened, and the instance was managed through Systems Manager Session Manager.

The EC2 public IPv4 address is dynamically assigned and may change after the instance is stopped and started. Use the current address shown in the EC2 console rather than relying on a hard-coded IP address.

## Verified AWS Deployment Test

The live deployment completed the following checks:

- EC2 instance status checks passed.
- Systems Manager Session Manager connected successfully.
- Docker installed and ran a `hello-world` container on EC2.
- The EC2 instance profile assumed the `LabRole` role.
- A test object was uploaded to S3 from EC2 and retrieved successfully.
- The deployed FastAPI `/health` endpoint returned `200 OK`.
- An image was uploaded through the deployed API and returned `201 Created` with `"storage": "s3"`.
- The image was retrieved through the deployed API and returned `200 OK` with image content.
- The corresponding image object was visible in the S3 bucket under the `images/` prefix.

The successful API upload returned a PNG image ID and `storage: "s3"`; the corresponding GET endpoint returned the image successfully. The S3 storage adapter uses the object key format `images/{image_id}` (the object key does not include the filename extension).

## Terraform

Terraform configuration is maintained in the `infra/` directory.

The current configuration manages selected security controls on the existing S3 bucket:

- S3 public access block.
- S3 bucket ownership controls (`BucketOwnerEnforced`).
- Default server-side encryption using AES-256 (SSE-S3).

These controls were imported into Terraform state and a Terraform plan reported no changes at the time of verification. The bucket itself is not fully managed as a Terraform resource, and the local Terraform state file is intentionally excluded from Git. AWS Academy account restrictions prevented inspection of the bucket Object Lock configuration, so a full-bucket import was not completed.

Useful commands:

```powershell
terraform -chdir=infra init
terraform -chdir=infra fmt -check
terraform -chdir=infra validate
terraform -chdir=infra plan
```

Do not commit Terraform state files, plan files, credentials, or other secrets. The imported state is local and is intentionally not included in this repository. A fresh clone therefore does not have that state: do not run `terraform apply` from a fresh clone until you have securely configured state and imported the existing bucket controls.

## Tests

Install the development dependencies and run the test suite:

```powershell
python -m pip install -r requirements-dev.txt
python -m pytest -v
```

The repository contains automated unit and API integration tests. Test results should be regenerated in the current environment before publishing a specific passing-test count.

## Security Notes and Limitations

- S3 public access is blocked; bucket ownership controls are set to `BucketOwnerEnforced`.
- S3 default server-side encryption uses AES-256 (SSE-S3).
- The Docker application runs as a non-root user.
- Production EC2 access uses an IAM instance profile; do not embed long-lived or temporary AWS credentials in the image.
- Terraform state, local environment files, private keys, and uploads must remain outside Git.
- The demonstrated API endpoint uses HTTP, not HTTPS.
- API authentication and per-user image ownership/authorization are not yet implemented. The demonstration security group restricts access to a specific source IP, but that is not a substitute for application authentication.
- Use non-sensitive test images only. Add HTTPS, authentication, authorization, and image ownership enforcement before exposing the service to general users or handling private images.
- The deployed Docker image tag is `0.1.1`; the FastAPI/OpenAPI application metadata shown by the running service still reports version `0.1.0` and should be aligned in a subsequent release.

## Project Status

**AWS deployment and end-to-end S3 image upload/retrieval have been verified.** Local Docker development, an EC2-hosted FastAPI container, EC2 instance-profile authentication, and private S3 object storage are working. Production hardening (HTTPS and application-level authentication/authorization) remains outstanding.

## Evidence Images
<img width="1366" height="729" alt="image" src="https://github.com/user-attachments/assets/560fba43-3aa6-4d3f-a129-23b3ae01b50b" />
<img width="1272" height="498" alt="image" src="https://github.com/user-attachments/assets/63bf4a5d-2616-4b09-8472-f62e1b255173" />
<img width="1326" height="730" alt="image" src="https://github.com/user-attachments/assets/8388bb50-74fe-4199-ad17-d48ae932b51e" />
<img width="1064" height="694" alt="image" src="https://github.com/user-attachments/assets/1ead3ed7-0bcf-45bf-bc09-4cba16a56c30" />
<img width="1333" height="658" alt="image" src="https://github.com/user-attachments/assets/1b693d70-6775-4682-9103-db4ede28ec16" />
<img width="1339" height="693" alt="image" src="https://github.com/user-attachments/assets/e9dafa34-8458-4dc0-9ea2-ca944a5130b6" />
<img width="1366" height="662" alt="image" src="https://github.com/user-attachments/assets/07d679c4-8343-40f5-9621-0ee043d4f997" />







