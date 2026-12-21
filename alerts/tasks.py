from celery import shared_task
from django.core.mail import EmailMessage
from django.utils import timezone
from alerts.reports import generate_daily_report
from django.conf import settings


@shared_task
def send_daily_report():
    """Tuma PDF report kila asubuhi saa 8"""
    try:
        buffer = generate_daily_report()
        date_str = timezone.now().strftime('%d/%m/%Y')
        email = EmailMessage(
            subject=f'Ripoti ya Usalama wa Mgodi — {date_str}',
            body=f'Tafadhali angalia ripoti ya usalama iliyoambatishwa.\n\nTarehe: {date_str}',
            from_email=settings.EMAIL_HOST_USER,
            to=settings.SAFETY_TEAM_EMAILS,
        )
        email.attach(
            f'ripoti_{timezone.now().strftime("%Y%m%d")}.pdf',
            buffer.read(),
            'application/pdf'
        )
        email.send()
        return 'Ripoti imetumwa!'
    except Exception as e:
        return f'Hitilafu: {e}'


@shared_task
def check_sensor_alerts():
    """Angalia sensors kila dakika 5 — tuma SMS kama hatari"""
    from sensors.models import SensorReading, Zone
    from alerts.models import Alert
    from alerts.sms import send_sms_alert
    from django.conf import settings

    zones = Zone.objects.filter(is_active=True)
    thresholds = settings.EXPLOSION_THRESHOLD

    for zone in zones:
        reading = SensorReading.objects.filter(zone=zone).order_by('-timestamp').first()
        if not reading:
            continue

        if (reading.methane_level >= thresholds['methane'] or
            reading.temperature >= thresholds['temperature']):

            recent_alert = Alert.objects.filter(
                zone=zone,
                severity='critical',
                created_at__gte=timezone.now() - timezone.timedelta(minutes=10)
            ).exists()

            if not recent_alert:
                alert = Alert.objects.create(
                    zone=zone,
                    message=f'Methane: {reading.methane_level}% | Joto: {reading.temperature}C',
                    severity='critical',
                )
                send_sms_alert(zone.name, alert.message, 'critical')

    return 'Ukaguzi umekamilika!'


@shared_task
def auto_cooling_check():
    """
    Angalia kila dakika 1 — kama joto limezidi, washa cooling automatiki
    na piga king ora
    """
    from sensors.models import SensorReading, Zone
    from alerts.models import Alert
    from alerts.sms import send_sms_alert
    from django.conf import settings
    from django.core.mail import send_mail
    from channels.layers import get_channel_layer
    from asgiref.sync import async_to_sync
    import json

    thresholds = settings.EXPLOSION_THRESHOLD
    channel_layer = get_channel_layer()
    zones = Zone.objects.filter(is_active=True)

    for zone in zones:
        reading = SensorReading.objects.filter(zone=zone).order_by("-timestamp").first()
        if not reading:
            continue

        is_critical = (
            reading.methane_level >= thresholds["methane"] or
            reading.temperature >= thresholds["temperature"] or
            reading.pressure >= thresholds["pressure"]
        )

        if is_critical:
            # Angalia kama tumetuma arifa dakika 5 zilizopita
            from django.utils import timezone
            recent = Alert.objects.filter(
                zone=zone,
                created_at__gte=timezone.now() - timezone.timedelta(minutes=5)
            ).exists()

            if not recent:
                msg = f"HATARI: Methane={reading.methane_level}% Joto={reading.temperature}C Shinikizo={reading.pressure}bar"
                
                # Unda alert
                Alert.objects.create(zone=zone, message=msg, severity="critical")
                
                # Tuma SMS
                send_sms_alert(zone.name, msg, "critical")
                
                # Tuma email
                try:
                    send_mail(
                        subject=f"HATARI KUBWA: {zone.name}",
                        from_email=settings.EMAIL_HOST_USER,
                        recipient_list=settings.SAFETY_TEAM_EMAILS,
                        fail_silently=True,
                    )
                except Exception:
                    pass

                # Tuma signal ya king ora kwa WebSocket
                try:
                    async_to_sync(channel_layer.group_send)(
                        "sensors",
                        {
                            "type": "sensor_update",
                            "data": {
                                "type": "critical_alert",
                                "zone": zone.name,
                                "message": msg,
                                "play_siren": True,
                            }
                        }
                    )
                except Exception:
                    pass

