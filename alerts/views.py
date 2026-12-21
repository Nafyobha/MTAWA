from django.shortcuts import render, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.http import JsonResponse
from django.core.mail import send_mail
from django.conf import settings
from django.views.decorators.http import require_POST
import json

from sensors.models import SensorReading, Zone
from alerts.sms import send_sms_alert
from alerts.models import Alert


@login_required
def dashboard(request):
    zones = Zone.objects.all()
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

    alerts = Alert.objects.filter(is_acknowledged=False).order_by('-created_at')
    critical_count = alerts.filter(severity='critical').count()
    last_notified_alert = Alert.objects.filter(is_acknowledged=True).order_by('-created_at').first()

    context = {
        'zones': zones,
        'latest_readings': latest_readings,
        'alerts': alerts,
        'critical_count': critical_count,
        'max_temp': round(max_temp, 1),
        'max_temp_zone': max_temp_zone,
        'max_methane': round(max_methane, 2),
        'last_notified': last_notified_alert.zone.name if last_notified_alert else None,
    }
    return render(request, 'dashboard/home.html', context)


@login_required
@require_POST
def acknowledge_alert(request, alert_id):
    alert = get_object_or_404(Alert, id=alert_id)
    if alert.is_acknowledged:
        return JsonResponse({'status': 'already_done'})

    alert.is_acknowledged = True
    alert.acknowledged_by = request.user
    alert.save()
    send_sms_alert(alert.zone.name, alert.message, alert.severity)

    try:
        send_mail(
            subject=f'TAHADHARI: {alert.zone.name} — Angalia Mara Moja!',
            message=f'Eneo: {alert.zone.name}\nUkali: {alert.get_severity_display()}\nUjumbe: {alert.message}',
            from_email=settings.EMAIL_HOST_USER,
            recipient_list=settings.SAFETY_TEAM_EMAILS,
            fail_silently=True,
        )
        email_sent = True
    except Exception:
        email_sent = False

    return JsonResponse({'status': 'success', 'zone': alert.zone.name, 'email_sent': email_sent})


def receive_sensor_data(request):
    if request.method != 'POST':
        return JsonResponse({'error': 'POST tu'}, status=405)
    try:
        data = json.loads(request.body)
    except Exception:
        return JsonResponse({'error': 'JSON batili'}, status=400)

    zone = get_object_or_404(Zone, id=data.get('zone_id'))
    methane  = float(data.get('methane', 0))
    hydrogen = float(data.get('hydrogen', 0))
    temp     = float(data.get('temperature', 0))
    pressure = float(data.get('pressure', 0))

    thresholds = getattr(settings, 'EXPLOSION_THRESHOLD', {'methane':5.0,'hydrogen':4.0,'temperature':60,'pressure':8.0})

    if methane >= thresholds['methane'] or temp >= thresholds['temperature']:
        status = 'critical'
    elif methane >= thresholds['methane']*0.75 or temp >= thresholds['temperature']*0.80:
        status = 'warning'
    else:
        status = 'safe'

    reading = SensorReading.objects.create(
        zone=zone, methane_level=methane, hydrogen_level=hydrogen,
        temperature=temp, pressure=pressure, status=status,
    )

    if status in ['warning', 'critical']:
        alert = Alert.objects.create(
            zone=zone,
            message=f"Methane: {methane}% | Joto: {temp}°C | Shinikizo: {pressure} bar",
            severity=status,
        )
        if status == 'critical':
            send_sms_alert(zone.name, f'Methane: {methane}% | Joto: {temp}C', status)
            send_mail(
                subject=f'HATARI: {zone.name}',
                message=f'Methane: {methane}%\nJoto: {temp}°C',
                from_email=settings.EMAIL_HOST_USER,
                recipient_list=settings.SAFETY_TEAM_EMAILS,
                fail_silently=True,
            )

    return JsonResponse({'status': 'ok', 'zone_status': status})

from django.utils import timezone
from datetime import timedelta
import json

@login_required
@login_required
def download_report(request):
    buffer = generate_daily_report()
    response = HttpResponse(buffer, content_type='application/pdf')
    from django.utils import timezone
    filename = f"ripoti_{timezone.now().strftime('%Y%m%d')}.pdf"
    response['Content-Disposition'] = f'attachment; filename="{filename}"'
    return response


@login_required
@require_POST
@login_required
@require_POST
@login_required
@require_POST
@login_required
@require_POST
def send_sms(request, alert_id):
    from alerts.sms import send_sms_alert
    alert = get_object_or_404(Alert, id=alert_id)
    success = send_sms_alert(alert.zone.name, alert.message, alert.severity)
    return JsonResponse({
        "status": "success" if success else "error",
    })


@login_required
def mine_map(request):
    zones = Zone.objects.all()
    
    # Positions za kila zone kwenye ramani (%)
    positions = {
        'Eneo A-1': {'x': 15, 'y': 20},
        'Eneo A-2': {'x': 35, 'y': 20},
        'Eneo B-1': {'x': 15, 'y': 50},
        'Eneo B-2': {'x': 35, 'y': 50},
        'Eneo B-3': {'x': 55, 'y': 50},
        'Eneo C-1': {'x': 55, 'y': 20},
    }
    
    map_data = []
    safe_count = 0
    warn_count = 0
    critical_count = 0
    
    for zone in zones:
        reading = SensorReading.objects.filter(zone=zone).order_by("-timestamp").first()
        if reading:
            pos = positions.get(zone.name, {"x": 50, "y": 50})
            map_data.append({
                "zone": zone,
                "reading": reading,
                "x": pos["x"],
                "y": pos["y"],
            })
            if reading.status == "safe": safe_count += 1
            elif reading.status == "warning": warn_count += 1
            elif reading.status == "critical": critical_count += 1
    
    return render(request, "dashboard/map.html", {
        "map_data": map_data,
        "safe_count": safe_count,
        "warn_count": warn_count,
        "critical_count": critical_count,
    })


def custom_404(request, exception):
    return render(request, "404.html", status=404)


@login_required
def graphs(request):
    from django.db.models import Avg
    from datetime import timedelta
    import json

    days = 7
    labels = []
    methane_data = []
    temp_data = []
    pressure_data = []
    alerts_data = []

    for i in range(days-1, -1, -1):
        day = timezone.now().date() - timedelta(days=i)
        labels.append(day.strftime('%d %b'))
        readings = SensorReading.objects.filter(timestamp__date=day)
        methane_data.append(round(readings.aggregate(v=Avg('methane_level'))['v'] or 0, 2))
        temp_data.append(round(readings.aggregate(v=Avg('temperature'))['v'] or 0, 1))
        pressure_data.append(round(readings.aggregate(v=Avg('pressure'))['v'] or 0, 1))
        alerts_data.append(Alert.objects.filter(created_at__date=day).count())

    return render(request, 'dashboard/graphs.html', {
        'labels': json.dumps(labels),
        'methane_data': json.dumps(methane_data),
        'temp_data': json.dumps(temp_data),
        'pressure_data': json.dumps(pressure_data),
        'alerts_data': json.dumps(alerts_data),
    })


@login_required
@require_POST  
def trigger_cooling(request, zone_id):
    """
    Automated cooling — inaitwa moja kwa moja kama joto limezidi
    Katika mfumo wa kweli hii ingewasha feni/viyoyozi
    """
    from sensors.models import Zone
    zone = get_object_or_404(Zone, id=zone_id)
    reading = SensorReading.objects.filter(zone=zone).order_by('-timestamp').first()
    
    if not reading:
        return JsonResponse({'status': 'error', 'message': 'Hakuna data'})

    # Tuma arifa ya cooling
    cooling_message = f'COOLING IMEANZISHWA: {zone.name} — Joto: {reading.temperature}C'
    
    # Tuma SMS
    from alerts.sms import send_sms_alert
    send_sms_alert(zone.name, cooling_message, 'critical')
    
    # Tuma email
    try:
        send_mail(
            subject=f'COOLING IMEANZISHWA — {zone.name}',
            message=cooling_message,
            from_email=settings.EMAIL_HOST_USER,
            recipient_list=settings.SAFETY_TEAM_EMAILS,
            fail_silently=True,
        )
    except Exception:
        pass

    # Hifadhi kwenye database
    Alert.objects.create(
        zone=zone,
        message=cooling_message,
        severity='critical',
    )

    return JsonResponse({
        'status': 'success',
        'message': f'Cooling imeanzishwa kwa {zone.name}!'
    })
