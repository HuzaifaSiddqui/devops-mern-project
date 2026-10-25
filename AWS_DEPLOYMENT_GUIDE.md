# AWS Load Balancer & Auto Scaling Group (ASG) Deployment Guide

This guide details how to fulfill **Task 1 (Section A)** and prepare for **Section B (Viva)** for the DevOps Cloud Computing Mid Exam.

---

## Architecture Overview
```text
               User / Browser / Selenium
                          │
                          ▼
            [ AWS Application Load Balancer (ALB) ]
             (DNS: my-load-balancer-xxx.amazonaws.com)
                          │
          ┌───────────────┴───────────────┐
          ▼                               ▼
 [ EC2 Instance 1 (AZ-1a) ]     [ EC2 Instance 2 (AZ-1b) ]
  ├── Docker Compose             ├── Docker Compose
  │   ├── Web App (Nginx + FE)   │   ├── Web App (Nginx + FE)
  │   ├── Backend (Node/Express) │   ├── Backend (Node/Express)
  │   └── Database (MongoDB)     │   └── Database (MongoDB)
  └── Docker Volume (mongo_data) └── Docker Volume (mongo_data)
          ▲                               ▲
          └────── Managed by ASG ─────────┘
              (Desired: 2, Min: 2, Max: 4)
```

---

## Method 1: Step-by-Step AWS Management Console Setup

### Step 1: Security Groups
1. Open the **EC2 Console** -> **Security Groups** -> **Create Security Group**.
2. **ALB Security Group (`alb-sg`)**:
   - Inbound Rule: **HTTP (Port 80)** -> Source: `0.0.0.0/0` (Anywhere IPv4).
3. **EC2 Instance Security Group (`ec2-app-sg`)**:
   - Inbound Rule 1: **HTTP (Port 80)** -> Source: Select `alb-sg` (Only allows traffic coming from the Load Balancer).
   - Inbound Rule 2: **SSH (Port 22)** -> Source: `My IP` (For administration).

---

### Step 2: Create Target Group
1. In EC2 Console, navigate to **Load Balancing** -> **Target Groups** -> **Create Target Group**.
2. Choose target type: **Instances**.
3. Target group name: `mern-target-group`.
4. Protocol: **HTTP**, Port: **80**, VPC: Default VPC.
5. **Health Checks**:
   - Protocol: `HTTP`
   - Health check path: `/api/health`
   - Advanced health check settings:
     - Healthy threshold: `2`
     - Unhealthy threshold: `2`
     - Timeout: `5`
     - Interval: `15`
     - Success codes: `200`
6. Click **Next** and then **Create target group** (Do not manually register instances now; Auto Scaling Group will register them automatically).

---

### Step 3: Create Application Load Balancer (ALB)
1. In EC2 Console, navigate to **Load Balancing** -> **Load Balancers** -> **Create Load Balancer**.
2. Select **Application Load Balancer** -> Click **Create**.
3. Name: `mern-alb`.
4. Scheme: **Internet-facing**, IP address type: **IPv4**.
5. **Network mapping**:
   - VPC: Default VPC.
   - Mappings: Select at least **2 Availability Zones** (e.g., `us-east-1a` and `us-east-1b`).
6. **Security groups**: Select `alb-sg` (Remove default).
7. **Listeners and routing**:
   - Protocol: `HTTP`, Port: `80`
   - Default action: Forward to `mern-target-group`.
8. Click **Create load balancer**. Note down its **DNS name** (e.g., `mern-alb-123456789.us-east-1.elb.amazonaws.com`).

---

### Step 4: Create EC2 Launch Template (with User Data)
1. Go to **EC2** -> **Instances** -> **Launch Templates** -> **Create launch template**.
2. Name: `mern-app-template`, Version description: `v1`.
3. Application and OS Images (AMI): Select **Amazon Linux 2023 AMI** or **Ubuntu 22.04 LTS**.
4. Instance type: `t2.micro` or `t3.micro` (Free tier eligible).
5. Key pair: Select your existing `.pem` key pair.
6. Network settings:
   - Security groups: Select `ec2-app-sg`.
7. Expand **Advanced details** -> Scroll to **User data** and paste the following script:

```bash
#!/bin/bash
# Update and install Docker and Git
dnf update -y || yum update -y || apt-get update -y
dnf install -y docker git || yum install -y docker git || apt-get install -y docker.io git

# Start and enable Docker
systemctl start docker
systemctl enable docker
usermod -aG docker ec2-user || usermod -aG docker ubuntu

# Install Docker Compose Plugin
mkdir -p /usr/local/lib/docker/cli-plugins
curl -SL "https://github.com/docker/compose/releases/latest/download/docker-compose-linux-x86_64" -o /usr/local/lib/docker/cli-plugins/docker-compose
chmod +x /usr/local/lib/docker/cli-plugins/docker-compose
ln -sf /usr/local/lib/docker/cli-plugins/docker-compose /usr/local/bin/docker-compose || true

# Setup Application Directory
mkdir -p /opt/app
cd /opt/app

# Clone your project repository (or fetch project files)
git clone https://github.com/YOUR_GITHUB_USERNAME/devops-mern-project.git .

# Start the multi-container application with named volume
docker compose up -d --build
```
8. Click **Create launch template**.

---

### Step 5: Create Auto Scaling Group (ASG)
1. Go to **EC2** -> **Auto Scaling Groups** -> **Create Auto Scaling group**.
2. Name: `mern-asg`.
3. Launch template: Select `mern-app-template` (version: `Latest` or `1`). Click **Next**.
4. **Network**: Select Default VPC and choose at least **2 Subnets** across different Availability Zones. Click **Next**.
5. **Load balancing**:
   - Select **Attach to an existing load balancer**.
   - Select **Choose from your load balancer target groups**.
   - Target group: Choose `mern-target-group`.
   - **Health checks**: Turn on **Elastic Load Balancing health checks**.
   - Health check grace period: `300` seconds. Click **Next**.
6. **Group size and scaling policies**:
   - **Desired capacity: 2** (Fulfills the lab requirement: "Two EC2 application instances behind a Load Balancer")
   - **Minimum capacity: 2**
   - **Maximum capacity: 4**
   - Scaling policies: Target tracking scaling policy (CPU utilization at 70%).
7. Click through to **Create Auto Scaling group**.

---

## Verifying the Deployment & Demonstrating Functionality

1. **Check EC2 Instances**:
   - Go to EC2 Console -> Instances. You will see 2 instances starting automatically.
2. **Check Target Group Health**:
   - Go to Target Groups -> `mern-target-group` -> **Targets** tab.
   - Wait 2–3 minutes until both instances show status: **`Healthy`**.
3. **Access Application via ALB**:
   - Open your browser and navigate to: `http://<ALB-DNS-NAME>`
   - Notice the **Responding Host** badge showing the EC2/container hostname.
   - Refresh the page: As the ALB balances the requests, the hostname toggles between the two EC2 instances!
4. **Run Selenium WebDriver Test**:
   ```bash
   cd selenium-test
   python3 test_app.py --url "http://<ALB-DNS-NAME>"
   ```

