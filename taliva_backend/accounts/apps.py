from django.apps import AppConfig


class AccountsConfig(AppConfig):
    default_auto_field = "django.db.models.BigAutoField"
    name = "accounts"

    def ready(self):
        from django.contrib.admin import site
        from django.contrib.auth.decorators import user_passes_test

        def admin_only(view_func):
            return user_passes_test(
                lambda user: user.is_active and (user.is_staff or user.is_superuser),
                login_url="/admin/login/",
                redirect_field_name=None,
            )(view_func)

        site.login = admin_only(site.login)
