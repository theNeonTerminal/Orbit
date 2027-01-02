from fastapi import FastAPI, Path
from fastapi.datastructures import QueryParams
from fastapi.routing import request_response
from typing import Optional
from pydantic import BaseModel

app = FastAPI()
class Information(BaseModel):
    command: str
    input: str
    otuput: Optional[str] = None
