# Section B: Viva Preparation & Conceptual Defense Guide (15 Marks)

This guide prepares you to score 100% (15/15) in the oral viva examination conducted for **DevOps for Cloud Computing (CSC418)**.

---

## 1. AWS EC2, Load Balancing & Auto Scaling Concepts (3 Marks)

### Q1: What is an AWS Application Load Balancer (ALB) and at which OSI layer does it operate?
- **Answer:** An Application Load Balancer operates at **Layer 7 (Application Layer)** of the OSI model. It routes incoming HTTP/HTTPS traffic to targets (EC2 instances, containers, IP addresses) based on advanced request attributes, such as URL paths (`/api/*`), host headers, or HTTP methods.
- **Why we used it:** It terminates client traffic, evenly distributes requests across our Auto Scaling EC2 instances, and automatically routes traffic away from unhealthy instances based on our `/api/health` target group check.

### Q2: What is an Auto Scaling Group (ASG) and how does it maintain High Availability?
- **Answer:** An Auto Scaling Group monitors EC2 application instances and automatically adjusts capacity to maintain steady, predictable performance.
- Key parameters:
  - **Desired Capacity (2):** Number of instances AWS will always attempt to keep running.
  - **Minimum Capacity (2):** Lower bound beneath which the group will not scale in.
  - **Maximum Capacity (4):** Upper bound beyond which the group will not scale out during heavy spikes.
- **Self-Healing / Fault Tolerance:** If an EC2 instance crashes or fails the ALB health check, the ASG automatically terminates the unhealthy instance and provisions a brand new EC2 instance in another Availability Zone using the Launch Template.

### Q3: What is the purpose of an ALB Target Group and Health Checks?
- **Answer:** A Target Group routes requests to registered instances. Health checks periodically send an HTTP `GET` request (e.g. to `/api/health` every 15-30s). If an instance responds with HTTP 200 within timeout limits for a consecutive threshold (e.g., 2 times), it is marked **Healthy**; otherwise, it is marked **Unhealthy** and the ALB stops directing client traffic to it.

---

## 2. Linux Commands & File Permissions (2 Marks)

### Q4: Explain the Linux file permission system (Octal vs. Symbolic representation).
- **Answer:** Linux file permissions are divided into three user classes:
  1. **Owner (`u`)**
  2. **Group (`g`)**
  3. **Others (`o`)**
- Permission weights: **Read (`r` = 4)**, **Write (`w` = 2)**, **Execute (`x` = 1)**.
- Common permission masks used in our lab:
  - `chmod 755 /opt/devops-app`: Owner has `rwx` (4+2+1=7), Group has `r-x` (4+0+1=5), Others have `r-x` (4+0+1=5). Essential for executable application directories.
  - `chmod 644 app.log`: Owner has `rw-` (4+2=6), Group has `r--` (4), Others have `r--` (4).
  - `chmod 600 .env`: Owner has `rw-` (6), Group and Others have `---` (0). Crucial for credentials and security.

### Q5: What is the difference between `chmod` and `chown`?
- **`chmod` (Change Mode):** Modifies access rights (read, write, execute) of a file or directory.
- **`chown` (Change Owner):** Changes the user and/or group ownership of a file or directory (e.g., `sudo chown -R ec2-user:ec2-user /opt/devops-mern-project`).

### Q6: Which commands do you use for Linux process and resource monitoring?
- `ps aux | grep docker`: Lists running processes.
- `top` / `htop`: Real-time interactive process viewer showing CPU and RAM consumption.
- `df -h`: Displays human-readable disk space usage across filesystem mounts.
- `free -m`: Displays available and consumed RAM memory in megabytes.

---

## 3. Docker Images, Dockerfile & Containers (3 Marks)

### Q7: What is the difference between a Docker Image and a Docker Container?
- **Docker Image:** A read-only, immutable blueprint/template created with layered instructions defined in a `Dockerfile`.
- **Docker Container:** A runnable, isolated instance of an image with a writeable container layer (Union File System) executed in an isolated user-space using Linux kernel namespaces (PID, NET, IPC) and cgroups (resource limits).

### Q8: Explain Multi-Stage Docker builds and why we used them in the frontend Dockerfile.
- **Answer:** In our `frontend/Dockerfile`, we used a 2-stage build:
  1. **Build Stage (`FROM node:20-alpine AS build`):** Installs development tools and npm packages to compile the React code into static HTML/JS/CSS assets (`npm run build`).
  2. **Production Stage (`FROM nginx:alpine`):** Only copies the static `dist/` directory into Nginx.
- **DevOps Benefits:**
  - Dramatically shrinks the final image size (from ~800MB down to ~25MB).
  - Reduces attack surface by eliminating Node.js, npm, and dev-dependencies from the runtime container.

### Q9: How does Docker Layer Caching work and how did we optimize our Dockerfile?
- **Answer:** Docker caches the output of each command (`RUN`, `COPY`, `ADD`). In our `backend/Dockerfile`, we copied `package*.json` and ran `npm install` **before** copying the rest of the source code (`COPY . .`).
- As a result, changing application source code does not invalidate the `npm install` layer cache, speeding up subsequent container builds from minutes to seconds.

---

## 4. Docker Volumes & Data Persistence (2 Marks)

### Q10: Why are Docker containers ephemeral, and why are Docker Volumes necessary?
- **Answer:** By default, all data written inside a container lives in its top writeable layer. When the container is deleted (`docker rm` or `docker compose down`), that writeable layer is permanently destroyed.
- **Docker Volumes:** Volumes are stored on the host filesystem outside the container lifecycle (typically `/var/lib/docker/volumes/<volume-name>/_data`). They decouple state from compute.

### Q11: What is the difference between a Named Volume and a Bind Mount?
- **Named Volume (`mongo_data:/data/db`):** Fully managed by Docker engine on the host system. Platform-independent, isolated, easier to back up and restore, and optimal for databases like MongoDB.
- **Bind Mount (`./local_folder:/container_folder`):** Maps an arbitrary, exact directory on the host to the container. Depends on host file directory structure and host file permissions.

### Q12: How did you demonstrate data persistence in your lab?
- **Proof Procedure:**
  1. Ran the application and added a task record via the UI/API.
  2. Ran `docker compose down` (which completely terminated and deleted all containers).
  3. Inspected `docker volume ls` to verify `mern_mongo_data` remained intact.
  4. Ran `docker compose up -d` to create brand new containers.
  5. Refreshed the page and ran `curl http://localhost/api/items` — the previously inserted records remained completely intact!

---

## 5. Docker Compose & Multi-Container Communication (3 Marks)

### Q13: What is Docker Compose and what problem does it solve?
- **Answer:** Docker Compose is an orchestration tool for defining and running multi-container Docker applications using a single declarative YAML file (`docker-compose.yml`). Instead of running multiple lengthy `docker run` commands with manual port mappings, volumes, and network links, a single command (`docker compose up -d`) builds, networks, and launches the entire stack.

### Q14: How do containers communicate with each other in Docker Compose?
- **Answer:** Docker Compose automatically creates a user-defined bridge network (`mern_app_network`). Inside this network, Docker runs an internal DNS resolver. Containers communicate using their **service names** as hostnames.
- Example: The Node.js backend connects to MongoDB using `mongodb://database:27017/devops_mid_db`, where `database` is resolved by Docker's embedded DNS to the private IP address of the MongoDB container.

### Q15: What is the purpose of `depends_on` in `docker-compose.yml`?
- **Answer:** `depends_on` controls startup ordering. In our stack:
  - `backend` specifies `depends_on: [database]`, ensuring MongoDB starts before Node.js attempts to connect.
  - `frontend` specifies `depends_on: [backend]`, ensuring the API is initialized before Nginx reverse-proxies requests.

---

## 6. Selenium Testing & Test Execution (2 Marks)

### Q16: What is Selenium WebDriver and how does it automate browser testing?
- **Answer:** Selenium WebDriver is an automated testing framework that directly drives the browser natively, simulating real human interactions (clicks, keyboard input, page navigation, and DOM inspection). It speaks the W3C WebDriver protocol to browser drivers (like `chromedriver`).

### Q17: What is the difference between Implicit Wait and Explicit Wait in Selenium?
- **Implicit Wait (`driver.implicitly_wait(time)`):** Tells the WebDriver to poll the DOM for a global specified duration when trying to find any element before throwing a `NoSuchElementException`.
- **Explicit Wait (`WebDriverWait(driver, timeout).until(condition)`):** Pauses execution until a specific condition evaluates to true (e.g. `EC.presence_of_element_located` or `EC.visibility_of_element_located`).
- **Why Explicit Wait is superior:** It prevents flaky tests in asynchronous Single Page Applications (React) where elements render dynamically after API calls complete.

### Q18: What did your Selenium test verify in this examination?
- **Test Workflow:**
  1. Navigated to the Application URL (ALB or EC2 IP).
  2. Verified page title contains `"DevOps"` and validated the header element (`id="page-header"`).
  3. Located the input field (`id="task-title-input"`), entered automated test text, and clicked the Submit button (`id="submit-btn"`).
  4. Executed an explicit wait for the newly created element to appear in the DOM.
  5. Asserted element presence and captured a full-page verification screenshot (`selenium_test_evidence.png`).

