import json
from typing import Dict, List, Any
from fastapi import WebSocket

class ConnectionManager:
    def __init__(self):
        self.active_connections: Dict[str, List[WebSocket]] = {}
        self.room_connections: Dict[str, List[WebSocket]] = {}

    def _normalize_key(self, key: str) -> str:
        return str(key).strip().lower()

    async def connect(self, websocket: WebSocket, client_id: str):
        await websocket.accept()
        norm_id = self._normalize_key(client_id)
        if norm_id not in self.active_connections:
            self.active_connections[norm_id] = []
        if websocket not in self.active_connections[norm_id]:
            self.active_connections[norm_id].append(websocket)

    def disconnect(self, websocket: WebSocket, client_id: str):
        norm_id = self._normalize_key(client_id)
        if norm_id in self.active_connections:
            if websocket in self.active_connections[norm_id]:
                self.active_connections[norm_id].remove(websocket)
            if not self.active_connections[norm_id]:
                del self.active_connections[norm_id]

        for room, sockets in list(self.room_connections.items()):
            if websocket in sockets:
                sockets.remove(websocket)
            if not sockets:
                del self.room_connections[room]

    async def join_room(self, websocket: WebSocket, room_key: str):
        norm_room = self._normalize_key(room_key)
        if norm_room not in self.room_connections:
            self.room_connections[norm_room] = []
        if websocket not in self.room_connections[norm_room]:
            self.room_connections[norm_room].append(websocket)

    def _get_matching_targets(self, target_id: str) -> List[WebSocket]:
        norm = self._normalize_key(target_id)
        matched_sockets: List[WebSocket] = []
        
        # Check direct match
        for key, sockets in self.active_connections.items():
            if key == norm:
                matched_sockets.extend(sockets)
            elif key.endswith(f"_{norm}") or norm.endswith(f"_{key}"):
                matched_sockets.extend(sockets)
            elif norm.replace("user_", "").replace("advocate_", "") == key.replace("user_", "").replace("advocate_", ""):
                matched_sockets.extend(sockets)
                
        # Deduplicate
        unique_sockets = []
        for s in matched_sockets:
            if s not in unique_sockets:
                unique_sockets.append(s)
        return unique_sockets

    async def send_personal_message(self, message: Any, client_id: str):
        msg_str = json.dumps(message) if not isinstance(message, str) else message
        targets = self._get_matching_targets(str(client_id))
        for connection in targets:
            try:
                await connection.send_text(msg_str)
            except Exception:
                pass

    async def broadcast_to_room(self, message: Any, room_key: str):
        norm_room = self._normalize_key(room_key)
        if norm_room in self.room_connections:
            msg_str = json.dumps(message) if not isinstance(message, str) else message
            for connection in self.room_connections[norm_room]:
                try:
                    await connection.send_text(msg_str)
                except Exception:
                    pass

    async def broadcast_all(self, message: Any):
        msg_str = json.dumps(message) if not isinstance(message, str) else message
        seen = set()
        for sockets in self.active_connections.values():
            for connection in sockets:
                if connection not in seen:
                    seen.add(connection)
                    try:
                        await connection.send_text(msg_str)
                    except Exception:
                        pass

ws_manager = ConnectionManager()
