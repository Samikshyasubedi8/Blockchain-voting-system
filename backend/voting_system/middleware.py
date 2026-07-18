from django.utils.deprecation import MiddlewareMixin
from .models import AuditLog
import hashlib

class AuditLogMiddleware(MiddlewareMixin):
    def process_request(self, request):
        if request.user.is_authenticated and request.method != 'GET':
            # Skip logging for certain paths
            skip_paths = ['/api/auth/login', '/api/auth/refresh']
            if not any(request.path.endswith(path) for path in skip_paths):
                AuditLog.objects.create(
                    user=request.user,
                    action=f'{request.method}_{request.path}',
                    details={'data': request.POST.dict()},
                    ip_address=self.get_client_ip(request),
                    device_info=request.META.get('HTTP_USER_AGENT', '')
                )
    
    def get_client_ip(self, request):
        x_forwarded_for = request.META.get('HTTP_X_FORWARDED_FOR')
        if x_forwarded_for:
            ip = x_forwarded_for.split(',')[0]
        else:
            ip = request.META.get('REMOTE_ADDR')
        return ip

class DeviceTrackingMiddleware(MiddlewareMixin):
    def process_request(self, request):
        if request.user.is_authenticated:
            # Generate device fingerprint
            user_agent = request.META.get('HTTP_USER_AGENT', '')
            accept_language = request.META.get('HTTP_ACCEPT_LANGUAGE', '')
            fingerprint_string = f"{user_agent}{accept_language}"
            fingerprint = hashlib.sha256(fingerprint_string.encode()).hexdigest()
            
            request.user.device_fingerprint = fingerprint
            request.user.save(update_fields=['device_fingerprint'])