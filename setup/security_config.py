def build_security_settings(*, debug, vercel):
    """Return safe cookie and HTTPS defaults for the selected deployment."""
    production = not debug
    return {
        "SECURE_PROXY_SSL_HEADER": (
            ("HTTP_X_FORWARDED_PROTO", "https")
            if vercel
            else None
        ),
        "SECURE_SSL_REDIRECT": production and vercel,
        "SESSION_COOKIE_SECURE": production,
        "CSRF_COOKIE_SECURE": production,
    }
