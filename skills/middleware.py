from zoneinfo import ZoneInfo
from django.utils import timezone

class TimezoneMiddleware:
    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        timezone.activate(ZoneInfo(request.user.timezone) if request.user.is_authenticated else ZoneInfo('Asia/Kolkata'))
        try:
            return self.get_response(request)
        finally:
            timezone.deactivate()
