import asyncio
import json
import os
import websockets

rooms = {}

async def handler(websocket):
    device_id = None
    role = None
    try:
        async for message in websocket:
            if isinstance(message, str):
                data = json.loads(message)
                msg_type = data.get("type")

                if msg_type == "register":
                    # ID और Password को हमेशा String में बदलें और फालतू स्पेस हटाएं
                    device_id = str(data.get("id", "")).strip()
                    password = str(data.get("pass", "")).strip()
                    role = str(data.get("role", "")).strip()

                    if role == "host":
                        rooms[device_id] = {
                            "pass": password,
                            "host": websocket,
                            "controller": None
                        }
                        print(f"Host registered: {device_id}")
                        await websocket.send(json.dumps({"type": "status", "msg": "Waiting"}))

                    elif role == "controller":
                        room = rooms.get(device_id)
                        if room and room["pass"] == password and room["host"]:
                            room["controller"] = websocket
                            print(f"Controller paired with: {device_id}")
                            await websocket.send(json.dumps({"type": "paired"}))
                            await room["host"].send(json.dumps({"type": "paired"}))
                        else:
                            print(f"Failed login attempt for ID: {device_id}")
                            await websocket.send(json.dumps({"type": "error", "msg": "Host Offline or Invalid ID/Pass"}))

                elif msg_type == "ping":
                    # कनेक्शन जिंदा रखने के लिए
                    await websocket.send(json.dumps({"type": "pong"}))

                else:
                    room = rooms.get(device_id)
                    if room and role == "controller" and room["host"]:
                        await room["host"].send(message)

            elif isinstance(message, bytes):
                room = rooms.get(device_id)
                if room and role == "host" and room["controller"]:
                    await room["controller"].send(message)

    except websockets.exceptions.ConnectionClosed:
        print(f"Connection closed for {role}: {device_id}")
    finally:
        if device_id and device_id in rooms:
            if role == "host" and rooms[device_id]["host"] == websocket:
                del rooms[device_id]
                print(f"Room deleted: {device_id}")
            elif role == "controller" and rooms[device_id]["controller"] == websocket:
                rooms[device_id]["controller"] = None

async def main():
    port = int(os.environ.get("PORT", 8765))
    # ping_interval और ping_timeout जोड़ने से Render कनेक्शन जल्दी नहीं टूटेगा
    async with websockets.serve(
        handler, 
        "0.0.0.0", 
        port, 
        max_size=2**22,
        ping_interval=20,
        ping_timeout=20
    ):
        print(f"Server running on port {port}")
        await asyncio.Future()

if __name__ == "__main__":
    asyncio.run(main())

