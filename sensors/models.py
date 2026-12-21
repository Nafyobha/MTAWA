from django.db import models
 
 
class Zone(models.Model):
    name        = models.CharField(max_length=100, verbose_name="Jina la Eneo")
    location    = models.CharField(max_length=200, verbose_name="Mahali")
    depth       = models.IntegerField(default=0, verbose_name="Kina (m)")
    description = models.TextField(blank=True, verbose_name="Maelezo")
    is_active   = models.BooleanField(default=True, verbose_name="Inafanya kazi")
    created_at  = models.DateTimeField(auto_now_add=True)
 
    class Meta:
        verbose_name = "Eneo"
        verbose_name_plural = "Maeneo"
        ordering = ['name']
 
    def __str__(self):
        return f"{self.name} ({self.depth}m)"
 
 
class SensorReading(models.Model):
    STATUS_CHOICES = [
        ('safe',     'Salama'),
        ('warning',  'Onyo'),
        ('critical', 'Hatari'),
    ]
 
    zone           = models.ForeignKey(Zone, on_delete=models.CASCADE, related_name='readings')
    methane_level  = models.FloatField(default=0, verbose_name="Methane (%)")
    hydrogen_level = models.FloatField(default=0, verbose_name="Hydrogen (%)")
    temperature    = models.FloatField(default=0, verbose_name="Joto (°C)")
    pressure       = models.FloatField(default=0, verbose_name="Shinikizo (bar)")
    status         = models.CharField(max_length=20, choices=STATUS_CHOICES, default='safe')
    timestamp      = models.DateTimeField(auto_now_add=True)
 
    class Meta:
        verbose_name = "Usomaji wa Sensor"
        verbose_name_plural = "Usomaji wa Sensors"
        ordering = ['-timestamp']
 
    def __str__(self):
        return f"{self.zone.name} — {self.status} @ {self.timestamp:%d/%m %H:%M}"
 
    def get_methane_percent(self):
        """Asilimia ya methane dhidi ya kikomo (kwa progress bar)"""
        return min(round((self.methane_level / 5.0) * 100), 100)
 