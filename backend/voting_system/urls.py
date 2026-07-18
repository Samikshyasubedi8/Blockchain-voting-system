from django.urls import path, include
from rest_framework.routers import DefaultRouter
from . import views

router = DefaultRouter()
router.register(r'auth', views.AuthViewSet, basename='auth')
router.register(r'students', views.StudentViewSet, basename='students')
router.register(r'candidates', views.CandidateViewSet, basename='candidates')
router.register(r'elections', views.ElectionViewSet, basename='elections')
router.register(r'voting', views.VotingViewSet, basename='voting')
router.register(r'blockchain', views.BlockchainViewSet, basename='blockchain')
router.register(r'results', views.ResultsViewSet, basename='results')
router.register(r'upload', views.StudentUploadViewSet, basename='upload')
router.register(r'dashboard', views.AdminDashboardViewSet, basename='dashboard')

urlpatterns = [
    path('auth/login/', AuthViewSet.as_view({'post': 'login'}), name='login'),
    path('', include(router.urls)),
    path('auth/change-password/', AuthViewSet.as_view({'post': 'change_password'}), name='change-password'),
]