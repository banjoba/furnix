from fastapi import HTTPException, status


def not_found(resource: str, id: str) -> HTTPException:
    return HTTPException(
        status_code=status.HTTP_404_NOT_FOUND,
        detail={"code": "NOT_FOUND", "resource": resource, "id": id},
    )


def forbidden(reason: str = "Access denied") -> HTTPException:
    return HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail={"code": "FORBIDDEN", "reason": reason})


def conflict(resource: str, field: str, value: str) -> HTTPException:
    return HTTPException(
        status_code=status.HTTP_409_CONFLICT,
        detail={"code": "CONFLICT", "resource": resource, "field": field, "value": value},
    )


def unprocessable(message: str, code: str = "UNPROCESSABLE") -> HTTPException:
    return HTTPException(
        status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
        detail={"code": code, "message": message},
    )


def payload_too_large(limit_mb: int) -> HTTPException:
    return HTTPException(
        status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
        detail={"code": "PAYLOAD_TOO_LARGE", "limit_mb": limit_mb},
    )
