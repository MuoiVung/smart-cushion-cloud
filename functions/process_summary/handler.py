"""
Lambda: processSummary
Triggered by IoT Rule on topic: cushion/{device_id}/summary
Saves session record to DynamoDB and atomically updates daily aggregate.
Also calculates and awards Gems to the user.
Logic: 1 Gem every 10 seconds of GOOD posture sitting.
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
USERS_TABLE       = "smart-cushion-users"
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

    # 2. Good Posture Gem Calculation (1 gem per 10 seconds of good posture)
    good_duration = duration - poor
    earned_gems = good_duration // 10

    # 3. Update User Gems (Hardcoded to smartcushion for demo)
    target_username = "smartcushion" 
    
    try:
        dynamodb.Table(USERS_TABLE).update_item(
            Key={'username': target_username},
            UpdateExpression="SET gems = if_not_exists(gems, :zero) + :inc, last_session_reward = :lsr, last_session_id = :sid",
            ExpressionAttributeValues={
                ':inc': earned_gems,
                ':zero': 0,
                ':lsr': earned_gems,
                ':sid': session_id
            }
        )
        logger.info("Awarded %d gems to %s (10s Good Posture rule)", earned_gems, target_username)
    except Exception as e:
        logger.error("Failed to award gems: %s", str(e))

    # 4. Atomically update daily aggregate
    set_parts = [
        "total_sitting_duration_sec = if_not_exists(total_sitting_duration_sec, :zero) + :ts",
        "poor_posture_duration_sec = if_not_exists(poor_posture_duration_sec, :zero) + :ps",
        "alert_count = if_not_exists(alert_count, :zero) + :ac",
        "session_count = if_not_exists(session_count, :zero) + :sc",
        "schema_version = :sv"
    ]
    vals = {":ts": duration, ":ps": poor, ":ac": alerts, ":sc": 1, ":sv": "1.0", ":zero": 0}

    for f in POSTURE_FIELDS:
        field_name = f"{f}_duration_sec"
        key_name   = f":{f}"
        set_parts.append(f"posture_breakdown.{field_name} = if_not_exists(posture_breakdown.{field_name}, :zero) + {key_name}")
        vals[key_name] = int(breakdown.get(field_name, 0))

    update_expr = "SET " + ", ".join(set_parts)
    
    try:
        dynamodb.Table(DAILY_TABLE).update_item(
            Key={"device_id": device_id, "date": date},
            UpdateExpression=update_expr,
            ExpressionAttributeValues=vals,
        )
    except Exception as e:
        if "document path" in str(e).lower():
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
            logger.error("Failed to update daily summary: %s", str(e))

    return {"statusCode": 200}
