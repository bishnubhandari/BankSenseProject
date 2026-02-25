from typing import Dict, List, Any
from fastapi import WebSocket
import logging

logger = logging.getLogger(__name__)

class ConnectionManager:
    def __init__(self):
        # session_id -> WebSocket
        self.active_user_connections: Dict[str, WebSocket] = {}
        # bank_id -> List[WebSocket]
        self.active_agent_connections: Dict[int, List[WebSocket]] = {}

    async def connect_user(self, session_id: str, websocket: WebSocket):
        await websocket.accept()
        self.active_user_connections[session_id] = websocket
        logger.info(f"User connected: {session_id}")

    def disconnect_user(self, session_id: str):
        if session_id in self.active_user_connections:
            del self.active_user_connections[session_id]
            logger.info(f"User disconnected: {session_id}")

    async def connect_agent(self, bank_id: int, websocket: WebSocket):
        await websocket.accept()
        if bank_id not in self.active_agent_connections:
            self.active_agent_connections[bank_id] = []
        self.active_agent_connections[bank_id].append(websocket)
        logger.info(f"Agent connected to bank: {bank_id}")

    def disconnect_agent(self, bank_id: int, websocket: WebSocket):
        if bank_id in self.active_agent_connections:
            if websocket in self.active_agent_connections[bank_id]:
                self.active_agent_connections[bank_id].remove(websocket)
                logger.info(f"Agent disconnected from bank: {bank_id}")

    async def send_personal_message_to_user(self, message: dict, session_id: str):
        if session_id in self.active_user_connections:
            try:
                await self.active_user_connections[session_id].send_json(message)
            except Exception as e:
                logger.error(f"Error sending message to user {session_id}: {e}")
                # Potentially disconnect?
        else:
             logger.warning(f"User {session_id} NOT FOUND in active connections.")

    async def broadcast_to_agents(self, message: dict, bank_id: int):
        if bank_id in self.active_agent_connections:
            # Iterate over a copy to avoid modification during iteration if we remove inside
            for connection in self.active_agent_connections[bank_id][:]:
                try:
                    await connection.send_json(message)
                except Exception as e:
                    logger.error(f"Error broadcasting to agent: {e}")
                    # Remove dead connections
                    # self.active_agent_connections[bank_id].remove(connection)

manager = ConnectionManager()
