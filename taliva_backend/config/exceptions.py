from rest_framework.views import exception_handler


def api_exception_handler(exc, context):
    response = exception_handler(exc, context)
    if response is None:
        return response

    if isinstance(response.data, dict) and "detail" in response.data:
        response.data = {
            "code": getattr(exc, "default_code", "error"),
            "message": str(response.data["detail"]),
        }
    else:
        response.data = {
            "code": "validation_error",
            "message": "The request contains invalid fields.",
            "fields": response.data,
        }
    return response
