"""One consistent shape for every error the backend sends: {"code", "message"}."""

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse


class AppError(Exception):
    """A problem we expect, with a message that is safe to show to a visitor."""

    def __init__(self, status: int, code: str, message: str) -> None:
        super().__init__(code)
        self.status = status
        self.code = code
        self.message = message


def add_error_handlers(app: FastAPI) -> None:
    @app.exception_handler(AppError)
    def handle_app_error(_request: Request, error: AppError) -> JSONResponse:
        return JSONResponse({"code": error.code, "message": error.message}, error.status)

    @app.exception_handler(RequestValidationError)
    def handle_invalid_input(_request: Request, error: RequestValidationError) -> JSONResponse:
        # FastAPI's default answer repeats what was typed, which could include a password.
        fields = {str(item["loc"][-1]): item["msg"] for item in error.errors()}
        return JSONResponse(
            {"code": "invalid_input", "message": "Check the form and try again.", "fields": fields},
            422,
        )
