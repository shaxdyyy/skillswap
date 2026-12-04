from django.conf import settings

def common(request):
    return {'unread_count': request.user.notifications.filter(read=False).count() if request.user.is_authenticated else 0,
            'demo_mode': settings.DEMO_MODE, 'email_enabled': bool(settings.EMAIL_HOST)}
