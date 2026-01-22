#!/bin/bash

# Deployment script for AWS ECS
# Usage: ./deploy.sh [environment]

set -e

ENVIRONMENT=${1:-production}
AWS_REGION=${AWS_REGION:-us-east-1}
AWS_ACCOUNT_ID=${AWS_ACCOUNT_ID}
ECR_REPOSITORY="tron-scanner"
IMAGE_TAG=${IMAGE_TAG:-latest}

echo "🚀 Deploying Tron Scanner to AWS ECS ($ENVIRONMENT)"

# Check required environment variables
if [ -z "$AWS_ACCOUNT_ID" ]; then
    echo "❌ Error: AWS_ACCOUNT_ID environment variable is not set"
    exit 1
fi

# Build Docker image
echo "📦 Building Docker image..."
docker build -t $ECR_REPOSITORY:$IMAGE_TAG .

# Login to ECR
echo "🔐 Logging in to Amazon ECR..."
aws ecr get-login-password --region $AWS_REGION | docker login --username AWS --password-stdin $AWS_ACCOUNT_ID.dkr.ecr.$AWS_REGION.amazonaws.com

# Create ECR repository if it doesn't exist
echo "📋 Checking ECR repository..."
aws ecr describe-repositories --repository-names $ECR_REPOSITORY --region $AWS_REGION 2>/dev/null || \
    aws ecr create-repository --repository-name $ECR_REPOSITORY --region $AWS_REGION

# Tag and push image
echo "⬆️  Pushing image to ECR..."
docker tag $ECR_REPOSITORY:$IMAGE_TAG $AWS_ACCOUNT_ID.dkr.ecr.$AWS_REGION.amazonaws.com/$ECR_REPOSITORY:$IMAGE_TAG
docker push $AWS_ACCOUNT_ID.dkr.ecr.$AWS_REGION.amazonaws.com/$ECR_REPOSITORY:$IMAGE_TAG

# Update ECS service
echo "🔄 Updating ECS service..."
aws ecs update-service \
    --cluster tron-scanner-cluster \
    --service tron-scanner-service \
    --force-new-deployment \
    --region $AWS_REGION

echo "✅ Deployment initiated successfully!"
echo "📊 Monitor deployment: aws ecs describe-services --cluster tron-scanner-cluster --services tron-scanner-service --region $AWS_REGION"
