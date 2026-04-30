"""
Lambda: getSessions
REST API: GET /sessions?device_id=cushion-01&from=2024-01-01&to=2024-01-31
Returns list of session records from DynamoDB.
"""
import json
import boto3
import logging
from boto3.dynamodb.conditions import Key, Attr

logger = logging.getLogger()
logger.setLevel(logging.INFO)

dynamodb = boto3.resource("dynamodb")
SESSIONS_TABLE = "smart-cushion-sessions"

CORS = {
    "Access-Control-Allow-Origin":  "*",
    "Access-Control-Allow-Headers": "Content-Type,X-Api-Key",
    "Content-Type":                 "application/json",
}


def handler(event, context):
    params    = event.get("queryStringParameters") or {}
    device_id = params.get("device_id", "cushion-01")
    from_date = params.get("from", "2020-01-01")
    to_date   = params.get("to",   "2099-12-31")

    logger.info("getSessions device=%s from=%s to=%s", device_id, from_date, to_date)

    table = dynamodb.Table(SESSIONS_TABLE)
    response = table.query(
        KeyConditionExpression=Key("device_id").eq(device_id),
        FilterExpression=Attr("date").between(from_date, to_date),
    )

    sessions = [
        {
            "session_id":                s.get("session_id", ""),
            "start_time_iso":            s.get("start_time_iso", ""),
            "end_time_iso":              s.get("end_time_iso", ""),
            "duration_sec":              int(s.get("duration_sec", 0)),
            "poor_posture_duration_sec": int(s.get("poor_posture_duration_sec", 0)),
            "alert_count":              int(s.get("alert_count", 0)),
        }
        for s in response.get("Items", [])
    ]
    sessions.sort(key=lambda x: x["start_time_iso"])

    return {
        "statusCode": 200,
        "headers":    CORS,
        "body":       json.dumps({
            "schema_version": "1.0",
            "device_id":      device_id,
            "sessions":       sessions,
        }),
    }
