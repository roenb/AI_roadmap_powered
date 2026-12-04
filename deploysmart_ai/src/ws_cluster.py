from typing import List
from fastapi import WebSocket
from starlette.websockets import WebSocketState

class Cluster:
  def __init__(self):
    self.nodes: List[WebSocket] = []

  async def join(self, ws: WebSocket):
    self.nodes.append(ws)

  async def leave(self, ws: WebSocket):
    if ws in self.nodes:
      self.nodes.remove(ws)

  async def broadcast(self, msg: str):
    for node in self.nodes:
      try:
        await node.send_text(msg)
      except:
        pass

  async def cleanup_disconnected(self):
    self.nodes = [node for node in self.nodes if node.client_state != WebSocketState.DISCONNECTED]
