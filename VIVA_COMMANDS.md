# Viva Command Sheet: Every Command, What It Does, What You Should See

Run every command from the project folder:
```bash
cd ~/.gemini/antigravity/scratch/devops-mern-project
```
Port reference: **Docker Compose app → http://localhost** · **Kubernetes app → http://localhost:8080** · Compose backend direct → http://localhost:5001

For the theory behind each command, see [FINAL_TERM_GUIDE.md](./FINAL_TERM_GUIDE.md).

---

## 0. Pre-flight (run 10 minutes before the viva)

| Command | Purpose | Expected |
|---|---|---|
| `docker version` | Docker client and engine are running | Client + Server versions shown |
| `docker compose version` | Compose plugin installed | `Docker Compose version v…` |
| `kubectl config use-context docker-desktop` | Point kubectl at the Docker Desktop cluster | `Switched to context "docker-desktop"` |
| `kubectl get nodes` | Cluster is up | `desktop-control-plane   Ready` |
| `docker compose ps` | Compose stack running | 3 containers `Up`, backend `(healthy)` |
| `kubectl get pods` | Kubernetes stack running | 4 pods `Running` (mongo, 2× backend, frontend) |

If something is down:
```bash
docker compose up -d                 # start the Compose stack
kubectl apply -f k8s/                # start/repair the Kubernetes stack
```

---

## 1. Section A: Docker images and containers

| Command | Purpose |
|---|---|
| `cat backend/Dockerfile` | Show a Dockerfile (be ready to explain each line) |
| `cat frontend/Dockerfile` | Show the **multi-stage** build |
| `cat database/Dockerfile` | Show the database Dockerfile (`FROM mongo:latest`, `EXPOSE 27017`) |
| `docker build -t mern-backend:demo ./backend` | Build an image from a Dockerfile. `-t` = name:tag, `./backend` = build context |
| `docker images` | List local images (name, tag, ID, size) |
| `docker image history mern-backend:latest` | Show the **layers** of an image (one per Dockerfile instruction) |
| `docker run -d --name demo -p 5002:5000 mern-backend:demo` | Run a container. `-d` = background, `-p HOST:CONTAINER` = publish a port |
| `docker ps` | Running containers |
| `docker ps -a` | All containers, including stopped ones |
| `docker logs demo` | Container output. The Mongo error is expected: it's not on the Compose network |
| `docker stop demo && docker rm demo` | Stop and delete the test container |
| `docker rmi mern-backend:demo` | Delete the test image |
| `docker inspect mern-backend-api` | Full JSON details: IP, mounts, env, health |
| `docker stats --no-stream` | CPU / memory use of each container |
| `docker exec -it mern-backend-api sh` | Open a shell **inside** a running container (`exit` to leave) |

---

## 2. Section A: Docker Compose

| Command | Purpose | Expected |
|---|---|---|
| `docker compose up -d --build` | Build all 3 images and start all 3 services in the background | `Container mern-… Started` ×3 |
| `docker compose ps` | Status of the services | 3 × `Up`, backend `(healthy)` |
| `docker compose logs backend` | Logs of one service | `✅ Connected to MongoDB successfully!` |
| `docker compose logs -f` | Follow all logs live (Ctrl+C to stop) | Live output |
| `docker compose config` | Show the final resolved compose file (validates the YAML) | Full YAML printed |
| `docker compose restart backend` | Restart one service | `Restarted` |
| `docker compose stop` / `docker compose start` | Stop / start without deleting containers | |
| `docker compose down` | Delete containers + network. **Keeps the volume** | `Removed` lines |
| `docker compose down --remove-orphans` | Same, plus removes containers of services that no longer exist in the file | |
| ⚠️ `docker compose down -v` | Also **deletes the volume = all data**. Don't run it in the demo | |
| `curl http://localhost/api/health` | Test the full path: nginx → backend → Mongo | `"status":"UP" … "database":"CONNECTED"` |
| `curl http://localhost/api/items` | List tasks through the proxy | JSON array |
| `curl http://localhost:5001/api/health` | Hit the backend directly (bypassing nginx) | Same JSON |
| `open http://localhost` | Open the app in the browser | Task app with green badges |

---

## 3. Section A: Network (container-to-container communication)

| Command | Purpose | Expected |
|---|---|---|
| `docker network ls` | List networks | `mern_app_network   bridge` |
| `docker network inspect mern_app_network` | Show which containers are on the network and their IPs | 3 containers with 172.x IPs |
| `docker exec mern-backend-api ping -c2 mongodb` | Prove **DNS by service name** works | `PING mongodb (172.19.0.x)` replies |
| `docker exec mern-frontend-web ping -c2 backend` | Frontend can reach the backend by name | Replies |
| `docker exec mern-backend-api printenv MONGO_URI` | Show the backend's DB address uses the service name | `mongodb://mongodb:27017/devops_mid_db` |

---

## 4. Section A: Named volume and persistence

| Command | Purpose | Expected |
|---|---|---|
| `docker volume ls` | List volumes | `mern_final_mongo_data` |
| `docker volume inspect mern_final_mongo_data` | Where it lives on the host and when it was created | `Mountpoint: /var/lib/docker/volumes/…` |
| `docker exec mern-mongo-db mongosh devops_mid_db --quiet --eval 'db.items.find()'` | Look at the data **directly in MongoDB** | Your task documents |
| `bash scripts/demo-volume-persistence.sh` | **Automatic proof**: insert → `compose down` → volume still exists → `compose up` → data still there | `🎉 SUCCESS: DATA PERSISTENCE PROVEN!` |

**Manual persistence demo** (if asked to show it step by step):
```bash
curl -X POST http://localhost/api/items -H "Content-Type: application/json" -d '{"title":"Viva persistence test"}'
docker compose down                     # containers destroyed
docker ps -a | grep mern                # nothing left
docker volume ls | grep mern_final      # volume still exists
docker compose up -d                    # brand-new containers
sleep 8
curl http://localhost/api/items         # "Viva persistence test" is still there
```

---

## 5. Section B: CI/CD (GitHub Actions)

| Command | Purpose | Expected |
|---|---|---|
| `cat .github/workflows/ci-cd.yml` | Show the pipeline definition | 4 jobs: build, test, docker, deploy |
| `gh run list --limit 5` | Recent pipeline runs | ✓ `completed success` |
| `gh run view` | Pick a run, then see its jobs and steps | 4 green jobs |
| `gh run view --log --job <job-id>` | Full log of one job | |
| `gh run watch` | Watch a running pipeline live | |
| `gh secret list` | Show which secrets exist (values are never shown) | `DOCKERHUB_USERNAME`, `DOCKERHUB_TOKEN` |
| `gh run rerun <run-id>` | Re-run a pipeline | |
| `open https://github.com/HuzaifaSiddqui/devops-mern-project/actions` | Show the pipeline in the browser | |

**Live CI/CD demo: trigger the pipeline with a small change:**
```bash
echo "<!-- viva demo $(date) -->" >> README.md
git add README.md
git commit -m "Viva demo: trigger CI/CD"
git push origin main
gh run watch                            # watch build → test → docker → deploy
```

**Docker Hub (where CI pushes the images):**
| Command | Purpose |
|---|---|
| `docker pull muhammadhuzaifa394/mern-backend:latest` | Prove the image is public on Docker Hub |
| `open https://hub.docker.com/r/muhammadhuzaifa394/mern-backend/tags` | Show the `latest` + commit-SHA tags pushed by CI |
| `docker build -t muhammadhuzaifa394/mern-backend:latest ./backend && docker push muhammadhuzaifa394/mern-backend:latest` | Manual build and push (what CI does) |

---

## 6. Section C: Kubernetes

### 6.1 Cluster information
| Command | Purpose | Expected |
|---|---|---|
| `kubectl cluster-info` | Address of the API server | `Kubernetes control plane is running at https://127.0.0.1:…` |
| `kubectl get nodes -o wide` | Nodes in the cluster | 1 node, `Ready`, `control-plane`, v1.36.1 |
| `kubectl config current-context` | Which cluster kubectl talks to | `docker-desktop` |
| `kubectl api-resources \| head -20` | Object types Kubernetes knows | pods, services, deployments… |

### 6.2 Deploy
| Command | Purpose | Expected |
|---|---|---|
| `kubectl apply -f k8s/` | Create/update everything in the 3 manifests (declarative) | 7 lines: `created` or `unchanged` |
| `kubectl rollout status deployment/backend` | Wait until the deployment is ready | `successfully rolled out` |

### 6.3 Inspect (**most likely to be asked**)
| Command | Purpose | Expected |
|---|---|---|
| `kubectl get pods` | List pods | 4 × `Running`, `1/1` ready |
| `kubectl get pods -o wide` | Plus pod IPs and node | IPs like `10.244.0.x` |
| `kubectl get svc` | List Services | `backend` ClusterIP 5000, `frontend` LoadBalancer 8080, `mongo-service` ClusterIP 27017 |
| `kubectl get deployments` | Deployments and their replicas | `backend 2/2`, `frontend 1/1`, `mongo 1/1` |
| `kubectl get replicasets` | ReplicaSets created by the Deployments | |
| `kubectl get pvc` | Storage claim | `mongo-pvc   Bound   1Gi   RWO` |
| `kubectl get pv` | The actual volume created for the claim | `pvc-… 1Gi Bound default/mongo-pvc` |
| `kubectl get storageclass` | How volumes are created | `standard (default)` |
| `kubectl get all` | Pods, Services, Deployments, ReplicaSets at once | |
| `kubectl get pods --show-labels` | Labels used by selectors | `app=backend` … |
| `kubectl get endpointslices -l kubernetes.io/service-name=backend` | Pod IPs behind the backend Service | 2 IPs |
| `kubectl describe pod <pod-name>` | Full details + **Events** (pull, start, probe results). Best for debugging | |
| `kubectl describe svc frontend` | Service details: selector, ports, endpoints | |
| `kubectl get events --sort-by=.lastTimestamp` | Cluster event history | |

Tip: press **Tab** for completion, or copy pod names from `kubectl get pods`.

### 6.4 Logs and running commands inside pods
| Command | Purpose | Expected |
|---|---|---|
| `kubectl logs deploy/backend` | Logs of a backend pod | `✅ Connected to MongoDB successfully!` |
| `kubectl logs -f -l app=backend` | Follow logs of **all** backend pods | |
| `kubectl exec deploy/backend -- printenv MONGO_URI` | Show the env var set in the manifest | `mongodb://mongo-service:27017/devops_mid_db` |
| `kubectl exec deploy/frontend -- wget -qO- http://backend:5000/api/health` | Prove **Service DNS** works inside the cluster | Health JSON |
| `kubectl exec deploy/frontend -- nslookup backend` | Show `backend` resolves to the Service's ClusterIP | `Address: 10.96.x.x` (exit code 1 at the end is normal: no IPv6 record) |
| `kubectl exec deploy/mongo -- mongosh devops_mid_db --quiet --eval 'db.items.find()'` | Query MongoDB inside the cluster | Task documents |
| `kubectl exec -it deploy/backend -- sh` | Shell inside a pod (`exit` to leave) | |

### 6.5 Access the app
| Command | Purpose |
|---|---|
| `open http://localhost:8080` | App through the LoadBalancer Service |
| `curl http://localhost:8080/api/health` | API through Kubernetes |
| `kubectl port-forward svc/frontend 9090:8080` | Backup access method if the LoadBalancer is stuck: then open http://localhost:9090 (Ctrl+C to stop) |

### 6.6 Demo: load balancing across replicas
```bash
for i in $(seq 20); do curl -s localhost:8080/api/health | grep -o 'backend-[a-z0-9-]*'; done | sort | uniq -c
```
**Expected:** two different pod names with counts (e.g. 8 and 12). The Service spreads requests across both replicas at random. In the browser, refresh and watch **Responding Host** change.

### 6.7 Demo: scaling
```bash
kubectl scale deployment backend --replicas=3     # scale up
kubectl get pods -l app=backend                   # 3 pods now
# re-run the 6.6 loop → 3 pod names appear
kubectl scale deployment backend --replicas=2     # back to normal
```

### 6.8 Demo: self-healing
```bash
kubectl get pods -l app=backend                   # note a pod name
kubectl delete pod <backend-pod-name>             # kill it
kubectl get pods -l app=backend                   # a NEW pod (new name) is already being created
```
**Explain:** desired = 2, actual = 1, so the ReplicaSet creates a replacement. The app stays up because the other replica keeps serving.

### 6.9 Demo: database persistence in Kubernetes (PVC)
```bash
curl -X POST localhost:8080/api/items -H "Content-Type: application/json" -d '{"title":"K8s PVC test"}'
kubectl delete pod -l app=mongo                   # destroy the database pod
kubectl rollout status deployment/mongo           # new Mongo pod starts
sleep 8
curl localhost:8080/api/items                     # "K8s PVC test" is still there
```
**Explain:** the data lives on the PersistentVolume, not inside the pod. The new pod mounts the same `mongo-pvc`.

### 6.10 Demo: rolling update and rollback
```bash
kubectl rollout restart deployment/backend        # rolling restart: new pods replace old one by one
kubectl rollout status deployment/backend
kubectl rollout history deployment/backend        # revisions 1, 2
kubectl rollout undo deployment/backend           # roll back to the previous revision
kubectl apply -f k8s/                             # re-sync with the manifests afterwards
```
`rollout undo` prints a warning ("previously managed with 'kubectl apply'…"). This is normal: it only means the YAML files are the source of truth, so we re-apply them afterwards. After an undo, the history shows revisions 2 and 3, because the rolled-back version gets a new number.
**Explain:** a rolling update means zero downtime, because old pods are only removed when new ones are ready (readiness probe).

### 6.11 Clean up / reset
| Command | Purpose |
|---|---|
| `kubectl delete -f k8s/` | Delete everything the manifests created (**including the PVC = Kubernetes data**) |
| `kubectl apply -f k8s/` | Recreate everything |

---

## 7. Section D: Selenium tests

| Command | Purpose | Expected |
|---|---|---|
| `python3 -m pip install --user -r tests/requirements.txt` | Install Selenium (one-time) | |
| `python3 -W ignore tests/test_app.py` | Run the 4 tests against Docker Compose (`http://localhost`) | 4 × `[PASS]`, `RESULT: 4 passed, 0 failed` |
| `BASE_URL=http://localhost:8080 python3 -W ignore tests/test_app.py` | Same tests against **Kubernetes** | 4 × `[PASS]` |
| `HEADLESS=0 python3 -W ignore tests/test_app.py` | Show the Chrome window while the tests run (good for a live demo) | Browser opens and types by itself |
| `echo $?` (right after a run) | Exit code: 0 = all passed, 1 = something failed (how CI knows) | `0` |
| `cat tests/test_app.py` | Show the test code | |

`-W ignore` only hides a harmless warning about macOS's old SSL library.

---

## 8. Troubleshooting (if something breaks during the viva)

| Problem | Command(s) | Usual cause |
|---|---|---|
| Pod `Pending` | `kubectl describe pod <name>` → Events | PVC not bound / not enough resources |
| Pod `ImagePullBackOff` | `kubectl describe pod <name>` | Wrong image name or Docker Hub unreachable |
| Pod `CrashLoopBackOff` | `kubectl logs <name> --previous` | App crashes on start |
| Health shows `DISCONNECTED` | `kubectl logs deploy/backend` | Mongo still starting. Wait about 10 s (the backend retries every 5 s) |
| `localhost:8080` not responding | `kubectl get svc frontend`; then `kubectl port-forward svc/frontend 9090:8080` | LoadBalancer not ready |
| Compose: "container name already in use" | `docker compose down --remove-orphans` then `docker compose up -d` | Old containers left behind |
| Port 80 busy | `lsof -i :80` | Another program using the port |
| Backend `(unhealthy)` | `docker inspect mern-backend-api --format '{{json .State.Health}}'` | Healthcheck failing; read the output |
| `ModuleNotFoundError: selenium` | `python3 -m pip install --user -r tests/requirements.txt` | Selenium not installed for this Python |
| Docker pull/push `401 Unauthorized` | `docker login -u muhammadhuzaifa394` (paste your access token as the password) | Expired Docker Hub login |

---

## 9. A complete 5-minute live demo, in order

```bash
# 1. Containers (Section A)
docker compose ps
docker volume ls | grep mern_final
docker network inspect mern_app_network --format '{{range .Containers}}{{.Name}} {{.IPv4Address}}{{"\n"}}{{end}}'
curl http://localhost/api/health

# 2. CI/CD (Section B)
gh run list --limit 3
open https://github.com/HuzaifaSiddqui/devops-mern-project/actions

# 3. Kubernetes (Section C)
kubectl get nodes
kubectl get pods -o wide
kubectl get svc
kubectl get pvc
open http://localhost:8080
for i in $(seq 10); do curl -s localhost:8080/api/health | grep -o 'backend-[a-z0-9-]*'; done | sort | uniq -c
kubectl delete $(kubectl get pods -l app=backend -o name | head -1)   # self-healing (-o name already gives pod/<name>)
kubectl get pods -l app=backend

# 4. Selenium (Section D)
python3 -W ignore tests/test_app.py
BASE_URL=http://localhost:8080 python3 -W ignore tests/test_app.py
```
