"""Penanganan galat JSON seragam untuk seluruh endpoint."""

from __future__ import annotations

from flask import Flask, jsonify, request
from werkzeug.exceptions import HTTPException


class ApiError(Exception):
    """Galat terkontrol yang menghasilkan respons JSON terstruktur."""

    def __init__(
        self,
        status_code: int,
        code: str,
        message: str,
        details: list[dict] | None = None,
    ) -> None:
        super().__init__(message)
        self.status_code = status_code
        self.code = code
        self.message = message
        self.details = details


def error_response(
    status_code: int,
    code: str,
    message: str,
    details: list[dict] | None = None,
):
    payload: dict = {"code": code, "message": message}
    if details:
        payload["details"] = details
    return jsonify({"error": payload}), status_code


def register_error_handlers(app: Flask) -> None:
    @app.errorhandler(ApiError)
    def handle_api_error(err: ApiError):
        return error_response(err.status_code, err.code, err.message, err.details)

    @app.errorhandler(404)
    def handle_404(_err):
        return error_response(404, "NOT_FOUND", "Sumber daya tidak ditemukan")

    @app.errorhandler(405)
    def handle_405(_err):
        return error_response(405, "METHOD_NOT_ALLOWED", "Metode HTTP tidak didukung")

    @app.errorhandler(415)
    def handle_415(_err):
        return error_response(
            415,
            "UNSUPPORTED_MEDIA_TYPE",
            "Permintaan harus bertipe application/json",
        )

    @app.errorhandler(Exception)
    def handle_unexpected(err: Exception):
        if isinstance(err, HTTPException):
            return error_response(
                err.code or 500,
                "HTTP_ERROR",
                err.description or "Permintaan tidak dapat diproses",
            )
        app.logger.exception("Kesalahan internal tak terduga", exc_info=err)
        return error_response(
            500,
            "INTERNAL_ERROR",
            "Terjadi kesalahan pada server. Silakan coba lagi",
        )
