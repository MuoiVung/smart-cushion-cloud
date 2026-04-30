"""
Lambda: getDailySummary
REST API: GET /summary?device_id=cushion-01&date=2024-01-31
Returns daily posture summary from DynamoDB.
Falls back to aggregating from sessions table if no pre-computed record.
"""
import json
import boto3
import logging
from boto3.dynamodb.conditions import Key, Attr

logger = logging.getLogger()
logger.setLevel(logging.INFO)

dynamodb = boto3.resource("dynamodb")
SESSIONS_TABLE = "smart-cushion-sessions"
DAILY_TABLE    = "smart-cushion-daily-summary"
POSTURE_FIELDS = ["nup", "lf", "lb", "lfsr", "lfsl", "crl", "cll", "crll", "clll"]

CORS = {
    "Access-Control-Allow-Origin":  "*",
    "Access-Control-Allow-Headers": "Content-Type,X-Api-Key",
    "Content-Type":                 "application/json",
}


def handler(event, context):
    params    = event.get("queryStringParameters") or {}
    device_id = params.get("device_id", "cushion-01")
    date      = params.get("date", "")

    if not date:
        return {"statusCode": 400, "headers": CORS,
                "body": json.dumps({"error": "date is required (YYYY-MM-DD)"})}

    # Try pre-computed daily aggregate first
    item = dynamodb.Table(DAILY_TABLE).get_item(
        Key={"device_id": device_id, "date": date}
    ).get("Item")

    if not item:
        # Fallback: compute from sessions table
        item = _aggregate_from_sessions(device_id, date)

    total_sec = int(item.get("total_sitting_duration_sec", 0))
    poor_sec  = int(item.get("poor_posture_duration_sec", 0))
    alerts    = int(item.get("alert_count", 0))
    breakdown = item.get("posture_breakdown", {})
    dist      = _compute_pct(breakdown, total_sec)

    return {
        "statusCode": 200,
        "headers":    CORS,
        "body":       json.dumps({
            "schema_version":             "1.0",
            "device_id":                  device_id,
            "date":                       date,
            "total_sitting_duration_sec": total_sec,
            "poor_posture_duration_sec":  poor_sec,
            "alert_count":               alerts,
            "posture_distribution_pct":  dist,
        }),
    }


def _compute_pct(breakdown: dict, total_sec: int) -> dict:
    """Convert per-posture seconds breakdown into percentage distribution."""
    total_posture = sum(int(breakdown.get(f"{p}_duration_sec", 0)) for p in POSTURE_FIELDS)
    if total_posture == 0:
        return {f"{p}_pct": 0 for p in POSTURE_FIELDS}
    return {
        f"{p}_pct": round(int(breakdown.get(f"{p}_duration_sec", 0)) / total_posture * 100, 1)
        for p in POSTURE_FIELDS
    }


def _aggregate_from_sessions(device_id: str, date: str) -> dict:
    """Fallback: compute daily aggregate on-the-fly from sessions table."""
    response = dynamodb.Table(SESSIONS_TABLE).query(
        KeyConditionExpression=Key("device_id").eq(device_id),
        FilterExpression=Attr("date").eq(date),
    )
    total, poor, alerts = 0, 0, 0
    for s in response.get("Items", []):
        total  += int(s.get("duration_sec", 0))
        poor   += int(s.get("poor_posture_duration_sec", 0))
        alerts += int(s.get("alert_count", 0))
    return {"total_sitting_duration_sec": total,
            "poor_posture_duration_sec": poor,
            "alert_count": alerts}
