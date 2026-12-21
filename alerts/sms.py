import africastalking
from django.conf import settings


def send_sms_alert(zone_name, message, severity):
    try:
        africastalking.initialize(
            username=settings.AFRICASTALKING_USERNAME,
            api_key=settings.AFRICASTALKING_API_KEY,
        )
        sms = africastalking.SMS

        if severity == 'critical':
            text = f"HATARI MGODI! Eneo {zone_name}: {message}. Nenda SASA!"
        else:
            text = f"ONYO MGODI: Eneo {zone_name}: {message}. Angalia haraka."

        response = sms.send(text, settings.SAFETY_TEAM_PHONES)
        print(f"SMS imetumwa: {response}")
        return True
    except Exception as e:
        print(f"SMS hitilafu: {e}")
        return False
