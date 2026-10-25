# DevOps for Cloud Computing (CSC418) - Lab Mid Examination
**COMSATS University Islamabad, Lahore Campus**  
**Department of Computer Science**  
**Course Instructor:** Dr. M. Hasanain Ch  
**Stack:** MERN (MongoDB, Express.js, React, Node.js) with Docker, Docker Compose, AWS EC2, ALB, ASG & Selenium WebDriver.

---

## 📑 Project Structure

```text
devops-mern-project/
├── backend/
│   ├── server.js              # Express REST API + MongoDB Mongoose models + Health check
│   ├── package.json           # Backend dependencies (express, mongoose, cors)
│   ├── Dockerfile             # Multi-layer cached Node.js Alpine Dockerfile
│   └── .dockerignore
├── frontend/
│   ├── src/
│   │   ├── App.jsx            # React UI with persistent task list & diagnostics
│   │   ├── App.css            # Responsive modern UI styling
│   │   └── main.jsx
│   ├── index.html
│   ├── vite.config.js
│   ├── nginx.conf             # Production Nginx reverse proxy configuration
│   ├── package.json
│   ├── Dockerfile             # Multi-stage Docker build (Node.js build -> Nginx runtime)
│   └── .dockerignore
├── selenium-test/
│   ├── test_app.py            # Automated Selenium WebDriver test script
│   └── requirements.txt       # Selenium & webdriver-manager
├── scripts/
│   ├── setup-ec2.sh           # Automated EC2 User Data / installation script
│   ├── demo-linux-admin.sh    # Demonstrates Task 2 (mkdir, chmod, chown, ps, df)
│   └── demo-volume-persistence.sh # Demonstrates Task 4 (named volume persistence proof)
├── docker-compose.yml         # Multi-container orchestration (Task 5)
├── AWS_DEPLOYMENT_GUIDE.md    # Step-by-step ALB & Auto Scaling Group setup (Task 1)
├── VIVA_PREPARATION_GUIDE.md  # 15 Marks comprehensive Section B Viva defense guide
└── README.md
```

---

## 🚀 Section A: Practical Deliverables & Commands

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
   docker run -d -p 5000:5000 --name test-backend mern-backend:1.0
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
1. Creates named volume: `docker volume create mern_mongo_data`.
2. Inserts a record via the API into MongoDB.
3. Completely destroys containers with `docker compose down`.
4. Shows `docker volume ls` to prove volume still exists on the host.
5. Launches new containers with `docker compose up -d`.
6. Queries the database again and proves the record is still present.

### Task 5: Docker Compose Multi-Container Application [2 Marks]
To build and run all 3 services (`database`, `backend`, `frontend`) connected via a bridge network:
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

---

## 🎓 Section B: Viva Preparation [15 Marks]
Refer to the dedicated [`VIVA_PREPARATION_GUIDE.md`](./VIVA_PREPARATION_GUIDE.md) covering all 6 viva assessment criteria:
1. AWS EC2, Load Balancing & Auto Scaling (3 Marks)
2. Linux commands and file permissions (2 Marks)
3. Docker images, Dockerfile and containers (3 Marks)
4. Docker volumes and data persistence (2 Marks)
5. Docker Compose and multi-container communication (3 Marks)
6. Selenium testing and test execution (2 Marks)

