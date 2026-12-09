import logging

from fastapi import APIRouter, WebSocket, WebSocketDisconnect

logger = logging.getLogger(__name__)

router = APIRouter()


@router.websocket("/ws/alerts")
async def alerts_websocket(websocket: WebSocket):
    manager = websocket.app.state.alert_ws_manager

    await manager.connect(websocket)

    try:
        while True:
            # Attend les messages du client.
            # La réception permet également de détecter sa déconnexion.
            await websocket.receive_text()

    except WebSocketDisconnect:
        manager.disconnect(websocket)

    except Exception:
        logger.exception("Erreur pendant la connexion WebSocket.")
        manager.disconnect(websocket)