import time
import random
from django.core.management.base import BaseCommand
from sensors.models import Zone, SensorReading
from alerts.models import Alert
from channels.layers import get_channel_layer
from asgiref.sync import async_to_sync


class Command(BaseCommand):
    help = 'Simulate sensor data kwa testing'

    def handle(self, *args, **options):
        self.stdout.write('Kuanza simulation ya sensors...')
        channel_layer = get_channel_layer()
        zones = Zone.objects.all()

        if not zones.exists():
            self.stdout.write('Hakuna zones!')
            return

        while True:
            readings_data = []
            for zone in zones:
                methane  = round(random.uniform(0.1, 5.5), 2)
                temp     = round(random.uniform(25, 65), 1)
                pressure = round(random.uniform(3.0, 8.5), 1)
                hydrogen = round(random.uniform(0.1, 4.5), 2)

                if methane >= 5.0 or temp >= 60:
                    status = 'critical'
                elif methane >= 3.5 or temp >= 45:
                    status = 'warning'
                else:
                    status = 'safe'

                SensorReading.objects.create(
                    zone=zone,
                    methane_level=methane,
                    temperature=temp,
                    pressure=pressure,
                    hydrogen_level=hydrogen,
                    status=status,
                )

                # Tengeneza alert MOJA TU kama hakuna alert mpya ya dakika 30
                if status in ['critical', 'warning']:
                    from django.utils import timezone
                    recent = Alert.objects.filter(
                        zone=zone,
                        created_at__gte=timezone.now() - timezone.timedelta(hours=2)
                    ).exists()
                    if not recent:
                        Alert.objects.create(
                            zone=zone,
                            message=f'Methane: {methane}% | Joto: {temp}C | Shinikizo: {pressure} bar',
                            severity=status,
                        )

                readings_data.append({
                    'zone_name': zone.name,
                    'methane': methane,
                    'temperature': temp,
                    'pressure': pressure,
                    'hydrogen': hydrogen,
                    'status': status,
                })

                self.stdout.write(f'{zone.name}: Methane={methane}% Joto={temp}C Status={status}')

            # Tuma update moja kwa WebSocket
            from alerts.models import Alert as A
            async_to_sync(channel_layer.group_send)(
                'sensors',
                {
                    'type': 'sensor_update',
                    'data': {
                        'type': 'readings_update',
                        'readings': readings_data,
                        'alerts_count': A.objects.filter(is_acknowledged=False).count(),
                        'critical_count': A.objects.filter(is_acknowledged=False, severity='critical').count(),
                    }
                }
            )
            self.stdout.write('---')
            time.sleep(10)
