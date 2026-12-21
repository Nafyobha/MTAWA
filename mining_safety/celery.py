import os
from celery import Celery

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'mining_safety.settings')

app = Celery('mining_safety')
app.config_from_object('django.conf:settings', namespace='CELERY')
app.autodiscover_tasks()
