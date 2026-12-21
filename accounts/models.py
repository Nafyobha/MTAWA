from django.db import models
from django.contrib.auth.models import User

class UserProfile(models.Model):
    ROLE_CHOICES = [
        ('admin',     'Mkurugenzi'),
        ('engineer',  'Mhandisi'),
        ('operator',  'Msimamizi wa Eneo'),
        ('viewer',    'Mtazamaji'),
    ]
    user       = models.OneToOneField(User, on_delete=models.CASCADE, related_name='profile')
    role       = models.CharField(max_length=20, choices=ROLE_CHOICES, default='viewer')
    phone      = models.CharField(max_length=20, blank=True)
    zone       = models.ForeignKey('sensors.Zone', null=True, blank=True, on_delete=models.SET_NULL)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.user.username} — {self.get_role_display()}"
