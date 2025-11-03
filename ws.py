"""
Websocket Test Code
1. Whenever client connects they will recieve a greeting like "Hello Client 1"
2. Client 1 and 2 can chat among themselves (private)
3. Client 3 broadcasts anything they send to everyone

Testing done with postman
"""

from fastapi import FastAPI, WebSocket, WebSocketDisconnect
from typing import Dict, Set

app = FastAPI(title="Websocket test")

class ConnectionManager:
    def __init__(self):
        self.active: Dict[int, WebSocket] = {}    # Saving all the client_id and their ws object in Hash
        self.next_id: int = 1                     # Counter
        self.peers: Set[int] = set()              # like a seperate chat room

    async def connect(self, ws: WebSocket):
        await ws.accept()
        client_id = self.next_id
        self.next_id +=1
        self.active[client_id] = ws

        role = "peer" if len(self.peers) < 2 else "broadcast"
        if role == "peer":
            self.peers.add(client_id)

        await ws.send_text(f"Hello {client_id}")
        await ws.send_text(f"your role: {role}")
        if role == 'peer' and len(self.peers) == 1:
            await ws.send_text("Wating for another peer to join...")

        if role == 'peer' and len(self.peers) == 2:
            other = self.other_peer(client_id)
            if other and other in self.active:
                await self.active[other].send_text("Peer connected. You can chat privately now")
                await ws.send_text("peer connected. you can chat privately now")

        if role == "broadcast":
            await ws.send_text("You are in broadcast mode")

        return client_id, role
    
    def disconnect(self, client_id:int):
        self.active.pop(client_id, None)
        if client_id in self.peers:
            self.peers.remove(client_id)

    def other_peer(self, client_id:int):
        if client_id not in self.peers or len(self.peers) < 2:
            return None
        
        for pid in self.peers:
            if pid != client_id:
                return pid
            
        return None
    
    async def send_to(self, target_id: int, msg: str):
        ws_object = self.active.get(target_id)
        if ws_object:
            await ws_object.send_text(msg)

    async def broadcast(self, msg: str):
        for cid, ws_obj in self.active.items():
            try:
                await ws_obj.send_text(msg)

            except Exception:
                pass

manager = ConnectionManager()

@app.websocket("/ws")
async def websocket_endpoint(ws: WebSocket):
    client_id, role = await manager.connect(ws)
    try:
        while True:
            msg = await ws.receive_text()
            if role == 'peer':
                other = manager.other_peer(client_id)
                if other not in manager.active and other is None:
                    await ws.send_text("No peer available")

                else:
                    await manager.send_to(other, msg)

            else: #broadcast
                await manager.broadcast(msg)

    except WebSocketDisconnect:
        manager.disconnect(client_id)
        if role == 'peer':
            other = manager.other_peer(client_id)

            remianing_peer = None
            for pid in list(manager.peers):
                if pid in manager.active:
                    remianing_peer = pid
            
            if remianing_peer:
                try:
                    await manager.send_to(remianing_peer, f"peer {client_id} disconnected")
                except Exception:
                    pass



        
