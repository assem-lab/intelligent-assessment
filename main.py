
from fastapi import FastAPI

from app.api.routes import router


app = FastAPI(
    title="Intelligent Assessment System",
    description="Automated assessment of programming assignments",
    version="0.2.0",
)

app.include_router(router)
