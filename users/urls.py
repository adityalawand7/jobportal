from django.urls import path
from .views import register_user, login_user, login_page

urlpatterns = [
    path("register/", register_user),
    path("login/", login_user),
    path("login/page/", login_page),
]