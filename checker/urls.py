from django.urls import path
from .views import check_resume

urlpatterns = [
    path('check-resume/', check_resume, name='check-resume'),
]