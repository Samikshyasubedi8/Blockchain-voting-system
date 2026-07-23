"""
URL configuration for config project.
"""
from django.contrib import admin
from django.urls import path, include
from django.conf import settings
from django.conf.urls.static import static
from voting_system import views

# ========== URL PATTERNS ==========
urlpatterns = [
    path('admin/', admin.site.urls),
    path('api/', include('voting_system.urls')),  
    
    # ========== FUNCTION-BASED ENDPOINTS (outside router) ==========
    path('api/test/', views.test_api, name='test_api'),
    path('api/dashboard/stats/', views.dashboard_stats, name='dashboard_stats'),
]

# ========== MEDIA URLS ==========
urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)