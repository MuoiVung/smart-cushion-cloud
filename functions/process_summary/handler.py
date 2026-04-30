"""
Lambda: processSummary
Triggered by IoT Rule on topic: cushion/{device_id}/summary
Saves session record to DynamoDB and atomically updates daily aggregate.
"""
import json
import boto3
import logging
from datetime import datetime, timezone

logger = logging.getLogger()
logger.setLevel(logging.INFO)

dynamodb = boto3.resource("dynamodb")
SESSIONS_TABLE    = "smart-cushion-sessions"
DAILY_TABLE       = "smart-cushion-daily-summary"
POSTURE_FIELDS    = ["nup","lf","lb","lfsr","lfsl","crl","cll","crll","clll"]


def handler(event, context):
    logger.info("Summary received: %s", json.dumps(event))

    device_id   = event.get("device_id", "cushion-01")
    session_id  = event.get("session_id", "")
    start_time  = event.get("start_time", "")
    end_time    = event.get("end_time", datetime.now(timezone.utc).isoformat())
    duration    = int(event.get("total_sitting_duration_sec", 0))
    poor        = int(event.get("poor_posture_duration_sec", 0))
    alerts      = int(event.get("alert_count", 0))
    breakdown   = event.get("posture_duration_breakdown", {})
    date        = start_time[:10] if len(start_time) >= 10 else datetime.now(timezone.utc).strftime("%Y-%m-%d")

    # 1. Save full session record
    dynamodb.Table(SESSIONS_TABLE).put_item(Item={
        "device_id":                  device_id,
        "session_id":                 session_id,
        "start_time_iso":             start_time,
        "end_time_iso":               end_time,
        "duration_sec":               duration,
        "poor_posture_duration_sec":  poor,
        "alert_count":                alerts,
        "posture_breakdown":          {k: int(v) for k, v in breakdown.items()},
        "date":                       date,
    })
    logger.info("Saved session %s", session_id)

    # 2. Atomically increment daily aggregate
    add_expr = "ADD total_sitting_duration_sec :ts, poor_posture_duration_sec :ps, alert_count :ac, session_count :sc"
    set_expr = "SET schema_version = if_not_exists(schema_version, :sv)"
    vals = {":ts": duration, ":ps": poor, ":ac": alerts, ":sc": 1, ":sv": "1.0"}

    # Also aggregate per-posture breakdown seconds
    for f in POSTURE_FIELDS:
        key_name   = f":{f}"
        field_name = f"{f}_duration_sec"
        add_expr  += f", posture_breakdown.{field_name} {key_name}"
        vals[key_name] = int(breakdown.get(field_name, 0))

    dynamodb.Table(DAILY_TABLE).update_item(
        Key={"device_id": device_id, "date": date},
        UpdateExpression=f"{add_expr} {set_expr}",
        ExpressionAttributeValues=vals,
    )
    logger.info("Updated daily summary for %s on %s", device_id, date)
    return {"statusCode": 200}
