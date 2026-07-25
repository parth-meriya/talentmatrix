from fastapi import APIRouter, Depends, HTTPException, WebSocket, WebSocketDisconnect, status
from sqlalchemy.orm import Session
from sqlalchemy import or_, and_
from typing import List, Dict, Any, Optional
from datetime import datetime, timezone

from app.core.database import get_db
from app.auth.auth_bearer import get_current_user
from app.models.user import User
from app.models.enterprise import ChatMessage
from app.schemas.enterprise_schema import ChatMessageCreate, ChatMessageOut
from app.core.websocket_manager import ws_manager

router = APIRouter(prefix="/chat", tags=["Real-Time Messaging"])


@router.get("/conversations", response_model=List[Dict[str, Any]])
def get_user_conversations(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Returns list of active conversation partners for the current user.
    """
    messages = db.query(ChatMessage).filter(
        or_(ChatMessage.sender_user_id == current_user.id, ChatMessage.receiver_user_id == current_user.id)
    ).order_by(ChatMessage.created_at.desc()).all()

    seen_partner_ids = set()
    conversations = []

    for msg in messages:
        partner_id = msg.receiver_user_id if msg.sender_user_id == current_user.id else msg.sender_user_id
        if partner_id in seen_partner_ids:
            continue
        seen_partner_ids.add(partner_id)

        partner = db.query(User).filter(User.id == partner_id).first()
        if not partner:
            continue

        unread = db.query(ChatMessage).filter(
            ChatMessage.sender_user_id == partner_id,
            ChatMessage.receiver_user_id == current_user.id,
            ChatMessage.is_read == False
        ).count()

        conversations.append({
            "partner_user_id": partner.id,
            "partner_email": partner.email,
            "partner_role": partner.role,
            "last_message": msg.message_text,
            "last_message_at": msg.created_at,
            "unread_count": unread
        })

    return conversations


@router.get("/messages/{partner_user_id}", response_model=List[ChatMessageOut])
def get_chat_history(
    partner_user_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Retrieves message history between current user and a target conversation partner.
    """
    messages = db.query(ChatMessage).filter(
        or_(
            and_(ChatMessage.sender_user_id == current_user.id, ChatMessage.receiver_user_id == partner_user_id),
            and_(ChatMessage.sender_user_id == partner_user_id, ChatMessage.receiver_user_id == current_user.id)
        )
    ).order_by(ChatMessage.created_at.asc()).all()

    # Mark as read
    db.query(ChatMessage).filter(
        ChatMessage.sender_user_id == partner_user_id,
        ChatMessage.receiver_user_id == current_user.id,
        ChatMessage.is_read == False
    ).update({"is_read": True, "read_at": datetime.now(timezone.utc)})
    db.commit()

    res = []
    for m in messages:
        s_user = db.query(User).filter(User.id == m.sender_user_id).first()
        r_user = db.query(User).filter(User.id == m.receiver_user_id).first()
        res.append(ChatMessageOut(
            id=m.id,
            sender_user_id=m.sender_user_id,
            sender_name=s_user.email if s_user else "User",
            receiver_user_id=m.receiver_user_id,
            receiver_name=r_user.email if r_user else "User",
            message_text=m.message_text,
            attachment_url=m.attachment_url,
            attachment_type=m.attachment_type,
            is_read=m.is_read,
            created_at=m.created_at
        ))

    return res


@router.post("/send", response_model=ChatMessageOut)
async def send_chat_message(
    msg_in: ChatMessageCreate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Sends a real-time message to another user with optional attachments (resumes, interview links).
    """
    receiver = db.query(User).filter(User.id == msg_in.receiver_user_id).first()
    if not receiver:
        raise HTTPException(status_code=404, detail="Recipient user not found.")

    msg = ChatMessage(
        sender_user_id=current_user.id,
        receiver_user_id=msg_in.receiver_user_id,
        message_text=msg_in.message_text,
        attachment_url=msg_in.attachment_url,
        attachment_type=msg_in.attachment_type
    )
    db.add(msg)
    db.commit()
    db.refresh(msg)

    out = ChatMessageOut(
        id=msg.id,
        sender_user_id=msg.sender_user_id,
        sender_name=current_user.email,
        receiver_user_id=msg.receiver_user_id,
        receiver_name=receiver.email,
        message_text=msg.message_text,
        attachment_url=msg.attachment_url,
        attachment_type=msg.attachment_type,
        is_read=msg.is_read,
        created_at=msg.created_at
    )

    # Broadcast over WebSocket if active connection exists
    await ws_manager.send_personal_message(out.model_dump(mode="json"), msg_in.receiver_user_id)

    return out


@router.websocket("/ws/{user_id}")
async def websocket_endpoint(websocket: WebSocket, user_id: int):
    await ws_manager.connect(user_id, websocket)
    try:
        while True:
            data = await websocket.receive_json()
            # Echo heartbeat or custom typing status
            await websocket.send_json({"type": "ack", "status": "received", "data": data})
    except WebSocketDisconnect:
        ws_manager.disconnect(user_id, websocket)
