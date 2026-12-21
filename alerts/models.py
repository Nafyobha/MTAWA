from django.db import models

from django.db import models
from django.contrib.auth.models import User
 
 
class Alert(models.Model):
    SEVERITY_CHOICES = [
        ('warning',  'Onyo'),
        ('critical', 'Hatari Kubwa'),
    ]
 
    zone              = models.ForeignKey('sensors.Zone', on_delete=models.CASCADE, related_name='alerts')
    message           = models.TextField(verbose_name="Ujumbe wa Tahadhari")
    severity          = models.CharField(max_length=20, choices=SEVERITY_CHOICES, verbose_name="Ukali")
    is_acknowledged   = models.BooleanField(default=False, verbose_name="Imethibitishwa")
    acknowledged_by   = models.ForeignKey(
        User, null=True, blank=True,
        on_delete=models.SET_NULL,
        related_name='acknowledged_alerts'
    )
    acknowledged_at   = models.DateTimeField(null=True, blank=True)
    email_sent        = models.BooleanField(default=False, verbose_name="Email Imetumwa")
    created_at        = models.DateTimeField(auto_now_add=True)
 
    class Meta:
        verbose_name = "Tahadhari"
        verbose_name_plural = "Tahadhari"
        ordering = ['-created_at']
 
    def __str__(self):
        return f"[{self.get_severity_display()}] {self.zone.name} — {self.created_at:%d/%m %H:%M}"
 
    def acknowledge(self, user):
        from django.utils import timezone
        self.is_acknowledged = True
        self.acknowledged_by = user
        self.acknowledged_at = timezone.now()
        self.save()
 
# Create your models here.
