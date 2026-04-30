# Smart Cushion Cloud ☁️

AWS Lambda + API Gateway backend for Smart Cushion historical data and WebSocket relay.

## Architecture

```
Fog Node (MQTT TLS) ──► AWS IoT Core
                              │
                    ┌─────────┴──────────┐
                  IoT Rule            IoT Rule
               (summary topic)     (event topic)
                    │                   │
             Lambda: ProcessSummary  Lambda: ProcessEvent
                    │
                DynamoDB ◄──────────────────────────────┐
         (sessions + daily-summary)                     │
                    │                             Lambda: GetSessions
                    └──────────────────────────── Lambda: GetDailySummary
                                                         │
                                                  API Gateway REST
                                                         │
                                                      Web App

Fog Node (WebSocket Client) ──► API Gateway WebSocket ──► Web App (Live Monitor)
                                  (Lambda: ws_connect/disconnect/message)
```

## Deploy with AWS SAM

### Prerequisites
```bash
pip install aws-sam-cli
aws configure   # enter your AWS credentials
```

### Build & Deploy
```bash
cd smart-cushion-cloud
sam build
sam deploy --guided   # first time; follow prompts
                      # Stack name: smart-cushion-cloud
                      # Region:     ap-southeast-1
```

After deploy, SAM prints the **Outputs**. Copy the values:

| Output | Use in |
|---|---|
| `RestApiUrl` | `VITE_API_BASE_URL` in `smart-cushion-app/.env` |
| `WsConnectFnArn`, etc. | API Gateway WebSocket manual setup (see below) |

## IoT Rules (Manual — AWS Console)

Go to **AWS IoT Core → Message routing → Rules → Create rule**:

### Rule 1: ProcessSummary
- Rule name: `SmartCushionProcessSummary`
- SQL: `SELECT * FROM 'cushion/+/summary'`
- Action: **Invoke Lambda** → select `SmartCushion-ProcessSummary`

### Rule 2: ProcessEvent
- Rule name: `SmartCushionProcessEvent`
- SQL: `SELECT * FROM 'cushion/+/event'`
- Action: **Invoke Lambda** → select `SmartCushion-ProcessEvent`

## API Gateway WebSocket (Manual — AWS Console)

1. Go to **API Gateway → Create API → WebSocket API**
2. Route selection: `$request.body.action`
3. Add routes: `$connect`, `$disconnect`, `$default`
4. Attach Lambda integrations from the SAM Outputs ARNs
5. Deploy to stage `prod`
6. Copy the WebSocket URL (`wss://xxx.execute-api.region.amazonaws.com/prod`)

## Environment Variables

### smart-cushion-fog/.env
```env
CLOUD_ENABLED=true
AWS_ENDPOINT=xxxx-ats.iot.ap-southeast-1.amazonaws.com
CLOUD_WS_URL=wss://xxxx.execute-api.ap-southeast-1.amazonaws.com/prod
```

### smart-cushion-app/.env
```env
VITE_API_BASE_URL=https://xxxx.execute-api.ap-southeast-1.amazonaws.com/prod
VITE_DEVICE_ID=cushion-01
```

## Cost Estimate

All services are within AWS Free Tier for this project:
- Lambda: ~$0 (1M free invocations/month)
- DynamoDB: ~$0 (25GB free)
- API Gateway REST: ~$0 (1M free calls/month)
- API Gateway WebSocket: ~$0 (1M free messages/month)
- IoT Core: ~$0 (500K free messages/month)
