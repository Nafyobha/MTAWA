from reportlab.lib.pagesizes import A4
from reportlab.lib import colors
from reportlab.platypus import SimpleDocTemplate, Table, TableStyle, Paragraph, Spacer
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import cm
from django.utils import timezone
from io import BytesIO
from sensors.models import SensorReading, Zone
from alerts.models import Alert


def generate_daily_report():
    buffer = BytesIO()
    doc = SimpleDocTemplate(buffer, pagesize=A4, topMargin=2*cm, bottomMargin=2*cm)
    styles = getSampleStyleSheet()
    story = []

    # Title
    title_style = ParagraphStyle('title', parent=styles['Title'],
                                  fontSize=18, textColor=colors.HexColor('#1a3a2a'))
    story.append(Paragraph("Ripoti ya Usalama wa Mgodi", title_style))
    story.append(Paragraph(f"Tarehe: {timezone.now().strftime('%d/%m/%Y %H:%M')}", styles['Normal']))
    story.append(Spacer(1, 0.5*cm))

    # Summary
    story.append(Paragraph("Muhtasari wa Leo", styles['Heading2']))
    today = timezone.now().date()
    total_readings = SensorReading.objects.filter(timestamp__date=today).count()
    total_alerts   = Alert.objects.filter(created_at__date=today).count()
    critical       = Alert.objects.filter(created_at__date=today, severity='critical').count()

    summary_data = [
        ['Kipengele', 'Idadi'],
        ['Jumla ya Readings', str(total_readings)],
        ['Jumla ya Tahadhari', str(total_alerts)],
        ['Tahadhari za Hatari', str(critical)],
    ]
    summary_table = Table(summary_data, colWidths=[10*cm, 5*cm])
    summary_table.setStyle(TableStyle([
        ('BACKGROUND', (0,0), (-1,0), colors.HexColor('#1a73e8')),
        ('TEXTCOLOR',  (0,0), (-1,0), colors.white),
        ('FONTSIZE',   (0,0), (-1,-1), 11),
        ('ROWBACKGROUNDS', (0,1), (-1,-1), [colors.HexColor('#f5f5f5'), colors.white]),
        ('GRID', (0,0), (-1,-1), 0.5, colors.HexColor('#dddddd')),
        ('PADDING', (0,0), (-1,-1), 8),
    ]))
    story.append(summary_table)
    story.append(Spacer(1, 0.5*cm))

    # Zone readings
    story.append(Paragraph("Hali ya Maeneo", styles['Heading2']))
    zones = Zone.objects.all()
    zone_data = [['Eneo', 'Kina', 'Methane', 'Joto', 'Shinikizo', 'Hali']]
    for zone in zones:
        r = SensorReading.objects.filter(zone=zone).order_by('-timestamp').first()
        if r:
            zone_data.append([
                zone.name, f"{zone.depth}m",
                f"{r.methane_level}%", f"{r.temperature}°C",
                f"{r.pressure} bar", r.get_status_display()
            ])

    zone_table = Table(zone_data, colWidths=[3*cm, 2*cm, 3*cm, 2.5*cm, 3*cm, 2.5*cm])
    zone_table.setStyle(TableStyle([
        ('BACKGROUND', (0,0), (-1,0), colors.HexColor('#1a3a2a')),
        ('TEXTCOLOR',  (0,0), (-1,0), colors.white),
        ('FONTSIZE',   (0,0), (-1,-1), 10),
        ('ROWBACKGROUNDS', (0,1), (-1,-1), [colors.HexColor('#e8f5e9'), colors.white]),
        ('GRID', (0,0), (-1,-1), 0.5, colors.HexColor('#dddddd')),
        ('PADDING', (0,0), (-1,-1), 7),
    ]))
    story.append(zone_table)
    story.append(Spacer(1, 0.5*cm))

    # Alerts
    story.append(Paragraph("Tahadhari za Leo", styles['Heading2']))
    alerts = Alert.objects.filter(created_at__date=today).order_by('-created_at')
    if alerts.exists():
        alert_data = [['Wakati', 'Eneo', 'Ukali', 'Ujumbe']]
        for a in alerts:
            alert_data.append([
                a.created_at.strftime('%H:%M'),
                a.zone.name,
                a.get_severity_display(),
                a.message[:40]
            ])
        alert_table = Table(alert_data, colWidths=[2*cm, 3*cm, 3*cm, 8*cm])
        alert_table.setStyle(TableStyle([
            ('BACKGROUND', (0,0), (-1,0), colors.HexColor('#e53935')),
            ('TEXTCOLOR',  (0,0), (-1,0), colors.white),
            ('FONTSIZE',   (0,0), (-1,-1), 9),
            ('ROWBACKGROUNDS', (0,1), (-1,-1), [colors.HexColor('#ffebee'), colors.white]),
            ('GRID', (0,0), (-1,-1), 0.5, colors.HexColor('#dddddd')),
            ('PADDING', (0,0), (-1,-1), 6),
        ]))
        story.append(alert_table)
    else:
        story.append(Paragraph("Hakuna tahadhari leo.", styles['Normal']))

    doc.build(story)
    buffer.seek(0)
    return buffer
