from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from app.core.database import get_db
from app.auth.auth_handler import get_current_user
from app.models.user import User
from app.models.client import Client
from app.models.crm import CRMNote
from app.schemas.crm import ClientCreate, ClientUpdate, ClientOut, CRMNoteCreate, CRMNoteOut
from typing import List

router = APIRouter(prefix="/crm", tags=["Client CRM"])

# Client Endpoints
@router.post("/clients", response_model=ClientOut)
def create_client(
    client_in: ClientCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    # Billing constraint: Free users can only save up to 5 CRM clients
    if current_user.role == "user":
        clients_count = db.query(Client).filter(Client.user_id == current_user.id).count()
        if clients_count >= 5:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Subscription limit reached. Free plans are restricted to 5 saved clients. Please upgrade to Pro/Agency."
            )

    client = Client(
        user_id=current_user.id,
        name=client_in.name,
        email=client_in.email,
        phone=client_in.phone,
        company=client_in.company,
        status=client_in.status or "lead",
        notes=client_in.notes
    )
    db.add(client)
    db.commit()
    db.refresh(client)
    return client


@router.get("/clients", response_model=List[ClientOut])
def list_clients(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """
    Lists all CRM clients for the user.
    """
    return db.query(Client).filter(Client.user_id == current_user.id).order_by(Client.created_at.desc()).all()


@router.get("/clients/{client_id}", response_model=ClientOut)
def get_client(
    client_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """
    Retrieves detailed info for a specific client.
    """
    client = db.query(Client).filter(Client.id == client_id, Client.user_id == current_user.id).first()
    if not client:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Client not found."
        )
    return client


@router.put("/clients/{client_id}", response_model=ClientOut)
def update_client(
    client_id: int,
    client_in: ClientUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """
    Updates client parameters (e.g. email, phone, sales status).
    """
    client = db.query(Client).filter(Client.id == client_id, Client.user_id == current_user.id).first()
    if not client:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Client not found."
        )
        
    for field, value in client_in.model_dump(exclude_unset=True).items():
        setattr(client, field, value)
        
    db.commit()
    db.refresh(client)
    return client


@router.delete("/clients/{client_id}")
def delete_client(
    client_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """
    Removes a client from CRM.
    """
    client = db.query(Client).filter(Client.id == client_id, Client.user_id == current_user.id).first()
    if not client:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Client not found."
        )
    db.delete(client)
    db.commit()
    return {"detail": "Client deleted successfully."}


# CRM Note / Event Endpoints
@router.post("/notes", response_model=CRMNoteOut)
def create_crm_note(
    note_in: CRMNoteCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """
    Creates a new logged event (invoice, project, followup, meeting note) for a client.
    """
    # Verify client ownership
    client = db.query(Client).filter(Client.id == note_in.client_id, Client.user_id == current_user.id).first()
    if not client:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Client not found or access denied."
        )

    db_note = CRMNote(
        client_id=note_in.client_id,
        note_type=note_in.note_type,
        content=note_in.content,
        invoice_amount=note_in.invoice_amount,
        project_name=note_in.project_name,
        status=note_in.status,
        follow_up_date=note_in.follow_up_date
    )
    db.add(db_note)
    db.commit()
    db.refresh(db_note)
    return db_note


@router.get("/notes/{client_id}", response_model=List[CRMNoteOut])
def get_client_notes(
    client_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """
    Fetches the history stream of logs/notes for a client.
    """
    client = db.query(Client).filter(Client.id == client_id, Client.user_id == current_user.id).first()
    if not client:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Client not found."
        )
    return db.query(CRMNote).filter(CRMNote.client_id == client_id).order_by(CRMNote.created_at.desc()).all()


import uuid

@router.post("/clients/{client_id}/generate-token", response_model=ClientOut)
def generate_client_portal_token(
    client_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """
    Generates a secure unique portal access token for a client to log in seamlessly.
    """
    client = db.query(Client).filter(Client.id == client_id, Client.user_id == current_user.id).first()
    if not client:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Client not found."
        )

    client.portal_token = str(uuid.uuid4())
    db.commit()
    db.refresh(client)
    return client
