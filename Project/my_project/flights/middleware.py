from django.http import HttpResponseForbidden
from django.conf import settings

class IPMiddleware:
    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        x_forwarded_for = request.META.get('HTTP_X_FORWARDED_FOR')
        if x_forwarded_for:
            ip = x_forwarded_for.split(',')[0].strip()
        else:
            ip = request.META.get('REMOTE_ADDR')

        # Білий список IP (береться з settings.py)
        allowed_ips = getattr(settings, 'ALLOWED_WHITELIST_IPS', ['127.0.0.1'])

        # Перевірка (ігноруємо адмінку для зручності налаштування)
        if ip not in allowed_ips and not request.path.startswith('/admin/'):
            return HttpResponseForbidden(f"Доступ заборонено. Ваш IP ({ip}) відсутній у білому списку.")

        return self.get_response(request)
