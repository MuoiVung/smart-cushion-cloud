# ☁️ AWS Cloud Development Guide - Smart Cushion

This guide is for new team members who want to participate in developing, maintaining, or updating the AWS Cloud backend for the Smart Cushion project.

## 🔑 Credentials & Access

For security reasons, login credentials and access keys are not stored in this repository. Please refer to:
👉 **OneNote: Summarize/Cloud Guide** to retrieve the following:
*   **Console Login Link**: The URL to access the AWS Management Console.
*   **Username & Password**: Your credentials for the web console.
*   **Access Key ID & Secret Access Key**: Required for configuring the command-line interface (CLI).

---

## 🛠 1. Prerequisites

New developers need to install the following tools on their local machine:

### 1.1 Python 3.11
Ensure you have Python 3.11 installed as it is the runtime for our Lambda functions.

### 1.2 AWS CLI
The command-line tool to manage AWS services. 

**Installation (macOS via Homebrew):**
```bash
brew install awscli
```

### 1.3 AWS SAM CLI
The Serverless Application Model (SAM) CLI for building and deploying serverless applications.

**Installation (macOS via Homebrew):**
```bash
brew tap aws/tap
brew install aws-sam-cli
```

---

## 🚀 2. Initial Setup

Once the tools are installed, open your terminal and run the following command to link your machine to the project's AWS account:

```bash
aws configure
```
You will be prompted to enter information from **OneNote**:
*   **AWS Access Key ID**: (From OneNote)
*   **AWS Secret Access Key**: (From OneNote)
*   **Default region name**: `ap-southeast-1` (Singapore)
*   **Default output format**: `json`

---

## 🏗 3. Development Workflow

### Step 1: Modification
*   Logic code is located in the `functions/` directory.
*   Infrastructure configuration (Database, API, Permissions) is defined in `template.yaml`.

### Step 2: Build
Run this command to check for errors and package the source code:
```bash
sam build
```

### Step 3: Deploy
Push your changes to the AWS Cloud:
```bash
sam deploy
```

#### 💡 First-time Deployment (`sam deploy --guided`)
If you are deploying for the first time on your machine, you must run:
```bash
sam deploy --guided
```
When prompted, use the following settings:
1.  **Stack Name**: `smart-cushion-cloud`
2.  **AWS Region**: `ap-southeast-1`
3.  **Confirm changes before deploy**: `Y`
4.  **Allow SAM CLI IAM role creation**: `Y` (This allows SAM to create necessary permissions for Lambda).
5.  **Disable rollback**: `N`
6.  **XxxFn may not have authorization defined, Is this okay?**: `Y` (Answer 'Y' for all functions as we manage security manually or keep them public for now).
7.  **Save arguments to configuration file**: `Y`
8.  **SAM configuration file**: `samconfig.toml` (Default)
9.  **SAM configuration environment**: `default` (Default)

After the first guided deployment, you can simply use `sam deploy` for subsequent updates.

---

## 📊 4. AWS Services Used

*   **AWS Lambda**: Core logic execution (Python).
*   **API Gateway**: REST and WebSocket endpoints.
*   **DynamoDB**: NoSQL storage for Sessions and Summaries.
*   **IoT Core**: MQTT ingestion from Fog Nodes.
*   **CloudWatch**: System logs and monitoring.

---
*Happy Coding with Smart Cushion Cloud!*
