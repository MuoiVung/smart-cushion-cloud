import json
import boto3
import random
from boto3.dynamodb.conditions import Key

dynamodb = boto3.resource('dynamodb')
table = dynamodb.Table('smart-cushion-users')

# 9 Authentic Shop Sticker IDs from SpineyStickers.tsx
STICKERS = {
    'R': ['slouch', 'bandage', 'tired', 'sparkles'],
    'SR': ['running', 'dumbbell', 'sleeping'],
    'SSR': ['crown', 'flex']
}

def handler(event, context):
    try:
        body = json.loads(event.get('body', '{}'))
        username = body.get('username')
        
        print(f"Rolling for user: {username}")
        
        if not username:
            return response(400, {"message": "Username is required"})

        # 1. Fetch user from DB - Boto3 uses 'Item' (capitalized)
        res = table.get_item(Key={'username': username})
        user = res.get('Item') 
        
        # Fallback for the initial admin user if not in DB yet
        if not user and username == 'smartcushion':
            user = {
                'username': 'smartcushion',
                'gems': 500,
                'free_spins': 10,
                'collection': []
            }
            print("Using fallback for smartcushion")

        if not user:
            print(f"User {username} not found in DB")
            return response(404, {"message": f"User {username} not found"})

        # Ensure types are correct
        gems = int(user.get('gems', 0))
        free_spins = int(user.get('free_spins', 0))
        collection = list(user.get('collection', []))

        # 2. Check payment
        if free_spins > 0:
            free_spins -= 1
            print(f"Used free spin. Remaining: {free_spins}")
        elif gems >= 10:
            gems -= 10
            print(f"Used 10 gems. Remaining: {gems}")
        else:
            return response(400, {"message": "Not enough Gems or Free Spins"})

        # 3. Roll logic
        rand = random.random()
        if rand < 0.75:
            rarity = 'R'
        elif rand < 0.95:
            rarity = 'SR'
        else:
            rarity = 'SSR'
            
        sticker_id = random.choice(STICKERS[rarity])
        is_new = sticker_id not in collection
        
        if is_new:
            collection.append(sticker_id)
            print(f"New sticker unlocked: {sticker_id}")
        else:
            print(f"Duplicate sticker: {sticker_id}")

        # 4. Update DB
        table.put_item(Item={
            'username': username,
            'gems': gems,
            'free_spins': free_spins,
            'collection': collection,
            'role': user.get('role', 'user'),
            'last_spin_date': user.get('last_spin_date', '')
        })
        
        return response(200, {
            'item': sticker_id,
            'rarity': rarity,
            'isNew': is_new,
            'gemsRemaining': gems,
            'collection': collection,
            'freeSpinsRemaining': free_spins
        })

    except Exception as e:
        print(f"Gacha Error: {e}")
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
