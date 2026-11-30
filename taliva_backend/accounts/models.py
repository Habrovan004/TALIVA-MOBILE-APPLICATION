from django.conf import settings
from django.db import models


class ImmutableAuditQuerySet(models.QuerySet):
    def bulk_update(self, objs, fields, batch_size=None):
        raise RuntimeError("Audit records are immutable.")

    def update(self, **kwargs):
        raise RuntimeError("Audit records are immutable.")

    def delete(self):
        raise RuntimeError("Audit records cannot be deleted.")


class UserProfile(models.Model):
    class Role(models.TextChoices):
        CUSTOMER = "customer", "Customer"
        OPERATOR = "operator", "Operator"
        STAFF = "staff", "Staff"
        ADMIN = "admin", "Admin"

    user = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="profile",
    )
    role = models.CharField(max_length=20, choices=Role.choices, default=Role.CUSTOMER)
    email_verified = models.BooleanField(default=False)
    email_verified_at = models.DateTimeField(blank=True, null=True)
    created_at = models.DateTimeField(auto_now_add=True)
    session_version = models.PositiveIntegerField(default=0)

    def __str__(self):
        return f"{self.user.email} ({self.role})"


class RoleChangeAuditLog(models.Model):
    objects = ImmutableAuditQuerySet.as_manager()
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name="role_change_audits",
    )
    previous_role = models.CharField(max_length=20)
    new_role = models.CharField(max_length=20)
    changed_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name="role_changes_made",
    )
    reason = models.CharField(max_length=500)
    changed_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-changed_at"]

    def save(self, *args, **kwargs):
        if self.pk:
            raise RuntimeError("Role change audit records are immutable.")
        return super().save(*args, **kwargs)

    def delete(self, *args, **kwargs):
        raise RuntimeError("Role change audit records cannot be deleted.")


class AccountStatusAuditLog(models.Model):
    objects = ImmutableAuditQuerySet.as_manager()
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name="account_status_audits",
    )
    changed_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name="account_status_changes_made",
    )
    previous_active = models.BooleanField()
    new_active = models.BooleanField()
    reason = models.CharField(max_length=500, blank=True)
    changed_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-changed_at"]

    def save(self, *args, **kwargs):
        if self.pk:
            raise RuntimeError("Account status audit records are immutable.")
        return super().save(*args, **kwargs)

    def delete(self, *args, **kwargs):
        raise RuntimeError("Account status audit records cannot be deleted.")
