"""Errors the services raise. They know nothing about HTTP: app.main turns each one into its status code."""


class NotFoundError(Exception):
    """The janela or session asked for does not exist; the API answers 404 with this error's message."""
