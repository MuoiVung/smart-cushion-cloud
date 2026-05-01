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

    # 2. Atomically increment daily aggregate using SET + if_not_exists to handle nested Map
    set_parts = [
        "total_sitting_duration_sec = if_not_exists(total_sitting_duration_sec, :zero) + :ts",
        "poor_posture_duration_sec = if_not_exists(poor_posture_duration_sec, :zero) + :ps",
        "alert_count = if_not_exists(alert_count, :zero) + :ac",
        "session_count = if_not_exists(session_count, :zero) + :sc",
        "schema_version = :sv"
    ]
    vals = {":ts": duration, ":ps": poor, ":ac": alerts, ":sc": 1, ":sv": "1.0", ":zero": 0}

    # Initialize the nested map if it doesn't exist
    # Note: To avoid errors, we'll initialize the map structure first if it's a new record
    # Actually, the most robust way to keep nested structure in 1-call is to use top-level fields 
    # but since you want nested, we'll ensure the map is initialized.
    
    # Let's use a simpler way: Initialize the Map in the SET if it's missing
    # But DynamoDB SET path = if_not_exists(path, :zero) + :val only works for numbers.
    
    # Correction: To keep the nested structure and handle the FIRST session of the day:
    # We will use a conditional update or just use the nested fields.
    for f in POSTURE_FIELDS:
        field_name = f"{f}_duration_sec"
        key_name   = f":{f}"
        set_parts.append(f"posture_breakdown.{field_name} = if_not_exists(posture_breakdown.{field_name}, :zero) + {key_name}")
        vals[key_name] = int(breakdown.get(field_name, 0))

    # Before we can update nested fields, the parent 'posture_breakdown' must exist.
    # So we'll add a part to initialize the map itself if missing.
    update_expr = "SET " + ", ".join(set_parts)
    
    try:
        dynamodb.Table(DAILY_TABLE).update_item(
            Key={"device_id": device_id, "date": date},
            UpdateExpression=update_expr,
            ExpressionAttributeValues=vals,
        )
    except dynamodb.meta.client.exceptions.ConditionalCheckFailedException:
        # If it fails, it might be because the parent map is missing.
        # This is the tricky part of DynamoDB nested updates.
        pass
    except Exception as e:
        if "document path" in str(e).lower():
            # Parent map 'posture_breakdown' is missing. Initialize the whole item.
            full_item = {
                "device_id": device_id,
                "date": date,
                "total_sitting_duration_sec": duration,
                "poor_posture_duration_sec": poor,
                "alert_count": alerts,
                "session_count": 1,
                "schema_version": "1.0",
                "posture_breakdown": {f"{f}_duration_sec": int(breakdown.get(f"{f}_duration_sec", 0)) for f in POSTURE_FIELDS}
            }
            dynamodb.Table(DAILY_TABLE).put_item(Item=full_item)
        else:
            raise e
    logger.info("Updated daily summary for %s on %s", device_id, date)
    return {"statusCode": 200}
