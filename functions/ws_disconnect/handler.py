"""WebSocket $disconnect — removes connectionId from DynamoDB."""
import boto3, logging, os

logger = logging.getLogger()
logger.setLevel(logging.INFO)
dynamodb = boto3.resource("dynamodb")
TABLE = os.environ.get("CONNECTIONS_TABLE", "smart-cushion-ws-connections")


def handler(event, context):
    cid = event["requestContext"]["connectionId"]
    dynamodb.Table(TABLE).delete_item(Key={"connection_id": cid})
    logger.info("DISCONNECT %s", cid)
    return {"statusCode": 200}
