from django.urls import path, include
from rest_framework.routers import DefaultRouter
from rest_framework_simplejwt.views import TokenRefreshView, TokenVerifyView
from . import views

# ========== ROUTER ==========
router = DefaultRouter()
router.register(r'auth', views.AuthViewSet, basename='auth')
router.register(r'students', views.StudentViewSet, basename='students')
router.register(r'candidates', views.CandidateViewSet, basename='candidates')
router.register(r'elections', views.ElectionViewSet, basename='elections')
router.register(r'voting', views.VotingViewSet, basename='voting')
router.register(r'blockchain', views.BlockchainViewSet, basename='blockchain')
router.register(r'results', views.ResultsViewSet, basename='results')
router.register(r'upload', views.StudentUploadViewSet, basename='upload')

# ========== URL PATTERNS ==========
urlpatterns = [
    path('', include(router.urls)),
    path('auth/refresh/', TokenRefreshView.as_view(), name='token_refresh'),
    path('auth/verify/', TokenVerifyView.as_view(), name='token_verify'),
]