# DevOps for Cloud Computing (CSC418): MERN Stack DevOps Project
**COMSATS University Islamabad, Lahore Campus** · **Department of Computer Science**  
**Course Instructor:** Dr. M. Hasanain Ch · **Reg No:** SP23-BSE-122  
**Stack:** MERN (MongoDB, Express.js, React, Node.js) with Docker, Docker Compose, GitHub Actions CI/CD, Kubernetes, AWS (EC2, ALB, ASG) & Selenium WebDriver.

[![CI/CD Pipeline](https://github.com/HuzaifaSiddqui/devops-mern-project/actions/workflows/ci-cd.yml/badge.svg)](https://github.com/HuzaifaSiddqui/devops-mern-project/actions/workflows/ci-cd.yml)

| Document | What it covers |
|---|---|
| [`FINAL_TERM_GUIDE.md`](./FINAL_TERM_GUIDE.md) | How everything works, from scratch: Docker, Compose, CI/CD, **Kubernetes explained from zero**, request flow, Selenium, viva Q&A |
| [`VIVA_COMMANDS.md`](./VIVA_COMMANDS.md) | Every command for the live viva, with its purpose and expected output, plus demos and troubleshooting |
| [`AWS_DEPLOYMENT_GUIDE.md`](./AWS_DEPLOYMENT_GUIDE.md) | Mid-term: AWS ALB + Auto Scaling Group setup |

---

## 🏗️ Architecture

```
                 ┌──────────────┐      ┌──────────────┐      ┌──────────────┐
 Browser ──────► │   FRONTEND   │ ───► │   BACKEND    │ ───► │   DATABASE   │
                 │ React + Nginx│ /api │ Node/Express │      │   MongoDB    │
                 │   port 80    │      │  port 5000   │      │  port 27017  │
                 └──────────────┘      └──────────────┘      └──────┬───────┘
                                                                    │
                                                    named volume / PersistentVolume
```

| Where it runs | App URL | Backend | Database storage |
|---|---|---|---|
| Docker Compose | http://localhost | 1 container (also on http://localhost:5001) | named volume `mern_final_mongo_data` |
| Kubernetes (Docker Desktop) | http://localhost:8080 | 2 replicas behind a Service | PVC `mongo-pvc` (1Gi) |
| GitHub Actions | (CI runner) | Compose for tests, Kind cluster for deploy | temporary |

---

## 📑 Project Structure

```text
devops-mern-project/
├── .github/workflows/
│   └── ci-cd.yml              # CI/CD: build → test (Selenium) → push to Docker Hub → deploy to Kubernetes
├── backend/
│   ├── server.js              # Express REST API + Mongoose model + /api/health
│   ├── package.json
│   ├── Dockerfile             # Node 20 Alpine image with HEALTHCHECK
│   └── .dockerignore
├── frontend/
│   ├── src/                   # React UI (App.jsx, App.css, main.jsx)
│   ├── nginx.conf             # Serves the React build + reverse-proxies /api/ to backend:5000
│   ├── vite.config.js
│   ├── package.json
│   ├── Dockerfile             # Multi-stage: Node build → Nginx runtime
│   └── .dockerignore
├── database/
│   └── Dockerfile             # FROM mongo:latest, EXPOSE 27017
├── k8s/
│   ├── mongo.yaml             # PVC + Deployment + ClusterIP Service (mongo-service:27017)
│   ├── backend.yaml           # Deployment (2 replicas, probes) + ClusterIP Service (backend:5000)
│   └── frontend.yaml          # Deployment + LoadBalancer Service (localhost:8080)
├── tests/
│   ├── test_app.py            # Final-term Selenium suite (4 tests, PASS/FAIL output, BASE_URL env var)
│   └── requirements.txt
├── selenium-test/             # Mid-term Selenium script
├── scripts/
│   ├── setup-ec2.sh           # EC2 user data / installation script
│   ├── demo-linux-admin.sh    # Linux admin demo (mkdir, chmod, chown, ps, df)
│   └── demo-volume-persistence.sh # Named-volume persistence proof
├── docker-compose.yml         # 3 services on a bridge network with a named volume
├── FINAL_TERM_GUIDE.md
├── VIVA_COMMANDS.md
├── AWS_DEPLOYMENT_GUIDE.md
└── README.md
```

---

## 🎯 Final-Term Lab

### Section A: Containerization
Separate Dockerfiles for all three tiers: [`frontend/Dockerfile`](./frontend/Dockerfile), [`backend/Dockerfile`](./backend/Dockerfile), [`database/Dockerfile`](./database/Dockerfile). [`docker-compose.yml`](./docker-compose.yml) builds and starts `mongodb`, `backend` and `frontend` on the `mern_app_network` bridge network, with MongoDB data in the named volume `mongo_data:/data/db`.

```bash
docker compose up -d --build
docker compose ps                         # 3 containers Up, backend (healthy)
docker volume ls | grep mern_final        # named volume
docker network inspect mern_app_network   # all 3 containers on the bridge network
curl http://localhost/api/health          # "status":"UP", "database":"CONNECTED"
```
> Upgrading from the mid-term stack? Run `docker compose down --remove-orphans` once first: the database service was renamed from `database` to `mongodb`.

### Section B: CI/CD (GitHub Actions)
[`.github/workflows/ci-cd.yml`](./.github/workflows/ci-cd.yml) runs on every push and pull request to `main`:

| Stage | Job | What happens |
|---|---|---|
| 1–2 | `build` | Checkout, set up Node.js 20, build backend (`npm install` + syntax check) and frontend (`npm run build`) |
| 3 | `test` | Start the full stack with Docker Compose, run the Selenium suite in headless Chrome |
| 4 | `docker` | Log in with `DOCKERHUB_USERNAME` / `DOCKERHUB_TOKEN` secrets, push `mern-backend` and `mern-frontend` (`latest` + commit SHA) (pushes to `main` only) |
| 5 | `deploy` | Create a Kind Kubernetes cluster, `kubectl apply -f k8s/`, wait for all rollouts, smoke-test `/api/health` |

Images: [`muhammadhuzaifa394/mern-backend`](https://hub.docker.com/r/muhammadhuzaifa394/mern-backend) · [`muhammadhuzaifa394/mern-frontend`](https://hub.docker.com/r/muhammadhuzaifa394/mern-frontend)

### Section C: Kubernetes
Manifests in [`k8s/`](./k8s/) for a local Docker Desktop cluster, using the Docker Hub images:

| File | Objects |
|---|---|
| `mongo.yaml` | PersistentVolumeClaim `mongo-pvc` (1Gi) · Deployment `mongo` · ClusterIP Service `mongo-service:27017` |
| `backend.yaml` | Deployment `backend` (2 replicas, `MONGO_URI=mongodb://mongo-service:27017/devops_mid_db`, readiness/liveness probes) · ClusterIP Service `backend:5000` |
| `frontend.yaml` | Deployment `frontend` · LoadBalancer Service on port **8080** |

```bash
kubectl config use-context docker-desktop
kubectl apply -f k8s/
kubectl get pods        # 4 pods Running
kubectl get svc         # frontend LoadBalancer 8080
kubectl get pvc         # mongo-pvc Bound
open http://localhost:8080
```

### Section D: Selenium automated testing
[`tests/test_app.py`](./tests/test_app.py) contains 4 tests:
1. Homepage loads, and the title and main sections render
2. The add-task form creates a task and the counter goes up
3. The backend API works through the frontend (`/api/health`, `/api/items`), and the UI badges show UP / CONNECTED
4. The Delete button removes the task from the UI and the database

```bash
python3 -m pip install --user -r tests/requirements.txt
python3 tests/test_app.py                                  # Docker Compose (default BASE_URL=http://localhost)
BASE_URL=http://localhost:8080 python3 tests/test_app.py   # Kubernetes
HEADLESS=0 python3 tests/test_app.py                       # show the browser
```
Output is one `[PASS]`/`[FAIL]` line per test plus a summary. The exit code is non-zero on failure.

---

# 📘 Mid-Term Lab (kept for reference)

## Practical Deliverables & Commands

### Task 1: AWS Load Balancer & Auto Scaling Group [2 Marks]
- Detailed step-by-step guide is documented in [`AWS_DEPLOYMENT_GUIDE.md`](./AWS_DEPLOYMENT_GUIDE.md).
- Architecture:
  - Application Load Balancer (ALB) listening on port 80 across 2 Availability Zones.
  - Auto Scaling Group (ASG) maintaining a minimum and desired capacity of **2 EC2 instances**.
  - Target Group with HTTP health check path: `/api/health`.

### Task 2: Linux Administration & Permissions [1 Mark]
Execute the automated demonstration script or run manual commands:
```bash
bash scripts/demo-linux-admin.sh
```
Manual commands:
```bash
# Create directory structure
mkdir -p /opt/devops-mern-project/data /opt/devops-mern-project/logs

# Set directory permissions: Owner rwx (7), Group rx (5), Others rx (5)
chmod 755 /opt/devops-mern-project

# Restrict sensitive environment files to Owner rw only (600)
chmod 600 backend/.env 2>/dev/null || true

# Change ownership
sudo chown -R $USER:$USER /opt/devops-mern-project

# Check process and system metrics
ps aux | grep docker
df -h
free -m
```

### Task 3: Docker Installation & Custom Images [2 Marks]
1. **Install Docker** (Automated via `scripts/setup-ec2.sh` or):
   ```bash
   sudo dnf install -y docker git || sudo apt-get install -y docker.io git
   sudo systemctl enable --now docker
   sudo usermod -aG docker $USER
   ```
2. **Build Custom Backend Image**:
   ```bash
   cd backend
   docker build -t mern-backend:1.0 .
   docker images
   ```
3. **Run Container from Custom Image**:
   ```bash
   docker run -d -p 5002:5000 --name test-backend mern-backend:1.0   # host port 5000 is taken by macOS AirPlay
   docker ps
   docker logs test-backend
   docker stop test-backend && docker rm test-backend
   ```

### Task 4: Docker Named Volume & Persistence [1 Mark]
Run the automated test script that proves data persistence after container recreation:
```bash
bash scripts/demo-volume-persistence.sh
```
**How it works:**
1. Checks the named volume `mern_final_mongo_data` (creates it if missing).
2. Inserts a record via the API into MongoDB.
3. Completely destroys containers with `docker compose down`.
4. Shows `docker volume ls` to prove volume still exists on the host.
5. Launches new containers with `docker compose up -d`.
6. Queries the database again and proves the record is still present.

### Task 5: Docker Compose Multi-Container Application [2 Marks]
To build and run all 3 services (`mongodb`, `backend`, `frontend`) connected via a bridge network:
```bash
# Start all services in background
docker compose up -d --build

# View container status
docker compose ps

# View live application logs
docker compose logs -f

# Verify API health endpoint
curl http://localhost/api/health
```

### Task 6: Selenium WebDriver Automated Testing [2 Marks]
1. Install Python dependencies:
   ```bash
   cd selenium-test
   pip install -r requirements.txt
   ```
2. Execute the test against local deployment or AWS ALB DNS:
   ```bash
   # Run against localhost
   python3 test_app.py --url http://localhost

   # Run against AWS Load Balancer DNS
   python3 test_app.py --url http://<ALB-DNS-NAME>
   ```
- The script automatically navigates to the app, verifies the title and header, inputs a test record, clicks Submit, asserts that the new record is rendered in the DOM, and saves a screenshot evidence file: `selenium_test_evidence.png`.
