from fastapi import APIRouter, Depends, status
from sqlalchemy.orm import Session
from uuid import UUID
from app.core.dependencies import get_current_user

from app.core.database import get_db
from app.core.exceptions import NotFoundException
from app.services.boardgame_service import BoardGameService
from app.schemas.boardgame import BoardGameCreate, BoardGameUpdate, BoardGameResponse
from app.schemas.pagination import PaginationParams, PaginatedResponse
from app.core.dependencies import get_current_user
from app.models.user import User

router = APIRouter(prefix="/boardgames", tags=["Board Games"])
service = BoardGameService()

@router.get("/", response_model=PaginatedResponse[BoardGameResponse])
def get_all(params: PaginationParams = Depends(), db: Session = Depends(get_db)):
    items, total = service.get_all(db, params)
    return PaginatedResponse.create(
        data=items, 
        total=total, 
        page=params.page, 
        limit=params.limit
    )

@router.get("/{game_id}", response_model=BoardGameResponse)
def get_by_id(game_id: UUID, db: Session = Depends(get_db)):
    try:
        return service.get_by_id(db, game_id)
    except ValueError:
        raise NotFoundException("Игра не найдена")

@router.post("/", response_model=BoardGameResponse, status_code=status.HTTP_201_CREATED)
def create(
    game_data: BoardGameCreate, 
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user) # Защита!
):
    return service.create(db, game_data, current_user.id)

@router.put("/{game_id}", response_model=BoardGameResponse)
def update(
    game_id: UUID, 
    game_data: BoardGameUpdate, 
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user) # Защита!
):
    try:
        return service.update(db, game_id, game_data, current_user.id)
    except ValueError:
        raise NotFoundException("Игра не найдена")

@router.patch("/{game_id}", response_model=BoardGameResponse)
def partial_update(
    game_id: UUID, 
    game_data: BoardGameUpdate, 
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user) 
):
    try:
        return service.update(db, game_id, game_data, current_user.id)
    except ValueError:
        raise NotFoundException("Игра не найдена")

@router.delete("/{boardgame_id}")
def delete_boardgame(
    boardgame_id: UUID, 
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user) 
):
    service = BoardGameService() 
    
    service.soft_delete(db, boardgame_id, current_user.id) 
    
    return {"message": "Игра успешно удалена"}