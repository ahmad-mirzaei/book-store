from django.urls import path
from . import views

urlpatterns = [
    path("login/", views.request_otp, name="request_otp"),
    path("verify/", views.verify_otp_view, name="verify_otp"),
    path("logout/", views.logout_view, name="logout"),
    
]