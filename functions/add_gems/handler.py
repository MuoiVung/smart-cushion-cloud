import json
import boto3

dynamodb = boto3.resource('dynamodb')
table = dynamodb.Table('smart-cushion-users')

def handler(event, context):
    try:
        body = json.loads(event.get('body', '{}'))
        username = body.get('username')
        duration_min = float(body.get('duration_min', 0))
        accuracy = float(body.get('accuracy', 0))
        
        if not username:
            return response(400, {"message": "Username is required"})

        # Công thức: Gems = Phút * (Accuracy/100) * 5
        earned = int(duration_min * (accuracy / 100.0) * 5.0)
        if earned < 1 and duration_min > 0 and accuracy > 50:
            earned = 1 # Minimum 1 gem for a decent short session

        # Cập nhật DynamoDB
        res = table.update_item(
            Key={'username': username},
            UpdateExpression="set gems = if_not_exists(gems, :start) + :inc",
            ExpressionAttributeValues={
                ':inc': earned,
                ':start': 0
            },
            ReturnValues="UPDATED_NEW"
        )

        return response(200, {
            "earned": earned,
            "totalGems": int(res['Attributes']['gems'])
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
            "Access-Control-Allow-Methods": "POST,OPTIONS",
            "Access-Control-Allow-Headers": "Content-Type"
        },
        "body": json.dumps(body)
    }
