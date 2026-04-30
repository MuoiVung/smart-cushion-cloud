"""
Lambda: processEvent
Triggered by IoT Rule on topic: cushion/{device_id}/event
Logs significant events (session_started, session_ended, alert_triggered).
"""
import json
import boto3
import logging
from datetime import datetime, timezone

logger = logging.getLogger()
logger.setLevel(logging.INFO)

dynamodb = boto3.resource("dynamodb")
EVENTS_TABLE = "smart-cushion-events"  # Optional table for granular analytics


def handler(event, context):
    logger.info("Event received: %s", json.dumps(event))

    event_type = event.get("event_type", "unknown")
    device_id  = event.get("device_id", "cushion-01")
    session_id = event.get("session_id", "")
    record_id  = event.get("record_id", "")
    ts         = event.get("fog_timestamp_iso", datetime.now(timezone.utc).isoformat())

    # Store event in DynamoDB (best-effort — table may not exist in minimal setup)
    try:
        dynamodb.Table(EVENTS_TABLE).put_item(Item={
            "device_id":        device_id,
            "record_id":        record_id,
            "session_id":       session_id,
            "event_type":       event_type,
            "fog_timestamp_iso": ts,
            "posture":          event.get("posture", ""),
            "occupancy_state":  event.get("occupancy_state", ""),
        })
    except Exception as exc:
        # Don't fail hard — events table is optional
        logger.warning("Could not write to events table: %s", exc)

    logger.info("Processed event type=%s for device=%s session=%s", event_type, device_id, session_id)
    return {"statusCode": 200}
