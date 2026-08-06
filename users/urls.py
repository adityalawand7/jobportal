from django.urls import path

# API views — DRF-wrapped with Swagger documentation
from .api_views import register_user, login_user

# HTML page views — original Django template views (unchanged)
from .views import login_page, logout_user, profile_page, edit_profile_page

urlpatterns = [
    # JSON API endpoints (now served by DRF api_views)
    path("register/", register_user),
    path("login/", login_user),

    # HTML page endpoints (still served by original views.py)
    path("login/page/", login_page),
    path("logout/", logout_user),
    path("profile/", profile_page),
    path("profile/edit/", edit_profile_page),
]