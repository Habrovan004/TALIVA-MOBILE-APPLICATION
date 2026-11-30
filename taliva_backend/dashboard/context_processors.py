from django.db import DatabaseError

from operators.models import OperatorApplication, OperatorVerification


def dashboard_notifications(request):
    if not request.user.is_authenticated:
        return {"pending_notification_count": 0}
    try:
        count = (
            OperatorApplication.objects.filter(status=OperatorApplication.Status.PENDING).count()
            + OperatorVerification.objects.filter(status=OperatorVerification.Status.PENDING).count()
        )
    except DatabaseError:
        count = 0
    return {"pending_notification_count": count}
