from django.urls import path
from . import views

urlpatterns = [
    path('', views.dashboard, name='dashboard'),
    path('acknowledge/<int:alert_id>/', views.acknowledge_alert, name='acknowledge'),
    path('api/sensor-data/', views.receive_sensor_data, name='sensor_data'),
    path('graphs/', views.graphs, name='graphs'),
    path('report/', views.download_report, name='report'),
    path('map/', views.mine_map, name='mine_map'),
    path('cooling/<int:zone_id>/', views.trigger_cooling, name='trigger_cooling'),
    path('send-sms/<int:alert_id>/', views.send_sms, name='send_sms'),
]
