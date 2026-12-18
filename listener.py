from models.message import Message
import discord
import message_generator


# Runtime config (passed from main thread)
config = None

intents = discord.Intents.default()
intents.message_content = True
client = discord.Client(intents=intents, max_messages=100)

@client.event
async def on_ready():
    print(f'We have logged in as {client.user}')


@client.event
async def on_message(message):
    if message.author == client.user:
        return
    elif message.content.startswith('$') and (len(message.content)) > config['max_bot_query_length']:
        await message.channel.send("Your message is too long.")
    elif message.content.startswith('$price '):
        symbol = message.content.split('$price ', 1)[1]
        info = message_generator.get_price_info_msg(str(symbol).upper().strip())
        await message.channel.send(info)
    elif message.content.startswith(client.user.mention):
        history = _get_message_history(message)
        response = message_generator.get_chat_response_msg(history)[:1900]
        if message.author.mention not in response:
            response = f"{message.author.mention} {response}"
        await message.channel.send(response)
    elif message.content.startswith('$val '):
        symbol = message.content.split('$val ', 1)[1]
        response = message_generator.get_valuation_metrics_msg(symbol)
        await message.channel.send(response)

def start(c):
    global config
    config = c
    message_generator.config = c
    print('Starting discord listener')
    global client
    client.run(config['discord_token'])

def _get_message_history(current_message: discord.Message, limit: int = 10) -> list[Message]:
    relevant = [msg for msg in client.cached_messages if _is_relevant_history(msg, current_message)]
    return [Message(
        sender=msg.author.display_name,
        content=msg.content.replace(f"{client.user.mention} ", "").replace(f"{current_message.author.mention} ", ""),
        timestamp=msg.created_at,
        is_user=msg.author.id != client.user.id,
    ) for msg in relevant[-limit:]]

def _is_relevant_history(msg: discord.Message, current_message: discord.Message)-> bool:
    if msg.content.startswith(client.user.mention) and msg.channel.id == current_message.channel.id:
        return True
    elif msg.author.name == client.user.name and msg.content.startswith(f'{current_message.author.mention}'):
        return True
    else:
        return False