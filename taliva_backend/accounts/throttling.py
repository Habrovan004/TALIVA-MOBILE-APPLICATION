from rest_framework.throttling import AnonRateThrottle


class LoginAttemptThrottle(AnonRateThrottle):
    scope = "login"
