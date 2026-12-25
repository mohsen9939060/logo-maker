"""Database models: the user's favorite logos (stored locally in SQLite)."""
from django.db import models


class Favorite(models.Model):
    """A starred logo: text plus the full spec as JSON, so it can be redrawn exactly."""

    key = models.CharField(max_length=40, unique=True)  # sha1 of text + spec (see logos.favorites)
    name = models.CharField(max_length=40)
    slogan = models.CharField(max_length=60, blank=True, default="")
    params = models.TextField()  # JSON object: LogoSpec.to_params()
    created = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created", "-id"]

    def __str__(self):
        return f"{self.name} ({self.key[:8]})"
