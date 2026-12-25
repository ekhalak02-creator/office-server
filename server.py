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
                    device_id = data.get("id")
                    password = data.get("pass")
                    role = data.get("role")

                    if role == "host":
                        rooms[device_id] = {
                            "pass": password,
                            "host": websocket,
                            "controller": None
                        }
                        await websocket.send(json.dumps({"type": "status", "msg": "Waiting"}))

                    elif role == "controller":
                        room = rooms.get(device_id)
                        if room and room["pass"] == password and room["host"]:
                            room["controller"] = websocket
                            await websocket.send(json.dumps({"type": "paired"}))
                            await room["host"].send(json.dumps({"type": "paired"}))
                        else:
                            await websocket.send(json.dumps({"type": "error", "msg": "Invalid ID or Password"}))

                else:
                    room = rooms.get(device_id)
                    if room and role == "controller" and room["host"]:
                        await room["host"].send(message)

            elif isinstance(message, bytes):
                room = rooms.get(device_id)
                if room and role == "host" and room["controller"]:
                    await room["controller"].send(message)

    except websockets.exceptions.ConnectionClosed:
        pass
    finally:
        if device_id and device_id in rooms:
            if role == "host":
                del rooms[device_id]
            elif role == "controller" and rooms[device_id]["controller"] == websocket:
                rooms[device_id]["controller"] = None

async def main():
    port = int(os.environ.get("PORT", 8765))
    async with websockets.serve(handler, "0.0.0.0", port, max_size=2**22):
        print(f"Server running on port {port}")
        await asyncio.Future()

if __name__ == "__main__":
    asyncio.run(main())
