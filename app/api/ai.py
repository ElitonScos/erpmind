from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.ai.agent import get_agent
from app.database import get_session
from app.schemas.ai import AskRequest, AskResponse

router = APIRouter(prefix="/ai", tags=["ai"])


@router.post("/ask", response_model=AskResponse)
def ask(body: AskRequest, session: Session = Depends(get_session)):
    """Ask the ERP a natural-language question; the agent calls tools as needed."""
    return get_agent().ask(session, body.question)
