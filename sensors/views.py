from django.shortcuts import render
from django.shortcuts import render, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.http import JsonResponse
from django.core.mail import send_mail
from django.conf import settings
from django.views.decorators.http import require_POST
from django.views.decorators.csrf import csrf_exempt
import json

from sensors.models import SensorReading, Zone
from alerts.models import Alert


@login_required
def dashboard(request):
    """
    View kuu ya dashboard — inatoa data yote kwa template
    """
    zones = Zone.objects.all()

    # Pata reading ya mwisho kwa kila zone
    latest_readings = []
    max_temp = 0
    max_temp_zone = "—"
    max_methane = 0

    for zone in zones:
        reading = SensorReading.objects.filter(zone=zone).order_by('-timestamp').first()
        if reading:
            latest_readings.append(reading)
            if reading.temperature > max_temp:
                max_temp = reading.temperature
                max_temp_zone = zone.name
            if reading.methane_level > max_methane:
                max_methane = reading.methane_level

    # Tahadhari ambazo bado hazijathibitishwa
    alerts = Alert.objects.filter(
        is_acknowledged=False
    ).select_related('zone', 'acknowledged_by').order_by('-created_at')

    critical_count = alerts.filter(severity='critical').count()

    # Notification ya mwisho iliyotumwa
    last_notified_alert = Alert.objects.filter(
        is_acknowledged=True
    ).order_by('-created_at').first()
    last_notified = last_notified_alert.zone.name if last_notified_alert else None

    context = {
        'zones': zones,
        'latest_readings': latest_readings,
        'alerts': alerts,
        'critical_count': critical_count,
        'max_temp': round(max_temp, 1),
        'max_temp_zone': max_temp_zone,
        'max_methane': round(max_methane, 2),
        'last_notified': last_notified,
    }
    return render(request, 'dashboard/home.html', context)


@login_required
@require_POST
def acknowledge_alert(request, alert_id):
    """
    Kitufe cha 'Notifisha Timu' — kinathibitisha alert na kutuma email
    Inaitwa via AJAX kutoka template
    """
    alert = get_object_or_404(Alert, id=alert_id)

    if alert.is_acknowledged:
        return JsonResponse({
            'status': 'already_done',
            'message': 'Alert hii imeshатhibitishwa'
        })

    # Thibitisha alert
    alert.is_acknowledged = True
    alert.acknowledged_by = request.user
    alert.save()

    # Tuma email kwa timu ya usalama
    email_sent = _send_alert_email(alert)

    return JsonResponse({
        'status': 'success',
        'message': f'Timu ya {alert.zone.name} imenotifiwa!',
        'email_sent': email_sent,
        'zone': alert.zone.name,
    })


def _send_alert_email(alert):
    """
    Helper — inatuma email ya tahadhari kwa timu husika
    """
    subject = f'🚨 TAHADHARI: {alert.zone.name} — Angalia Mara Moja!'

    body = f"""
MFUMO WA USALAMA WA MGODI — TAHADHARI
{'=' * 45}

Eneo lenye tatizo : {alert.zone.name}
Kina               : {alert.zone.depth}m
Ukali wa tatizo    : {alert.get_severity_display()}
Ujumbe             : {alert.message}
Wakati             : {alert.created_at.strftime('%d/%m/%Y saa %H:%M')}

HATUA ZINAZOHITAJIKA:
- Nenda eneo hilo SASA HIVI
- Angalia viwango vya gesi na joto
- Toa wafanyakazi kama hali ni mbaya
- Ripoti hali kwa mkurugenzi wa usalama

{'=' * 45}
Ujumbe huu umetumwa automatiki na Mfumo wa Usalama.
    """

    try:
        send_mail(
            subject=subject,
            message=body,
            from_email=settings.EMAIL_HOST_USER,
            recipient_list=settings.SAFETY_TEAM_EMAILS,
            fail_silently=False,
        )
        return True
    except Exception as e:
        print(f"Hitilafu ya email: {e}")
        return False


def receive_sensor_data(request):
    """
    API endpoint — inapokea data kutoka sensors (JSON POST)
    Sensors zinatuma data hapa kila dakika

    Mfano wa data:
    {
        "zone_id": 1,
        "methane": 4.8,
        "hydrogen": 1.2,
        "temperature": 58,
        "pressure": 6.2
    }
    """
    if request.method != 'POST':
        return JsonResponse({'error': 'POST tu inakubaliwa'}, status=405)

    try:
        data = json.loads(request.body)
    except json.JSONDecodeError:
        return JsonResponse({'error': 'JSON batili'}, status=400)

    zone = get_object_or_404(Zone, id=data.get('zone_id'))

    methane  = float(data.get('methane', 0))
    hydrogen = float(data.get('hydrogen', 0))
    temp     = float(data.get('temperature', 0))
    pressure = float(data.get('pressure', 0))

    # Amua hali ya reading
    status = _calculate_status(methane, hydrogen, temp, pressure)

    reading = SensorReading.objects.create(
        zone=zone,
        methane_level=methane,
        hydrogen_level=hydrogen,
        temperature=temp,
        pressure=pressure,
        status=status,
    )

    # Tengeneza alert kama kuna hatari
    alert_created = False
    if status in ['warning', 'critical']:
        alert_messages = _build_alert_message(methane, hydrogen, temp, pressure)
        alert = Alert.objects.create(
            zone=zone,
            message=alert_messages,
            severity=status,
        )
        alert_created = True

        # Tuma email moja kwa moja kama hatari kubwa
        if status == 'critical':
            _send_alert_email(alert)

    return JsonResponse({
        'status': 'ok',
        'reading_id': reading.id,
        'zone_status': status,
        'alert_created': alert_created,
    })


def _calculate_status(methane, hydrogen, temp, pressure):
    """Amua hali kulingana na viwango vya sensor"""
    thresholds = getattr(settings, 'EXPLOSION_THRESHOLD', {
        'methane':     5.0,
        'hydrogen':    4.0,
        'temperature': 60,
        'pressure':    8.0,
    })
    warning_thresholds = {
        'methane':     thresholds['methane'] * 0.75,
        'hydrogen':    thresholds['hydrogen'] * 0.75,
        'temperature': thresholds['temperature'] * 0.80,
        'pressure':    thresholds['pressure'] * 0.80,
    }

    if (methane  >= thresholds['methane']     or
        hydrogen >= thresholds['hydrogen']    or
        temp     >= thresholds['temperature'] or
        pressure >= thresholds['pressure']):
        return 'critical'

    if (methane  >= warning_thresholds['methane']     or
        hydrogen >= warning_thresholds['hydrogen']    or
        temp     >= warning_thresholds['temperature'] or
        pressure >= warning_thresholds['pressure']):
        return 'warning'

    return 'safe'


def _build_alert_message(methane, hydrogen, temp, pressure):
    """Tengeneza ujumbe wa tahadhari"""
    parts = []
    if methane  >= 3.5: parts.append(f"Methane: {methane}%")
    if hydrogen >= 3.0: parts.append(f"Hydrogen: {hydrogen}%")
    if temp     >= 48:  parts.append(f"Joto: {temp}°C")
    if pressure >= 6.4: parts.append(f"Shinikizo: {pressure} bar")
    return ' | '.join(parts) if parts else "Viwango vya sensor vimepanda"
# Create your views here.
