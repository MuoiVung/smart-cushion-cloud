import json
import boto3
import random

dynamodb = boto3.resource('dynamodb')
table = dynamodb.Table('smart-cushion-users')

# Định nghĩa các bậc Sticker
STICKERS = {
    'R': [
        'Basic Happy', 'Basic Neutral', 'Basic Sad', 'Sleepy', 
        'Hungry', 'Cool', 'Angry', 'Blushing'
    ],
    'SR': [
        'Hot Spring', 'Chef', 'Gamer', 'Wizard', 'Detective'
    ],
    'SSR': [
        'Flex', 'Astronaut', 'King'
    ]
}

def handler(event, context):
    try:
        body = json.loads(event.get('body', '{}'))
        username = body.get('username')
        
        if not username:
            return response(400, {"message": "Username is required"})

        # Lấy thông tin user
        res = table.get_item(Key={'username': username})
        user = res.get('Item')

        if not user:
            return response(404, {"message": "User not found"})

        gems = int(user.get('gems', 0))
        collection = user.get('collection', [])
        free_spins = int(user.get('free_spins', 0))
        last_date = user.get('last_spin_date', '')
        
        import datetime
        today = datetime.date.today().isoformat()

        # Reset free spins if it's a new day
        if last_date != today:
            free_spins = 10
            last_date = today

        # Determine cost
        cost = 0
        if free_spins > 0:
            free_spins -= 1
            cost = 0
        else:
            cost = 10
            if gems < cost:
                return response(400, {"message": "Not enough gems!"})

        # Logic Quay Gacha
        roll = random.random() * 100
        if roll < 5: # 5% SSR
            rarity = 'SSR'
        elif roll < 25: # 20% SR (5 + 20)
            rarity = 'SR'
        else: # 75% R
            rarity = 'R'

        item = random.choice(STICKERS[rarity])
        is_new = item not in collection

        if is_new:
            collection.append(item)

        # Cập nhật DynamoDB
        table.update_item(
            Key={'username': username},
            UpdateExpression="set gems = gems - :cost, collection = :coll, free_spins = :fs, last_spin_date = :ld",
            ExpressionAttributeValues={
                ':cost': cost,
                ':coll': collection,
                ':fs': free_spins,
                ':ld': last_date
            }
        )

        return response(200, {
            "item": item,
            "rarity": rarity,
            "isNew": is_new,
            "gemsRemaining": gems - cost,
            "freeSpinsRemaining": free_spins,
            "collection": collection
        })

    except Exception as e:
        print(f"Error: {e}")
        return response(500, {"message": str(e)})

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
