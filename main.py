# Built-in packages
import os
import sys

sys.path.insert(1, os.path.abspath(os.path.join(os.path.dirname(__file__), "./src")))

# Third-party packages
import uvicorn
from starlette.formparsers import MultiPartParser
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from dotenv import load_dotenv

# Local packages
from api.routes import document_verification

load_dotenv()
MultiPartParser.max_file_size = 5 * 1024 * 1024

app = FastAPI()
origins = [
    "http://localhost",
    f"http://{os.getenv('HOST')}",
    f"http://localhost:{int(os.getenv('PORT'))}",
]

app.add_middleware(
    CORSMiddleware,
    allow_origins=origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(document_verification.router)

if __name__ == "__main__":
    uvicorn.run("main:app", host=os.getenv("HOST"), port=int(os.getenv("PORT")))
