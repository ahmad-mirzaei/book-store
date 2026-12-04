from django.urls import path
from . import views


urlpatterns = [
    path("about-contact/", views.about_contact, name="about_contact"),
]
