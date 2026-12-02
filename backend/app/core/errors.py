from datetime import datetime, timezone
from typing import Any, Optional, Dict
from fastapi import HTTPException, Request
from fastapi.responses import JSONResponse


class APIError(Exception):
    def __init__(
        self,
        code: str,
        message: str,
        status_code: int = 400,
        details: Optional[Any] = None
    ):
        self.code = code
        self.message = message
        self.status_code = status_code
        self.details = details
        super().__init__(message)


def create_error_response(code: str, message: str, status_code: int = 400, details: Optional[Any] = None) -> JSONResponse:
    now = datetime.now(timezone.utc)
    return JSONResponse(
        status_code=status_code,
        content={
            "error": {
                "code": code,
                "message": message,
                "details": details,
                "timestamp": now.isoformat()
            }
        }
    )
