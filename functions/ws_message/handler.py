"""
WebSocket $default — routes messages from Fog to all connected App clients.

Flow:
  Fog connects with ?type=fog&device_id=cushion-01
  App connects with ?type=app&device_id=cushion-01
  Any message from Fog is forwarded to ALL App connections for that device_id.
"""
import boto3, json, logging, os
from boto3.dynamodb.conditions import Attr

logger = logging.getLogger()
logger.setLevel(logging.INFO)

dynamodb = boto3.resource("dynamodb")
TABLE    = os.environ.get("CONNECTIONS_TABLE", "smart-cushion-ws-connections")


def handler(event, context):
    ctx   = event["requestContext"]
    cid   = ctx["connectionId"]
    endpoint = f"https://{ctx['domainName']}/{ctx['stage']}"
    body  = event.get("body", "{}")

    # Look up sender's device_id
    sender = dynamodb.Table(TABLE).get_item(Key={"connection_id": cid}).get("Item", {})
    device_id   = sender.get("device_id", "cushion-01")
    client_type = sender.get("client_type", "app")

    if client_type != "fog":
        # App → Fog messages are ignored (read-only relay)
        return {"statusCode": 200}

    # Scan for all "app" connections with same device_id
    resp = dynamodb.Table(TABLE).scan(
        FilterExpression=Attr("client_type").eq("app") & Attr("device_id").eq(device_id)
    )

    api = boto3.client("apigatewaymanagementapi", endpoint_url=endpoint)
    stale = []
    for conn in resp.get("Items", []):
        target_cid = conn["connection_id"]
        try:
            api.post_to_connection(ConnectionId=target_cid, Data=body.encode())
        except api.exceptions.GoneException:
            stale.append(target_cid)
        except Exception as exc:
            logger.warning("Failed to relay to %s: %s", target_cid, exc)

    # Cleanup stale connections
    for s in stale:
        dynamodb.Table(TABLE).delete_item(Key={"connection_id": s})

    logger.debug("Relayed to %d app clients for device=%s", len(resp.get("Items", [])) - len(stale), device_id)
    return {"statusCode": 200}
