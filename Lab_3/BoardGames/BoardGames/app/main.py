from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from app.core.config import settings
from app.core.database import create_tables

from app.routers.boardgames import router as boardgames_router
from app.routers.auth import router as auth_router

print("🚀 === ПРИЛОЖЕНИЕ ЗАПУСКАЕТСЯ ===")
create_tables()
print("✅ Инициализация завершена!")

app = FastAPI(
    title="BoardGames API - Лабораторная №3",
    description="REST API с JWT + OAuth2",
    version="1.0.0"
)

app.add_middleware(
    CORSMiddleware,
    #  порты, на которых крутится фронтенд
    allow_origins=[ 
        "http://localhost:4200", 
        "http://127.0.0.1:4200"
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Роутеры
app.include_router(auth_router)
app.include_router(boardgames_router)

@app.get("/")
def root():
    return {
        "message": "BoardGames API v3 работает!",
        "docs": "/docs"
    }

if __name__ == "__main__":
    import uvicorn
    uvicorn.run("app.main:app", host="0.0.0.0", port=settings.APP_PORT, reload=True)