from django.urls import path
from . import views
app_name = "accounts"

urlpatterns = [
    path("register/", views.request_otp, name="request_otp"),
    path("login/", views.login_view, name="login"),
    path("verify/", views.verify_otp_view, name="verify_otp"),
    path("set-password/", views.set_password_view, name="set_password"),
    path("logout/", views.logout_view, name="logout"),
    path("password-reset/", views.password_reset_view, name="password_reset"),
    path("password-reset/confirm/", views.password_reset_confirm_view, name="password_reset_confirm"),
    path("profile/", views.edit_profile, name="edit_profile"),
    path("change-password/", views.change_password_view, name="change_password"),
    
]