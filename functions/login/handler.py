import json
import boto3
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

        # Truy vấn user từ DynamoDB
        res = table.get_item(Key={'username': username})
        user = res.get('item')

        # Nếu chưa có user nào (lần đầu chạy), cho phép smartcushion/smartcushion
        if not user and username == 'smartcushion' and password == 'smartcushion':
            return response(200, {
                "message": "Login successful (Initial Admin)",
                "user": {
                    "username": "smartcushion", 
                    "role": "admin",
                    "gems": 500,
                    "collection": [],
                    "free_spins": 10
                }
            })

        import datetime
        today = datetime.date.today().isoformat()
        
        # Reset free spins if it's a new day
        last_date = user.get('last_spin_date', '')
        free_spins = int(user.get('free_spins', 0))
        
        if last_date != today:
            free_spins = 10
            # Update DB immediately so it's consistent
            table.update_item(
                Key={'username': username},
                UpdateExpression="set free_spins = :fs, last_spin_date = :ld",
                ExpressionAttributeValues={':fs': free_spins, ':ld': today}
            )

        return response(200, {
            "message": "Login successful",
            "user": {
                "username": username, 
                "role": user.get('role', 'user'),
                "gems": user.get('gems', 0),
                "collection": user.get('collection', []),
                "free_spins": free_spins
            }
        })

        return response(401, {"message": "Invalid credentials"})

    except Exception as e:
        print(f"Error: {e}")
        return response(500, {"message": "Internal server error"})

def response(status_code, body):
    return {
        "statusCode": status_code,
        "headers": {
            "Content-Type": "application/json",
            "Access-Control-Allow-Origin": "*",
            "Access-Control-Allow-Methods": "POST,OPTIONS",
            "Access-Control-Allow-Headers": "Content-Type"
        },
        "body": json.dumps(body)
    }
