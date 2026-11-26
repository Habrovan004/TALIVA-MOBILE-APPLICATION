from django.core import signing

ACTIVATION_SALT = "taliva.account.activation"


def make_activation_token(user):
    return signing.dumps(
        {"uid": str(user.pk), "email": user.email.lower(), "action": "activate"},
        salt=ACTIVATION_SALT,
        compress=True,
    )


def check_activation_token(token, max_age):
    return signing.loads(
        token,
        salt=ACTIVATION_SALT,
        max_age=max_age,
    )
