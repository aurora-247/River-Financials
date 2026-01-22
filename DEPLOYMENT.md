# AWS ECS Deployment Guide

This guide will help you deploy the Tron Wallet Scanner application to AWS ECS (Elastic Container Service).

## Prerequisites

1. AWS CLI installed and configured
2. Docker installed
3. AWS Account with appropriate permissions
4. Domain name (optional, for custom domain)

## Architecture

- **Container**: Docker container with FastAPI backend + React frontend
- **Compute**: AWS ECS Fargate (serverless containers)
- **Storage**: Amazon EFS for persistent SQLite database
- **Load Balancer**: Application Load Balancer (ALB)
- **Secrets**: AWS Secrets Manager for sensitive data
- **Logs**: CloudWatch Logs

## Step 1: Set Up AWS Resources

### 1.1 Create VPC and Subnets (if needed)
```bash
# Use default VPC or create a new one
aws ec2 describe-vpcs
```

### 1.2 Create EFS File System for Database Persistence
```bash
# Create EFS file system
aws efs create-file-system \
    --performance-mode generalPurpose \
    --throughput-mode bursting \
    --encrypted \
    --tags Key=Name,Value=tron-scanner-db \
    --region us-east-1

# Note the FileSystemId (fs-XXXXXXXXX)

# Create mount targets in your subnets
aws efs create-mount-target \
    --file-system-id fs-XXXXXXXXX \
    --subnet-id subnet-XXXXXXXXX \
    --security-groups sg-XXXXXXXXX

# Create access point
aws efs create-access-point \
    --file-system-id fs-XXXXXXXXX \
    --posix-user Uid=1000,Gid=1000 \
    --root-directory Path=/tron-scanner,CreationInfo={OwnerUid=1000,OwnerGid=1000,Permissions=755}
```

### 1.3 Create Secrets in AWS Secrets Manager
```bash
# Generate a secure secret key
SECRET_KEY=$(python3 -c "import secrets; print(secrets.token_urlsafe(32))")

# Store secrets
aws secretsmanager create-secret \
    --name tron-scanner/secret-key \
    --secret-string "$SECRET_KEY" \
    --region us-east-1

aws secretsmanager create-secret \
    --name tron-scanner/database-url \
    --secret-string "sqlite:///./data/tron_scanner.db" \
    --region us-east-1
```

### 1.4 Create IAM Roles

**ECS Task Execution Role** (for pulling images and accessing secrets):
```bash
aws iam create-role \
    --role-name ecsTaskExecutionRole \
    --assume-role-policy-document file://ecs-task-execution-role-trust-policy.json

aws iam attach-role-policy \
    --role-name ecsTaskExecutionRole \
    --policy-arn arn:aws:iam::aws:policy/service-role/AmazonECSTaskExecutionRolePolicy

# Add Secrets Manager access
aws iam attach-role-policy \
    --role-name ecsTaskExecutionRole \
    --policy-arn arn:aws:iam::aws:policy/SecretsManagerReadWrite
```

**ECS Task Role** (for application permissions):
```bash
aws iam create-role \
    --role-name ecsTaskRole \
    --assume-role-policy-document file://ecs-task-role-trust-policy.json
```

### 1.5 Create CloudWatch Log Group
```bash
aws logs create-log-group \
    --log-group-name /ecs/tron-scanner \
    --region us-east-1
```

## Step 2: Build and Push Docker Image

### 2.1 Set Environment Variables
```bash
export AWS_ACCOUNT_ID=123456789012
export AWS_REGION=us-east-1
export IMAGE_TAG=latest
```

### 2.2 Build Frontend
```bash
cd frontend
npm install
npm run build
cd ..
```

### 2.3 Build and Push Docker Image
```bash
# Make deploy script executable
chmod +x deploy.sh

# Run deployment
./deploy.sh production
```

Or manually:
```bash
# Build image
docker build -t tron-scanner:latest .

# Login to ECR
aws ecr get-login-password --region $AWS_REGION | \
    docker login --username AWS --password-stdin \
    $AWS_ACCOUNT_ID.dkr.ecr.$AWS_REGION.amazonaws.com

# Create ECR repository
aws ecr create-repository --repository-name tron-scanner --region $AWS_REGION

# Tag and push
docker tag tron-scanner:latest \
    $AWS_ACCOUNT_ID.dkr.ecr.$AWS_REGION.amazonaws.com/tron-scanner:latest

docker push $AWS_ACCOUNT_ID.dkr.ecr.$AWS_REGION.amazonaws.com/tron-scanner:latest
```

## Step 3: Create ECS Cluster and Service

### 3.1 Create ECS Cluster
```bash
aws ecs create-cluster \
    --cluster-name tron-scanner-cluster \
    --region $AWS_REGION
```

### 3.2 Update Task Definition
Edit `task-definition.json` and replace:
- `YOUR_ACCOUNT_ID` with your AWS account ID
- `YOUR_REGION` with your AWS region
- `fs-XXXXXXXXX` with your EFS file system ID
- `fsap-XXXXXXXXX` with your EFS access point ID

### 3.3 Register Task Definition
```bash
aws ecs register-task-definition \
    --cli-input-json file://task-definition.json \
    --region $AWS_REGION
```

### 3.4 Create Application Load Balancer
```bash
# Create ALB
aws elbv2 create-load-balancer \
    --name tron-scanner-alb \
    --subnets subnet-XXXXXXXXX subnet-YYYYYYYYY \
    --security-groups sg-XXXXXXXXX \
    --region $AWS_REGION

# Create target group
aws elbv2 create-target-group \
    --name tron-scanner-tg \
    --protocol HTTP \
    --port 8000 \
    --vpc-id vpc-XXXXXXXXX \
    --target-type ip \
    --health-check-path /health \
    --region $AWS_REGION

# Create listener
aws elbv2 create-listener \
    --load-balancer-arn arn:aws:elasticloadbalancing:... \
    --protocol HTTP \
    --port 80 \
    --default-actions Type=forward,TargetGroupArn=arn:aws:elasticloadbalancing:...
```

### 3.5 Create ECS Service
```bash
aws ecs create-service \
    --cluster tron-scanner-cluster \
    --service-name tron-scanner-service \
    --task-definition tron-wallet-scanner \
    --desired-count 1 \
    --launch-type FARGATE \
    --network-configuration "awsvpcConfiguration={subnets=[subnet-XXXXXXXXX,subnet-YYYYYYYYY],securityGroups=[sg-XXXXXXXXX],assignPublicIp=ENABLED}" \
    --load-balancers targetGroupArn=arn:aws:elasticloadbalancing:...,containerName=tron-scanner-app,containerPort=8000 \
    --region $AWS_REGION
```

## Step 4: Configure Security Groups

### 4.1 ALB Security Group
- Inbound: Port 80 (HTTP) from 0.0.0.0/0
- Inbound: Port 443 (HTTPS) from 0.0.0.0/0 (if using SSL)
- Outbound: All traffic

### 4.2 ECS Task Security Group
- Inbound: Port 8000 from ALB security group
- Outbound: All traffic

### 4.3 EFS Security Group
- Inbound: Port 2049 (NFS) from ECS task security group
- Outbound: All traffic

## Step 5: Update Frontend API URL

Update `frontend/vite.config.js` for production:
```javascript
export default defineConfig({
  plugins: [react()],
  server: {
    port: 3000,
    proxy: {
      '/api': {
        target: 'http://localhost:8000',
        changeOrigin: true,
        rewrite: (path) => path.replace(/^\/api/, '')
      }
    }
  },
  build: {
    outDir: 'dist'
  }
})
```

Update `app/main.py` to serve static files:
```python
from fastapi.staticfiles import StaticFiles

# Add after creating app
app.mount("/", StaticFiles(directory="static", html=True), name="static")
```

## Step 6: Set Up SSL (Optional)

### 6.1 Request Certificate in ACM
```bash
aws acm request-certificate \
    --domain-name yourdomain.com \
    --validation-method DNS \
    --region $AWS_REGION
```

### 6.2 Add HTTPS Listener to ALB
```bash
aws elbv2 create-listener \
    --load-balancer-arn arn:aws:elasticloadbalancing:... \
    --protocol HTTPS \
    --port 443 \
    --certificates CertificateArn=arn:aws:acm:... \
    --default-actions Type=forward,TargetGroupArn=arn:aws:elasticloadbalancing:...
```

## Step 7: Monitor and Scale

### View Logs
```bash
aws logs tail /ecs/tron-scanner --follow --region $AWS_REGION
```

### Scale Service
```bash
aws ecs update-service \
    --cluster tron-scanner-cluster \
    --service tron-scanner-service \
    --desired-count 2 \
    --region $AWS_REGION
```

### Enable Auto Scaling
```bash
aws application-autoscaling register-scalable-target \
    --service-namespace ecs \
    --scalable-dimension ecs:service:DesiredCount \
    --resource-id service/tron-scanner-cluster/tron-scanner-service \
    --min-capacity 1 \
    --max-capacity 4
```

## Costs Estimation

- **ECS Fargate**: ~$15-30/month (0.5 vCPU, 1GB RAM)
- **Application Load Balancer**: ~$16/month
- **EFS**: ~$0.30/GB/month (minimal for SQLite)
- **Data Transfer**: Variable
- **Total**: ~$35-50/month for basic setup

## Troubleshooting

### Check Service Status
```bash
aws ecs describe-services \
    --cluster tron-scanner-cluster \
    --services tron-scanner-service \
    --region $AWS_REGION
```

### View Task Logs
```bash
aws logs tail /ecs/tron-scanner --follow
```

### Check Task Health
```bash
aws ecs list-tasks \
    --cluster tron-scanner-cluster \
    --service-name tron-scanner-service

aws ecs describe-tasks \
    --cluster tron-scanner-cluster \
    --tasks TASK_ARN
```

## Updating the Application

```bash
# Build new image
docker build -t tron-scanner:latest .

# Push to ECR
./deploy.sh production

# ECS will automatically deploy the new version
```
