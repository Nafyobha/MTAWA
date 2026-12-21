import json
from channels.generic.websocket import AsyncWebsocketConsumer
from channels.db import database_sync_to_async
from sensors.models import SensorReading, Zone
from alerts.models import Alert


class SensorConsumer(AsyncWebsocketConsumer):

    async def connect(self):
        await self.channel_layer.group_add("sensors", self.channel_name)
        await self.accept()
        data = await self.get_latest_data()
        await self.send(text_data=json.dumps(data))

    async def disconnect(self, close_code):
        await self.channel_layer.group_discard("sensors", self.channel_name)

    async def receive(self, text_data):
        data = json.loads(text_data)
        if data.get('type') == 'ping':
            latest = await self.get_latest_data()
            await self.send(text_data=json.dumps(latest))

    async def sensor_update(self, event):
        await self.send(text_data=json.dumps(event['data']))

    @database_sync_to_async
    def get_latest_data(self):
        zones = Zone.objects.all()
        readings = []
        for zone in zones:
            r = SensorReading.objects.filter(zone=zone).order_by('-timestamp').first()
            if r:
                readings.append({
                    'zone_name': zone.name,
                    'methane': r.methane_level,
                    'temperature': r.temperature,
                    'pressure': r.pressure,
                    'hydrogen': r.hydrogen_level,
                    'status': r.status,
                })
        return {
            'type': 'readings_update',
            'readings': readings,
            'alerts_count': Alert.objects.filter(is_acknowledged=False).count(),
            'critical_count': Alert.objects.filter(is_acknowledged=False, severity='critical').count(),
        }
