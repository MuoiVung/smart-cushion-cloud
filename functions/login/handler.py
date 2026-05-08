import json
import boto3
import datetime
from boto3.dynamodb.conditions import Key

dynamodb = boto3.resource('dynamodb')
table = dynamodb.Table('smart-cushion-users')

def handler(event, context):
    """
    Xác thực người dùng từ DynamoDB.
    Tài khoản mặc định: smartcushion / smartcushion
    """
    try:
        body = json.loads(event.get('body', '{}'))
        username = body.get('username')
        password = body.get('password')

        if not username or not password:
            return response(400, {"message": "Username and password are required"})

        # Truy vấn user từ DynamoDB - Boto3 uses 'Item' (capitalized)
        res = table.get_item(Key={'username': username})
        user = res.get('Item')

        # Fallback cho smartcushion nếu chưa có trong DB
        if not user and username == 'smartcushion' and password == 'smartcushion':
            user = {
                "username": "smartcushion", 
                "role": "admin",
                "gems": 0,
                "collection": [],
                "free_spins": 0,
                "last_spin_date": ""
            }

        if not user:
            return response(401, {"message": "Invalid credentials"})

        # Simple password check (assuming password is same as username for this demo)
        # In real app, use hashing!
        if password != username and username != 'smartcushion':
             return response(401, {"message": "Invalid credentials"})

        today = datetime.date.today().isoformat()
        
        # Reset free spins if it's a new day
        last_date = user.get('last_spin_date', '')
        free_spins = int(user.get('free_spins', 0))
        
        if last_date != today:
            free_spins = 10
            # Update DB
            user['free_spins'] = free_spins
            user['last_spin_date'] = today
            table.put_item(Item=user)

        return response(200, {
            "message": "Login successful",
            "user": {
                "username": username, 
                "role": user.get('role', 'user'),
                "gems": int(user.get('gems', 0)),
                "collection": list(user.get('collection', [])),
                "free_spins": int(free_spins)
            }
        })

    except Exception as e:
        print(f"Login Error: {e}")
        return response(500, {"message": "Internal server error"})

def response(status_code, body):
    return {
        "statusCode": status_code,
        "headers": {
            "Content-Type": "application/json",
            "Access-Control-Allow-Origin": "https://smart-cushion-app.vercel.app",
            "Access-Control-Allow-Methods": "POST,OPTIONS",
            "Access-Control-Allow-Headers": "Content-Type"
        },
        "body": json.dumps(body)
    }
