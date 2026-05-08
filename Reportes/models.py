from django.db import models
from django.utils import timezone
# Create your models here.
# models.py

class EmailLog(models.Model):
    subject = models.CharField(max_length=255)
    message = models.TextField()
    sender = models.EmailField()
    recipient_list = models.TextField()  # Guarda la lista de destinatarios como una cadena separada por comas
    sent_at = models.DateTimeField(default=timezone.now)

    def __str__(self):
        return self.subject
