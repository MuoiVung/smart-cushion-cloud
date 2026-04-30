"""WebSocket $connect — stores connectionId + client type in DynamoDB."""
import boto3, logging, os

logger = logging.getLogger()
logger.setLevel(logging.INFO)
dynamodb = boto3.resource("dynamodb")
TABLE = os.environ.get("CONNECTIONS_TABLE", "smart-cushion-ws-connections")


def handler(event, context):
    cid    = event["requestContext"]["connectionId"]
    params = event.get("queryStringParameters") or {}
    ctype  = params.get("type", "app")       # "fog" | "app"
    device = params.get("device_id", "cushion-01")

    dynamodb.Table(TABLE).put_item(Item={
        "connection_id": cid,
        "client_type":   ctype,
        "device_id":     device,
    })
    logger.info("CONNECT  %s  type=%s device=%s", cid, ctype, device)
    return {"statusCode": 200}
