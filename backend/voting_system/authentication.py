from rest_framework import authentication
from rest_framework import exceptions
from .models import User
import jwt
from django.conf import settings

class FirebaseAuthentication(authentication.BaseAuthentication):
    def authenticate(self, request):
        auth_header = request.headers.get('Authorization')
        if not auth_header or not auth_header.startswith('Firebase '):
            return None
        
        token = auth_header.split(' ')[1]
        try:
            # Verify Firebase token (simplified)
            payload = jwt.decode(token, options={"verify_signature": False})
            firebase_uid = payload.get('user_id')
            
            try:
                user = User.objects.get(firebase_uid=firebase_uid)
            except User.DoesNotExist:
                return None
            
            return (user, None)
        except jwt.InvalidTokenError:
            return None

class QRCodeAuthentication(authentication.BaseAuthentication):
    def authenticate(self, request):
        qr_token = request.headers.get('X-QR-Token')
        if not qr_token:
            return None
        
        try:
            # Decode QR token (simplified)
            from cryptography.fernet import Fernet
            import base64
            cipher = Fernet(settings.SECRET_KEY.encode()[:32])
            decrypted = cipher.decrypt(base64.b64decode(qr_token))
            student_id = decrypted.decode()
            
            user = User.objects.get(student_profile__student_id=student_id)
            return (user, None)
        except Exception:
            return None