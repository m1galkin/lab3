from fastapi.responses import RedirectResponse
from fastapi import APIRouter, Depends, Response, Request, status, HTTPException
from sqlalchemy.orm import Session
import secrets
from fastapi.security import OAuth2PasswordRequestForm

from app.core.config import settings
from app.core.database import get_db
from app.services.auth_service import AuthService
from app.schemas.auth import MessageResponse
from app.schemas.user import UserLogin, UserCreate, UserProfile
from app.core.dependencies import get_current_user
from app.models.user import User

router = APIRouter(prefix="/auth", tags=["Auth"])

def set_auth_cookies(response: Response, access_token: str, refresh_token: str):
    response.set_cookie(
        key="access_token", value=access_token, httponly=True, samesite="lax", max_age=15 * 60
    )
    response.set_cookie(
        key="refresh_token", value=refresh_token, httponly=True, samesite="lax", max_age=7 * 24 * 60 * 60
    )

def clear_auth_cookies(response: Response):
    response.delete_cookie("access_token", httponly=True, samesite="lax")
    response.delete_cookie("refresh_token", httponly=True, samesite="lax")

@router.post("/register", response_model=MessageResponse, status_code=status.HTTP_201_CREATED)
def register(user_data: UserCreate, response: Response, db: Session = Depends(get_db)):
    service = AuthService(db)
    tokens = service.register(user_data)
    set_auth_cookies(response, tokens.access_token, tokens.refresh_token)
    return {"message": "Пользователь успешно зарегистрирован"}

@router.post("/login")
def login(credentials: OAuth2PasswordRequestForm = Depends(), db: Session = Depends(get_db)):
    service = AuthService(db)
    
    tokens = service.login(credentials.username, credentials.password)
    
    return {
        "access_token": tokens.access_token,
        "refresh_token": tokens.refresh_token,
        "token_type": "bearer"
    }

@router.post("/refresh", response_model=MessageResponse)
def refresh(request: Request, response: Response, db: Session = Depends(get_db)):
    refresh_token = request.cookies.get("refresh_token")
    if not refresh_token:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Refresh token отсутствует")
    
    service = AuthService(db)
    tokens = service.refresh(refresh_token)
    set_auth_cookies(response, tokens.access_token, tokens.refresh_token)
    return {"message": "Токены успешно обновлены"}

@router.post("/logout", response_model=MessageResponse)
def logout(request: Request, response: Response, db: Session = Depends(get_db)):
    refresh_token = request.cookies.get("refresh_token")
    if refresh_token:
        service = AuthService(db)
        service.logout(refresh_token)
    
    clear_auth_cookies(response)
    return {"message": "Успешный выход"}

@router.post("/logout-all", response_model=MessageResponse)
def logout_all(
    response: Response, 
    current_user: User = Depends(get_current_user), 
    db: Session = Depends(get_db)
):
    service = AuthService(db)
    service.logout_all(current_user.id)
    clear_auth_cookies(response)
    return {"message": "Успешный выход со всех устройств"}

@router.get("/whoami", response_model=UserProfile)
def whoami(current_user: User = Depends(get_current_user)):
    return current_user

@router.get("/oauth/yandex")
def yandex_oauth_login():
    """Инициация входа через Яндекс (Генерация ссылки и state)"""
    state = secrets.token_urlsafe(16)
    
    url = (
        f"https://oauth.yandex.ru/authorize"
        f"?response_type=code"
        f"&client_id={settings.YANDEX_CLIENT_ID}"
        f"&redirect_uri={settings.YANDEX_REDIRECT_URI}"
        f"&state={state}"
    )
    
    response = RedirectResponse(url)
    # Сохранение state во временную куку (на 10 минут) для защиты от CSRF
    response.set_cookie(key="oauth_state", value=state, httponly=True, max_age=600)
    return response


@router.get("/oauth/yandex/callback")
def yandex_oauth_callback(
    request: Request,
    code: str,
    state: str,
    db: Session = Depends(get_db)
):
    """Обработка ответа от Яндекса"""
    
    # 1. Проверяем state (защита от CSRF)
    saved_state = request.cookies.get("oauth_state")
    if not saved_state or saved_state != state:
        raise HTTPException(status_code=400, detail="Invalid state parameter (CSRF protection)")
    
    # 2. Вызов сервиса для регистрации/авторизации
    service = AuthService(db)
    tokens = service.yandex_callback(code)
    
    # 3. Перенаправление пользователя на фронтенд (на главную страницу)
    response = RedirectResponse("http://localhost:4200/") 
    
    # 4. Установка куки и удаляние временной куку state
    set_auth_cookies(response, tokens.access_token, tokens.refresh_token)
    response.delete_cookie("oauth_state")
    
    return response