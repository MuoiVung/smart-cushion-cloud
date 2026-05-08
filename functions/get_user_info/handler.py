import json
import boto3

dynamodb = boto3.resource('dynamodb')
table = dynamodb.Table('smart-cushion-users')

def handler(event, context):
    try:
        # Get username from query parameters
        params = event.get('queryStringParameters', {})
        username = params.get('username') if params else None
        
        if not username:
            return response(400, {"message": "Username is required"})

        # Fetch user from DB
        res = table.get_item(Key={'username': username})
        user = res.get('Item')
        
        if not user:
            return response(404, {"message": "User not found"})

        # Return relevant user info
        # We also include last_session_reward so the frontend can show a toast
        return response(200, {
            "username": username,
            "gems": int(user.get('gems', 0)),
            "collection": list(user.get('collection', [])),
            "free_spins": int(user.get('free_spins', 0)),
            "last_session_reward": int(user.get('last_session_reward', 0)),
            "last_session_id": user.get('last_session_id', '')
        })

    except Exception as e:
        print(f"Error: {e}")
        return response(500, {"message": str(e)})

def response(status_code, body):
    return {
        "statusCode": status_code,
        "headers": {
            "Content-Type": "application/json",
            "Access-Control-Allow-Origin": "https://smart-cushion-app.vercel.app",
            "Access-Control-Allow-Methods": "GET,OPTIONS",
            "Access-Control-Allow-Headers": "Content-Type"
        },
        "body": json.dumps(body)
    }
