import json
from fastapi import APIRouter, WebSocket, WebSocketDisconnect
from app.websockets.connection_manager import ws_manager

ws_router = APIRouter()

@ws_router.websocket("/ws/{client_id}")
async def websocket_endpoint(websocket: WebSocket, client_id: str):
    await ws_manager.connect(websocket, client_id)
    try:
        while True:
            data = await websocket.receive_text()
            try:
                payload = json.loads(data)
                target = payload.get("recipient_id") or payload.get("target_id")
                if target:
                    await ws_manager.send_personal_message(payload, str(target))
                else:
                    await ws_manager.send_personal_message(payload, client_id)
            except Exception:
                await ws_manager.send_personal_message({"message": data}, client_id)
    except WebSocketDisconnect:
        ws_manager.disconnect(websocket, client_id)

@ws_router.websocket("/ws/chat/{conv_key}/{client_id}")
async def websocket_chat_room(websocket: WebSocket, conv_key: str, client_id: str):
    await ws_manager.connect(websocket, client_id)
    await ws_manager.join_room(websocket, conv_key)
    try:
        while True:
            data = await websocket.receive_text()
            try:
                payload = json.loads(data)
                await ws_manager.broadcast_to_room(payload, conv_key)
            except Exception:
                await ws_manager.broadcast_to_room({"text": data, "sender_id": client_id}, conv_key)
    except WebSocketDisconnect:
        ws_manager.disconnect(websocket, client_id)
