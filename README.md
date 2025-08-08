#  Deployment & Local Development Guide

##  Local Development

### 1. Build & Run the Application
```bash
# Build Docker images and start containers
docker-compose up --build
```

---

### 2. Ingest Data into the Application
```bash
# Run the data ingestion process inside the 'web' container
docker-compose exec web flask create
```

---

### 3. Run Tests
```bash
# Execute pytest inside the 'web' container
docker-compose exec web pytest
```

---

##  Deployment Strategy

### **Overview**
This document outlines the AWS services and tools used to deploy:
- API service
- Database
- Scheduled data ingestion job

---

### **Services & Tools**
- **API Deployment**  
  - **AWS Elastic Beanstalk** or **AWS ECS (Fargate)** for containerized API  
  - **AWS API Gateway** (if using Lambda)  
  - **AWS CloudWatch Logs** for monitoring

- **Database**  
  - **Amazon RDS (PostgreSQL/MySQL)** for managed relational database  
  - Multi-AZ deployment for high availability  
  - **AWS Secrets Manager** for secure credential storage

- **Data Ingestion (Scheduled Job)**  
  - **AWS Lambda** for lightweight ETL tasks  
  - **Amazon EventBridge (CloudWatch Events)** for scheduling  
  - **AWS Batch** if heavy computation is needed

- **Infrastructure as Code**  
  - **AWS CloudFormation** or **Terraform** for reproducible deployments  
  - **AWS CodePipeline** for CI/CD

---

### **Deployment Flow**
1. Build API container & push to **Amazon ECR**
2. Deploy to **ECS Fargate** or **Elastic Beanstalk**
3. Set up **RDS** instance with security groups and IAM roles
4. Configure **Lambda/EventBridge** for scheduled ingestion
5. Monitor & scale using **CloudWatch Alarms** and **Auto Scaling**
