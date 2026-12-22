# Final-Term Guide: How Everything Works (From Scratch)

**Course:** DevOps for Cloud Computing (CSC418) · **Reg No:** SP23-BSE-122

This guide explains the whole project, starting from basic ideas. Read it top to bottom once, then use [VIVA_COMMANDS.md](./VIVA_COMMANDS.md) to practise the live demo.

---

## Contents
1. [The application](#1-the-application)
2. [Containers and Docker](#2-containers-and-docker)
3. [Section A: The three Dockerfiles](#3-section-a-the-three-dockerfiles)
4. [Section A: Docker Compose, networks and volumes](#4-section-a-docker-compose-networks-and-volumes)
5. [Section B: CI/CD with GitHub Actions](#5-section-b-cicd-with-github-actions)
6. [Kubernetes from scratch](#6-kubernetes-from-scratch)
7. [Section C: Our Kubernetes manifests, line by line](#7-section-c-our-kubernetes-manifests-line-by-line)
8. [How one request travels through Kubernetes](#8-how-one-request-travels-through-kubernetes)
9. [Section D: Selenium testing](#9-section-d-selenium-testing)
10. [Docker vs Compose vs Kubernetes](#10-docker-vs-compose-vs-kubernetes)
11. [Problems we hit and how we solved them](#11-problems-we-hit-and-how-we-solved-them)
12. [Likely viva questions with answers](#12-likely-viva-questions-with-answers)

---

## 1. The application

A simple **task manager** built with the **MERN** stack:

| Letter | Technology | Role in this project |
|---|---|---|
| **M** | MongoDB | Database. Stores the tasks in the `items` collection of the `devops_mid_db` database. |
| **E** | Express.js | Web framework for the backend REST API (`backend/server.js`). |
| **R** | React | Frontend user interface (`frontend/src/App.jsx`), built with Vite. |
| **N** | Node.js | Runs the backend JavaScript. |

### Three tiers

```
 ┌──────────────┐      ┌──────────────┐      ┌──────────────┐
 │   FRONTEND   │ ───► │   BACKEND    │ ───► │   DATABASE   │
 │ React + Nginx│ /api │ Node/Express │      │   MongoDB    │
 │   port 80    │      │  port 5000   │      │  port 27017  │
 └──────────────┘      └──────────────┘      └──────────────┘
  Presentation tier     Application tier       Data tier
```

### Backend API routes (`backend/server.js`)

| Method | Route | What it does |
|---|---|---|
| GET | `/api/health` | Returns `status`, `database` (CONNECTED / CONNECTING / DISCONNECTED), `serverHostname`, uptime. Used by health checks and the UI badges. |
| GET | `/api/info` | Returns system info (hostname, Node version, memory). |
| GET | `/api/items` | Lists all tasks, newest first. |
| POST | `/api/items` | Creates a task. `title` is required, otherwise 400. |
| DELETE | `/api/items/:id` | Deletes a task, 404 if not found. |

### Frontend (`frontend/src/App.jsx`)
- A **diagnostics bar** showing Backend Status, Database status and **Responding Host** (which server answered).
- A **form** to create a task (title + description).
- A **list** of saved tasks, each with a Delete button.

### Nginx's double job
In production the React code is compiled into plain HTML/JS/CSS files. **Nginx** (a web server) does two jobs (`frontend/nginx.conf`):
1. Serves those static files for every normal URL.
2. Acts as a **reverse proxy**: any URL starting with `/api/` is forwarded to `http://backend:5000/api/`.

Because of this, the browser only ever talks to **one address**. It never needs to know where the backend is, and there are no CORS problems.

---

## 2. Containers and Docker

### The problem
"It works on my machine." An app depends on a specific Node version, libraries, OS packages and config. Moving it to another computer often breaks it.

### The solution: containers
A **container** packages the app **together with everything it needs** (runtime, libraries, config) into one isolated unit that runs the same everywhere.

| | Virtual Machine | Container |
|---|---|---|
| Contains | A full guest operating system | Only the app and its dependencies |
| Size | GBs | MBs |
| Start time | Minutes | Seconds |
| Isolation | Hardware-level (hypervisor) | Process-level (shares the host's kernel) |

### Key Docker words

| Term | Meaning | Analogy |
|---|---|---|
| **Dockerfile** | A text recipe of instructions to build an image | Recipe |
| **Image** | A read-only template built from a Dockerfile | Cake mould / class |
| **Container** | A running instance of an image | The cake / object |
| **Registry** | A server that stores images (Docker Hub) | App store |
| **Layer** | Each Dockerfile instruction creates a cached layer | Pages of a book |
| **Tag** | A version label, e.g. `mern-backend:latest` | Version number |

### Layer caching (why we copy package.json first)
Docker caches each layer. If a layer's inputs have not changed, Docker reuses it. We copy `package.json` and run `npm install` **before** copying the source code. Editing `server.js` then does not re-download all the npm packages: only the final `COPY . .` layer is rebuilt.

---

## 3. Section A: The three Dockerfiles

### 3.1 `database/Dockerfile`
```dockerfile
FROM mongo:latest                        # official MongoDB image (currently MongoDB 9.0.9)
ENV MONGO_INITDB_DATABASE=devops_mid_db  # default database name
VOLUME ["/data/db"]                      # Mongo stores its files here: mark it as a volume
EXPOSE 27017                             # document Mongo's port
```
- `EXPOSE` only **documents** the port. It does not publish it to the host. Publishing is done with `ports:` in Compose.
- We do **not** publish 27017 to the host. Only the backend needs Mongo, and it reaches it over the private Docker network. This is more secure, because Mongo has no password here.

### 3.2 `backend/Dockerfile`
```dockerfile
FROM node:20-alpine                # small Linux (Alpine) with Node.js 20
WORKDIR /usr/src/app               # all following commands run in this folder
COPY package*.json ./              # copy dependency list first (layer caching)
RUN npm install --only=production  # install only runtime dependencies
COPY . .                           # copy the source code
EXPOSE 5000
ENV NODE_ENV=production
HEALTHCHECK --interval=30s --timeout=5s --start-period=5s --retries=3 \
  CMD wget --no-verbose --tries=1 --spider http://127.0.0.1:5000/api/health || exit 1
CMD ["npm", "start"]               # command run when the container starts
```
- **HEALTHCHECK**: Docker calls `/api/health` every 30 s. `docker ps` then shows `(healthy)` or `(unhealthy)`.
- We use `127.0.0.1` instead of `localhost` on purpose. Inside Alpine, `localhost` resolved to the IPv6 address `::1`, but the server listens on IPv4 only, so the check always failed. (See section 11.)

### 3.3 `frontend/Dockerfile`: a multi-stage build
```dockerfile
# Stage 1: build
FROM node:20-alpine AS build
WORKDIR /app
COPY package*.json ./
RUN npm install                    # needs dev dependencies (Vite) to build
COPY . .
RUN npm run build                  # creates static files in /app/dist

# Stage 2: serve
FROM nginx:alpine
COPY nginx.conf /etc/nginx/conf.d/default.conf
COPY --from=build /app/dist /usr/share/nginx/html   # take ONLY the built files
EXPOSE 80
CMD ["nginx", "-g", "daemon off;"] # run nginx in the foreground (keeps container alive)
```
**Why multi-stage?** Building React needs Node.js and hundreds of MB of `node_modules`. Serving it only needs the small output files. The final image contains just Nginx plus the built files, so it's much smaller and has fewer security risks. Everything from stage 1 is thrown away.

### 3.4 `.dockerignore`
Works like `.gitignore` for the build. It stops `node_modules`, `.git` and `.env` from being copied into the image. That makes builds faster and keeps secrets out.

---

## 4. Section A: Docker Compose, networks and volumes

### What Compose is
Running three containers by hand means three long `docker run` commands plus creating a network and a volume. **Docker Compose** describes everything in one YAML file (`docker-compose.yml`) and starts it with a single command: `docker compose up -d --build`.

### Our file, explained
```yaml
services:
  mongodb:                       # service name = DNS name on the network
    build: ./database            # build from database/Dockerfile
    image: mern-database:latest
    container_name: mern-mongo-db
    restart: always              # restart automatically if it crashes or Docker restarts
    volumes:
      - mongo_data:/data/db      # named volume → Mongo's data folder
    networks: [mern-network]

  backend:
    build: ./backend
    ports: ["5001:5000"]         # HOST:CONTAINER. 5001 because macOS uses 5000 for AirPlay
    environment:
      - MONGO_URI=mongodb://mongodb:27017/devops_mid_db   # "mongodb" = the service name above
    depends_on: [mongodb]        # start mongodb before backend
    networks: [mern-network]

  frontend:
    build: ./frontend
    ports: ["80:80"]             # app available at http://localhost
    depends_on: [backend]
    networks: [mern-network]

volumes:
  mongo_data:
    name: mern_final_mongo_data  # real name of the volume on the host

networks:
  mern-network:
    name: mern_app_network
    driver: bridge
```

### Networks: how containers find each other
- A **user-defined bridge network** (`mern_app_network`) is a private virtual network on the host.
- Docker runs a built-in **DNS server** for it: every service name becomes a hostname. The backend connects to `mongodb:27017`, and nginx forwards to `backend:5000`, without any IP addresses.
- Containers' IPs can change on every restart. Names do not.
- Proof: `docker exec mern-backend-api ping -c1 mongodb` resolves to an IP like `172.19.0.2`.

### Ports: inside vs outside
```
 Your Mac (host)                     Docker network (private)
 ───────────────                     ────────────────────────
 localhost:80    ─────────────────►  frontend:80
 localhost:5001  ─────────────────►  backend:5000
 (nothing)                           mongodb:27017   ← only reachable inside the network
```

### Volumes: data persistence
- A container's own filesystem is **temporary**. Delete the container and its data is gone.
- A **named volume** is storage managed by Docker that lives **outside** the container's lifecycle. We mount it at `/data/db`, where Mongo writes its files.
- `docker compose down` removes containers and the network but **keeps volumes**. `docker compose up` creates new containers that attach to the same volume, so the data is still there.
- `docker compose down -v` **does** delete volumes. Never run it during the demo unless you want to wipe the data.
- Proof script: `bash scripts/demo-volume-persistence.sh` (insert, destroy, recreate, data still there).

| Storage type | Managed by | Example | Typical use |
|---|---|---|---|
| Named volume | Docker | `mongo_data:/data/db` | Databases (what we use) |
| Bind mount | You (a host folder) | `./src:/app/src` | Live code editing in development |
| tmpfs | Memory | `tmpfs: /tmp` | Temporary secrets/cache |

---

## 5. Section B: CI/CD with GitHub Actions

### Concepts
- **CI (Continuous Integration):** every push is automatically **built and tested**, so broken code is caught immediately.
- **CD (Continuous Delivery/Deployment):** after tests pass, the app is automatically **packaged and deployed**.
- **GitHub Actions:** GitHub's built-in automation. A **workflow** (YAML in `.github/workflows/`) is made of **jobs**, and jobs are made of **steps**. Each job runs on a fresh virtual machine called a **runner** (`ubuntu-latest`).
- **Secrets:** passwords and tokens are stored encrypted in the repo settings and used as `${{ secrets.NAME }}`. They are never written in the code, and GitHub hides them in the logs.

### Our pipeline: `.github/workflows/ci-cd.yml`

**Triggers:** every `push` to `main` and every `pull_request` to `main`.

```
 push / PR to main
        │
        ▼
 ┌────────────┐   ┌────────────┐   ┌──────────────┐   ┌──────────────┐
 │ 1. build   │──►│ 2. test    │──►│ 3. docker    │──►│ 4. deploy    │
 │ Node 20    │   │ Compose up │   │ push images  │   │ Kind cluster │
 │ npm build  │   │ Selenium   │   │ to DockerHub │   │ kubectl apply│
 └────────────┘   └────────────┘   └──────────────┘   └──────────────┘
                                    (push only, not PRs)
```
`needs:` links the jobs, so each one runs only if the previous one succeeded. A failing test therefore **blocks** the image push and the deployment.

| Job | Steps | Purpose |
|---|---|---|
| **build** | `actions/checkout` → `actions/setup-node` (Node 20) → backend: `npm install --omit=dev` + `node --check server.js` (syntax check) → frontend: `npm install` + `npm run build` | Proves both tiers compile |
| **test** | `docker compose up -d --build` → wait until `/api/health` says CONNECTED → set up Python 3.12 → `pip install selenium` → `python tests/test_app.py` → on failure, upload screenshots → `docker compose down` | Runs the **real 3-tier app** and tests it end to end in a headless Chrome |
| **docker** | `docker/login-action` with `DOCKERHUB_USERNAME` / `DOCKERHUB_TOKEN` → `docker/build-push-action` for backend and frontend | Publishes images tagged `latest` **and** the commit SHA (e.g. `mern-backend:6fe3fe8…`) |
| **deploy** | `helm/kind-action` creates a temporary Kubernetes cluster → `sed` puts the username into the manifests → `kubectl apply -f k8s/` → `kubectl rollout status` for all 3 deployments → `kubectl get pods`, `get svc` → `curl /api/health` through a port-forward | Proves the Kubernetes manifests really deploy and work with the pushed images |

**Why does the docker job skip pull requests?** A pull request is proposed code that hasn't been merged yet. We test it, but we don't publish images from it. GitHub also doesn't give secrets to pull requests from forks.

**Why two tags?** `latest` always points to the newest build, which is what the manifests use. The SHA tag is a permanent record of exactly which commit produced the image, which helps with rollback.

**Why Kind in CI instead of my laptop?** GitHub's runner cannot reach the Kubernetes cluster on your Mac. **Kind** (Kubernetes IN Docker) creates a real throwaway cluster inside the runner. That proves the manifests are valid and the app starts, every time.

---

## 6. Kubernetes from scratch

### 6.1 Why Kubernetes?
Docker Compose runs containers on **one machine**. In production you need:
- **Many machines**, in case one dies
- **Many copies** of a service to handle traffic
- **Self-healing**: crashed containers restart automatically
- **Load balancing** between the copies
- **Rolling updates** with zero downtime, and rollback
- **Scaling** up and down with one command

**Kubernetes (K8s)** is a **container orchestrator** that does all of this. It was originally built at Google and is now open source (CNCF). "K8s" = K + 8 letters + s.

### 6.2 The most important idea: declarative, desired state
You don't tell Kubernetes *what to do* step by step (imperative). You write **what you want** in YAML (declarative), for example "I want 2 backend pods running". Kubernetes continuously compares **desired state** with **actual state** and fixes any difference. This is called the **reconciliation loop**.

> Delete a backend pod → actual = 1, desired = 2 → Kubernetes creates a new one within seconds.

### 6.3 Cluster architecture
```
┌───────────────────────────── CLUSTER ─────────────────────────────┐
│  CONTROL PLANE (the brain)                                         │
│   • kube-apiserver   ← every command (kubectl) goes through this   │
│   • etcd             ← database that stores the cluster state      │
│   • scheduler        ← decides which node runs each new pod        │
│   • controller-manager ← reconciliation loops (keeps replicas, …)  │
│                                                                    │
│  WORKER NODE(S) (the muscle)                                       │
│   • kubelet          ← agent that starts/stops containers          │
│   • kube-proxy       ← network rules for Services (load balancing) │
│   • container runtime (containerd) ← actually runs containers      │
│   • [pod] [pod] [pod] ...                                          │
└────────────────────────────────────────────────────────────────────┘
```
In **Docker Desktop**, our cluster has **one node** (`desktop-control-plane`), which is both control plane and worker. It runs in **kind mode**: the node is itself a Docker container. Check with `kubectl get nodes`.

**kubectl** is the command-line tool. It sends your requests to the API server.

### 6.4 Core objects (the vocabulary)

| Object | What it is | In our project |
|---|---|---|
| **Pod** | Smallest unit: one or more containers sharing a network IP and storage. Pods are **temporary**: they can die and be replaced with a new name and IP. | `backend-849bd497c6-5nz4k` |
| **ReplicaSet** | Keeps N identical pods running. Created automatically by a Deployment. | `backend-849bd497c6` |
| **Deployment** | Manages ReplicaSets: desired replica count, rolling updates, rollback. **You normally create Deployments, not pods.** | `mongo`, `backend`, `frontend` |
| **Service** | A **stable name + virtual IP** in front of a changing set of pods, with built-in load balancing. | `mongo-service`, `backend`, `frontend` |
| **EndpointSlice** | The live list of pod IPs behind a Service (managed automatically). | `10.244.0.5, 10.244.0.6` |
| **PersistentVolumeClaim (PVC)** | A pod's **request** for storage ("I need 1Gi"). | `mongo-pvc` |
| **PersistentVolume (PV)** | The actual storage that satisfies a PVC. | `pvc-8e37a01b-…` (auto-created) |
| **StorageClass** | Says *how* to create PVs automatically (dynamic provisioning). | `standard (default)` |
| **Namespace** | A folder to separate resources. | We use `default` |
| **Label / Selector** | Key-value tags (`app: backend`) and the queries that find them. This is how Deployments and Services find their pods. | `app: backend` |
| **Probe** | A health check run by the kubelet. | readiness/liveness on `/api/health` |

### 6.5 How the pieces connect
```
 Deployment "backend" (replicas: 2)
      │ creates and owns
      ▼
 ReplicaSet "backend-849bd497c6"
      │ creates and owns
      ▼
 Pod ...-5nz4k  (label app=backend)     Pod ...-mvxs6  (label app=backend)
      ▲                                       ▲
      └──────────── selected by ──────────────┘
                 Service "backend" (selector app=backend)
```

### 6.6 Service types

| Type | Reachable from | Use | Ours |
|---|---|---|---|
| **ClusterIP** (default) | Only inside the cluster | Internal services | `mongo-service`, `backend` |
| **NodePort** | `<node-IP>:30000–32767` | Simple external access | (we got an automatic NodePort `31460` as part of the LoadBalancer) |
| **LoadBalancer** | An external IP / load balancer | Public entry point | `frontend` → `localhost:8080` |

Only the frontend is exposed outside the cluster. The database and API are internal, so the attack surface is small.

### 6.7 Kubernetes DNS
Every Service gets a DNS name. Inside the cluster, `backend` resolves to the Service's ClusterIP (`10.96.208.159`), and `mongo-service` resolves to Mongo's ClusterIP. That's why `nginx.conf` (`proxy_pass http://backend:5000`) works **unchanged** in both Docker Compose and Kubernetes: we deliberately named the Kubernetes Service `backend`.

Full form: `backend.default.svc.cluster.local` (service.namespace.svc.cluster.local).

### 6.8 Probes

| Probe | Question it asks | If it fails |
|---|---|---|
| **readinessProbe** | "Can this pod receive traffic yet?" | Pod is **removed from the Service's endpoints** (no traffic), but not restarted |
| **livenessProbe** | "Is this pod still alive?" | kubelet **restarts** the container |

### 6.9 Storage flow
```
 Pod "mongo"  ──mounts──►  PVC "mongo-pvc" (wants 1Gi, ReadWriteOnce)
                                │ bound to
                                ▼
                            PV "pvc-8e37…" (1Gi) ← created automatically by
                                │                   StorageClass "standard"
                                ▼                   (rancher.io/local-path)
                       folder on the node's disk
```
When the Mongo pod is deleted, the new pod mounts the **same PVC**, so the data survives. This is the Kubernetes equivalent of the Docker named volume.

---

## 7. Section C: Our Kubernetes manifests, line by line

All three files are in `k8s/`. `kubectl apply -f k8s/` sends all of them to the API server. A `---` line separates multiple objects in one file.

### 7.1 `k8s/mongo.yaml`: data tier
```yaml
apiVersion: v1
kind: PersistentVolumeClaim
metadata:
  name: mongo-pvc
spec:
  accessModes: [ReadWriteOnce]   # RWO: mounted read-write by one node at a time
  resources:
    requests:
      storage: 1Gi
---
apiVersion: apps/v1
kind: Deployment
metadata:
  name: mongo
spec:
  replicas: 1                    # a single database instance
  strategy:
    type: Recreate               # stop the old pod BEFORE starting the new one
  selector:
    matchLabels: {app: mongo}    # this Deployment manages pods labelled app=mongo
  template:                      # the pod blueprint
    metadata:
      labels: {app: mongo}
    spec:
      containers:
        - name: mongo
          image: mongo:latest
          ports: [{containerPort: 27017}]
          env:
            - {name: MONGO_INITDB_DATABASE, value: devops_mid_db}
          volumeMounts:
            - {name: mongo-storage, mountPath: /data/db}   # mount storage where Mongo writes
      volumes:
        - name: mongo-storage
          persistentVolumeClaim: {claimName: mongo-pvc}   # link to the PVC above
---
apiVersion: v1
kind: Service
metadata:
  name: mongo-service            # DNS name used in the backend's MONGO_URI
spec:
  type: ClusterIP                # internal only
  selector: {app: mongo}
  ports: [{port: 27017, targetPort: 27017}]
```
**Why `Recreate`?** The default `RollingUpdate` starts the new pod before stopping the old one. A ReadWriteOnce volume can't be shared, and two Mongo processes must never write the same files, so we stop the old pod first.

**Why only 1 Mongo replica?** Running several Mongo copies needs a MongoDB **replica set** and a **StatefulSet**, which is beyond this lab. The **stateless** backend is the tier we scale.

### 7.2 `k8s/backend.yaml`: application tier
```yaml
kind: Deployment
metadata: {name: backend}
spec:
  replicas: 2                                   # two copies → load balancing + high availability
  template:
    spec:
      containers:
        - name: backend
          image: muhammadhuzaifa394/mern-backend:latest   # pulled from Docker Hub
          imagePullPolicy: Always               # always fetch the newest "latest"
          env:
            - {name: MONGO_URI, value: "mongodb://mongo-service:27017/devops_mid_db"}
          readinessProbe:  {httpGet: {path: /api/health, port: 5000}, initialDelaySeconds: 5,  periodSeconds: 10}
          livenessProbe:   {httpGet: {path: /api/health, port: 5000}, initialDelaySeconds: 15, periodSeconds: 20}
---
kind: Service
metadata: {name: backend}       # MUST be "backend": nginx.conf proxies to http://backend:5000
spec:
  type: ClusterIP
  selector: {app: backend}
  ports: [{port: 5000, targetPort: 5000}]
```
Configuration comes from **environment variables**, so the same image works in Compose (`mongodb:27017`) and in Kubernetes (`mongo-service:27017`). This follows the "12-factor app" rule: keep config separate from code.

### 7.3 `k8s/frontend.yaml`: presentation tier
```yaml
kind: Deployment
metadata: {name: frontend}
spec:
  replicas: 1
  template:
    spec:
      containers:
        - name: frontend
          image: muhammadhuzaifa394/mern-frontend:latest
          readinessProbe: {httpGet: {path: /, port: 80}}
---
kind: Service
metadata: {name: frontend}
spec:
  type: LoadBalancer           # Docker Desktop maps this to localhost
  selector: {app: frontend}
  ports:
    - port: 8080               # outside port → http://localhost:8080
      targetPort: 80           # nginx's port inside the pod
```
We use **8080** rather than 80 so it doesn't clash with Docker Compose, which already uses port 80. Both stacks can run at the same time.

### 7.4 What `kubectl apply -f k8s/` does
1. kubectl reads the 3 files (7 objects) and sends them to the **API server**.
2. The API server stores them in **etcd**.
3. The **PVC** is bound: the StorageClass creates a PV.
4. **Deployment controllers** create ReplicaSets, which create Pods.
5. The **scheduler** assigns each pod to a node.
6. The **kubelet** on that node pulls the images from Docker Hub and starts the containers.
7. **Readiness probes** pass, so the pods are added to their Services' **EndpointSlices**.
8. **kube-proxy** programs the network rules, and the app is reachable at `localhost:8080`.

Running `apply` again is safe (**idempotent**): it only changes what is different.

---

## 8. How one request travels through Kubernetes

Opening `http://localhost:8080` and the page asking for `/api/health`:
```
Browser
  │ GET http://localhost:8080/api/health
  ▼
Service "frontend" (LoadBalancer :8080)       ← Docker Desktop forwards localhost:8080
  ▼
Pod frontend (nginx)  — location /api/ → proxy_pass http://backend:5000
  ▼
DNS: "backend" → 10.96.208.159 (Service ClusterIP)
  ▼
kube-proxy picks ONE ready pod for this connection (random)
  ├──► backend-…-5nz4k (10.244.0.5)
  └──► backend-…-mvxs6 (10.244.0.6)
          │ mongodb://mongo-service:27017
          ▼
       Service "mongo-service" → Pod mongo → PVC → disk
```

### Why "Responding Host" changes when you refresh
- The backend returns `os.hostname()`. In Kubernetes a pod's hostname **is its pod name**.
- Nginx opens a new connection for each request, and kube-proxy picks a backend pod **at random** for each new connection.
- Measured on our cluster: **20 requests → 8 to `5nz4k`, 12 to `mvxs6`**. The same pod can appear several times in a row. It's random, not strict turn-taking, and evens out to about 50/50 over many requests.
- Both pods use the **same** `mongo-service`, so you see the same tasks whichever pod answers.

**Compare with the mid-term AWS setup:** there the ALB balanced across EC2 *machines*, and each machine had its *own* MongoDB, so the data differed per machine. Here we scale the **stateless backend** and share **one** database. That is the correct pattern.

---

## 9. Section D: Selenium testing

### What Selenium is
Selenium **controls a real web browser from code**. It clicks, types and reads the page like a human would. This is **end-to-end (E2E) testing**: it tests the whole system (UI → nginx → API → database) at once.

- **WebDriver**: the API that talks to the browser. Selenium 4.6+ includes **Selenium Manager**, which downloads the matching `chromedriver` automatically.
- **Headless mode**: Chrome runs without a window (needed on CI servers). `HEADLESS=0` shows the window.
- **Locators**: how we find elements: `By.ID`, `By.CLASS_NAME`, `By.XPATH`, `By.TAG_NAME`.
- **Explicit waits**: `WebDriverWait(driver, 15).until(condition)` waits until the condition is true, up to 15 s. React loads data asynchronously, so `time.sleep()` would be flaky.

### Our tests: `tests/test_app.py`

| Test | What it does | Checks |
|---|---|---|
| **TC1** homepage loads | Opens `BASE_URL` | Title contains "DevOps"; header `#page-header` visible; diagnostics bar, input, submit button and counter visible |
| **TC2** add-task form | Reads the "Total: N" counter, types a unique title + description, clicks **Add Task** | New card with that title appears; counter = N+1; form is cleared |
| **TC3** backend API | Opens `/api/health` and `/api/items` through the frontend | `status = UP`, `database = CONNECTED`; the TC2 task is in the API data; UI badges show UP / CONNECTED |
| **TC4** delete button | Clicks **Delete** on the TC2 card | Card disappears from the page; task no longer returned by `/api/items` |

- **Unique title per run** (`Selenium Final-Term Task <timestamp>`): tests never collide with old data.
- **Self-cleaning**: TC4 deletes what TC2 created, so the database is left as it was.
- **Configurable target**: `BASE_URL` env var (default `http://localhost`). Use `http://localhost:8080` for Kubernetes.
- **Clear output**: `[PASS]` / `[FAIL]` per test plus a summary. Exit code 0 if all pass, 1 otherwise, so CI can detect failures. A failing test saves `failure_<test>.png`.

---

## 10. Docker vs Compose vs Kubernetes

| | Docker | Docker Compose | Kubernetes |
|---|---|---|---|
| Manages | One container | Several containers on **one host** | Many containers on **many hosts** |
| Config | CLI flags | `docker-compose.yml` | YAML manifests (`k8s/`) |
| Scaling | Manual | `--scale` (single host) | `kubectl scale`, autoscaling |
| Self-healing | `restart:` policy only | `restart:` policy only | Yes: reconciliation loop recreates pods |
| Load balancing | No | Basic DNS | Built-in Services |
| Rolling updates/rollback | No | No | Yes |
| Storage | Volumes | Named volumes | PV / PVC / StorageClass |
| Networking | Bridge networks | One project network | Cluster-wide network + DNS |
| Best for | Building/running one image | Local development, small apps | Production |

**Mapping between our Compose and Kubernetes setups:**

| Docker Compose | Kubernetes |
|---|---|
| `services.mongodb` | Deployment `mongo` + Service `mongo-service` |
| `services.backend` | Deployment `backend` (2 replicas) + Service `backend` |
| `services.frontend` + `ports: 80:80` | Deployment `frontend` + LoadBalancer Service `:8080` |
| named volume `mongo_data` | PVC `mongo-pvc` |
| bridge network + service-name DNS | cluster network + Service DNS |
| `restart: always` | Deployment reconciliation + liveness probe |
| `HEALTHCHECK` in Dockerfile | readiness/liveness probes |
| locally built images | images pulled from Docker Hub |

---

## 11. Problems we hit and how we solved them

These make good viva material because they show real troubleshooting.

1. **`mongo:latest` couldn't read the old data.** The mid-term volume was written by MongoDB 6.0. `mongo:latest` is now 9.0.9, which refused to start (`UPGRADE PROBLEM: invalid featureCompatibilityVersion`). MongoDB only upgrades one major version at a time. **Fix:** a new volume name (`mern_final_mongo_data`), with the old volume kept untouched. **Lesson:** pin versions (e.g. `mongo:9.0`) in real projects. `latest` can change under you.
2. **Container name conflict.** Renaming the service `database` → `mongodb` left the old container holding the name `mern-mongo-db`. **Fix:** `docker compose down --remove-orphans`.
3. **Backend always "unhealthy".** The healthcheck used `localhost`, which resolved to IPv6 `::1` in Alpine, but Express listens on IPv4 `0.0.0.0`. **Fix:** use `127.0.0.1`.
4. **macOS port 5000 conflict.** AirPlay Receiver uses port 5000, so the backend's host port is `5001`.
5. **Backend starts before Mongo in Kubernetes.** Health briefly shows DISCONNECTED. The backend has **retry logic** (`connectWithRetry`, every 5 s), so it connects as soon as Mongo is ready. In Kubernetes you design for this instead of relying on start order.

---

## 12. Likely viva questions with answers

**Docker**
- *Image vs container?* An image is a read-only template. A container is a running instance of it. Many containers can run from one image.
- *What does `EXPOSE` do?* It only documents the port. `-p` / `ports:` actually publishes it.
- *CMD vs RUN?* `RUN` executes at **build** time (e.g. `npm install`). `CMD` is the default command at **run** time.
- *Why Alpine?* A very small Linux base (~5 MB), so smaller images, faster pulls and fewer vulnerabilities.
- *Why a multi-stage build?* The final image contains only Nginx and the built files, not Node or `node_modules`.

**Compose / networking / volumes**
- *How does the backend find Mongo?* Docker's built-in DNS on the user-defined bridge network resolves the service name `mongodb`.
- *Is data lost on `docker compose down`?* No, volumes survive. Only `down -v` deletes them.
- *Why isn't Mongo's port published?* Only the backend needs it, over the private network. Publishing it would expose an unprotected database.

**CI/CD**
- *What triggers the pipeline?* A push or pull request to `main`.
- *Where are the Docker Hub credentials?* In GitHub encrypted **secrets**, never in code.
- *What if a test fails?* `needs:` stops the later jobs, so no image is pushed and nothing is deployed.
- *Continuous Delivery vs Deployment?* Delivery = always ready to deploy, with a manual approval. Deployment = goes live automatically.

**Kubernetes**
- *Pod vs container?* A pod wraps one or more containers that share an IP and storage. It's the smallest thing Kubernetes schedules.
- *Why use a Deployment instead of creating pods?* Deployments give self-healing, scaling, rolling updates and rollback.
- *How does a Service find its pods?* With a label **selector** (`app: backend`).
- *ClusterIP vs NodePort vs LoadBalancer?* Internal only / node port 30000–32767 / external load balancer.
- *What happens if I delete a pod?* The ReplicaSet sees 1 of 2 running and creates a replacement with a new name.
- *Is Mongo's data lost if its pod dies?* No. It's on a PersistentVolume via the PVC, and the new pod mounts the same volume. (Demonstrated in VIVA_COMMANDS.md.)
- *Readiness vs liveness?* Readiness failing means no traffic. Liveness failing means the container is restarted.
- *What is kube-proxy?* It runs on every node and sets the network rules that send Service traffic to pods.
- *What is etcd?* The key-value database where the cluster stores all its state.
- *Why is the backend 2 replicas but Mongo 1?* The backend is stateless, so it's safe to copy. A database needs special clustering (replica set / StatefulSet) to replicate safely.
- *What is `imagePullPolicy: Always`?* The kubelet re-checks Docker Hub on every pod start, so `latest` is always the newest build.

**Selenium**
- *Why explicit waits instead of sleep?* React loads data asynchronously. Waits continue as soon as the element is ready and only fail after the timeout, so they're faster and not flaky.
- *What is headless?* The browser runs without a window, which CI needs.
- *How does it get chromedriver?* Selenium Manager, built into Selenium 4.6+, downloads the matching version automatically.
