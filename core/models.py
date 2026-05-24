from django.conf import settings
from django.db import models


class AuditModel(models.Model):

    cr_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="%(class)s_created"
    )
    cr_on = models.DateTimeField(auto_now_add=True)

    up_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="%(class)s_updated"
    )
    up_on = models.DateTimeField(auto_now=True)

    class Meta:
        abstract = True