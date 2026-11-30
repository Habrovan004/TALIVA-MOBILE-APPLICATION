from django.conf import settings
from django.db import models


class ImmutableDashboardAuditQuerySet(models.QuerySet):
    def bulk_update(self, objs, fields, batch_size=None):
        raise RuntimeError("Dashboard audit records are immutable.")

    def update(self, **kwargs):
        raise RuntimeError("Dashboard audit records are immutable.")

    def delete(self):
        raise RuntimeError("Dashboard audit records cannot be deleted.")


class DashboardAuditLog(models.Model):
    objects = ImmutableDashboardAuditQuerySet.as_manager()
    actor = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name="dashboard_audit_events",
    )
    action = models.CharField(max_length=100)
    target_type = models.CharField(max_length=80)
    target_id = models.CharField(max_length=80, blank=True)
    details = models.JSONField(default=dict)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]

    def save(self, *args, **kwargs):
        if self.pk:
            raise RuntimeError("Dashboard audit records are immutable.")
        return super().save(*args, **kwargs)

    def delete(self, *args, **kwargs):
        raise RuntimeError("Dashboard audit records cannot be deleted.")


class UserDeletionAuditLog(models.Model):
    """Immutable deletion record; deliberately has no FK to the deleted user."""

    objects = ImmutableDashboardAuditQuerySet.as_manager()
    deleted_user_id = models.PositiveBigIntegerField(db_index=True)
    deleted_email = models.EmailField()
    deleted_role = models.CharField(max_length=20)
    actor = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name="user_deletion_events",
    )
    actor_email = models.EmailField()
    reason = models.CharField(max_length=500)
    details = models.JSONField(default=dict)
    deleted_at = models.DateTimeField(auto_now_add=True, db_index=True)

    class Meta:
        ordering = ["-deleted_at", "-pk"]

    def save(self, *args, **kwargs):
        if self.pk:
            raise RuntimeError("User deletion audit records are immutable.")
        return super().save(*args, **kwargs)

    def delete(self, *args, **kwargs):
        raise RuntimeError("User deletion audit records cannot be deleted.")
