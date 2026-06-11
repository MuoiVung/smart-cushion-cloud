# ☁️ Smart Cushion Cloud Backend

### Serverless Persistence, APIs, and Gamification Economy

The AWS Serverless backend for the Smart Cushion ecosystem. This repository handles persistent historical data, real-time IoT integration, gamification rewards (Gems calculation), and REST APIs.

<p align="center">
  <b>AWS Lambda ｜ API Gateway ｜ DynamoDB ｜ AWS IoT Core ｜ Serverless Application Model</b>
</p>

---

## 🔗 Project Links

| Item                    | Link                                                                                          |
| ----------------------- | --------------------------------------------------------------------------------------------- |
| 🌐 Project Website      | [https://tonguyentanphuong.github.io/smart-cushion-web/](https://github.com/tonguyentanphuong/smart-cushion-web) |
| 🧑‍💻 Cloud Repository   | [https://github.com/MuoiVung/smart-cushion-cloud](https://github.com/MuoiVung/smart-cushion-cloud) |
| 📱 App Dashboard Repo   | [https://github.com/MuoiVung/smart-cushion-app](https://github.com/MuoiVung/smart-cushion-app)    |
| ⚙️ Main Architecture    | [https://github.com/MuoiVung/smart-cushion](https://github.com/MuoiVung/smart-cushion)            |

---

## 📌 Project Overview

While the Fog Node handles real-time AI and latency-sensitive feedback, the Cloud Layer focuses on long-term data management and cross-device syncing.

Using **AWS Serverless infrastructure**, the system only incurs costs when data is actively being written or read, making it highly economical. When a user finishes a sitting session, the Fog Node sends a summary payload to AWS IoT Core. AWS Lambda functions automatically calculate how much time was spent in a healthy posture, convert that duration into **Gems**, and store the history in **DynamoDB**.

This repository includes:
* 🚀 **Infrastructure as Code** — Managed via AWS SAM.
* 📦 **Serverless Compute** — Python Lambda functions for session processing.
* 🗄️ **NoSQL Persistence** — DynamoDB tables for user profiles and session logs.
* 🔌 **API Integration** — API Gateway REST endpoints and WebSocket definitions.

---

## 🛠️ Technology Stack

| Layer              | Tools / Components                             |
| ------------------ | ---------------------------------------------- |
| Infrastructure     | AWS SAM (Serverless Application Model)         |
| Compute            | AWS Lambda (Python 3.9)                        |
| Database           | Amazon DynamoDB (NoSQL)                        |
| IoT Ingestion      | AWS IoT Core (MQTT Rules)                      |
| API Layer          | Amazon API Gateway (REST & WebSockets)         |

---

## 💡 Motivation

Maintaining a traditional monolithic server (e.g., an EC2 instance) to handle sporadic IoT data uploads and mobile app API requests is highly inefficient and expensive. 

By migrating to a **Serverless Architecture**, CapyCushion achieves:
* 📉 **Zero Baseline Cost:** We only pay for the exact milliseconds our Lambda functions execute.
* 📈 **Infinite Scalability:** If thousands of cushions upload sessions simultaneously, AWS automatically scales the Lambda concurrency.
* 🔒 **Security:** AWS IoT Core provides robust TLS certificate-based authentication for the Fog Nodes.

---

## 🧩 System Architecture (Cloud)

### Data Workflow

| Phase       | Action                                                       |
| ----------- | --------------------------------------------------------------- |
| **1. Ingestion**| AWS IoT Core receives a `cushion/+/summary` MQTT payload from the Fog Node when a session ends. |
| **2. Trigger**  | An AWS IoT Rule matches the topic and triggers the `ProcessSummary` Lambda function. |
| **3. Logic**    | Lambda calculates Gems: `Total Upright Time (s) / 10 = Gems`. |
| **4. Storage**  | Lambda saves the detailed session log and updates the user's Gem balance in DynamoDB. |
| **5. Retrieval**| The React App calls API Gateway (`GET /sessions`), triggering the `GetSessions` Lambda. |

---

## 🗂️ Repository Structure

```text
smart-cushion-cloud/
│
├── README.md
├── template.yaml            (AWS SAM Infrastructure Definition & Resources)
├── samconfig.toml           (Deployment configuration and parameters)
├── CLOUD_GUIDE.md           (Internal documentation and API contracts)
│
└── functions/               (Lambda Source Code)
    ├── ProcessSummary/      (Calculates Gems & saves session to DynamoDB)
    ├── ProcessEvent/        (Logs real-time state changes from IoT Core)
    ├── GetSessions/         (REST API backend for app history view)
    ├── GetDailySummary/     (REST API backend for app chart aggregations)
    ├── WebSocketAuth/       (API Gateway WebSocket $connect handling)
    └── WebSocketMessaging/  (API Gateway WebSocket route broadcasting)
```

---

## 🚀 Deployment Guide

### 1. Prerequisites
1. **AWS CLI** configured:
   ```bash
   aws configure   # Provide AWS Access Key, Secret Key, and Region
   ```
2. **AWS SAM CLI** installed:
   ```bash
   pip install aws-sam-cli
   ```

### 2. Build & Deploy
1. Build the deployment package (resolves Python dependencies for Lambdas):
   ```bash
   sam build
   ```
2. Deploy the stack (Interactive Mode):
   ```bash
   sam deploy --guided
   ```
   - Name: `smart-cushion-cloud`, Region: `ap-southeast-1`

### 3. IoT Core Manual Routing (Post-Deploy)
Because AWS SAM does not dynamically link IoT Rules to specific topics during automated deploy, you must set them up manually:
1. Go to AWS Console > **AWS IoT Core → Message routing → Rules → Create Rule**.
2. **Rule 1:** `SELECT * FROM 'cushion/+/summary'`, Action: Invoke `SmartCushion-ProcessSummary` Lambda.
3. **Rule 2:** `SELECT * FROM 'cushion/+/event'`, Action: Invoke `SmartCushion-ProcessEvent` Lambda.

### 4. Application Integration
Copy the Output ARNs provided by SAM at the end of deployment. Update your `smart-cushion-app` `.env` file with the new `RestApiUrl`.


---

## 🎯 Conclusion
The serverless architecture ensures infinite scalability with virtually zero baseline cost. By utilizing DynamoDB, IoT Core, and Lambda, the cloud easily manages the complex gamification economy (Gems and Gacha rolls) and long-term user history without the overhead of maintaining a dedicated monolithic server.
