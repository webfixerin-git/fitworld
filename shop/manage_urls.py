from django.contrib.auth import views as auth_views
from django.urls import path

from . import manage_views as v

app_name = "manage"

urlpatterns = [
    path("", v.dashboard, name="dashboard"),
    path("orders/", v.order_list, name="orders"),
    path("orders/<int:pk>/", v.order_detail, name="order"),
    path("login/", auth_views.LoginView.as_view(template_name="registration/login.html", redirect_authenticated_user=True), name="login"),
    path("logout/", auth_views.LogoutView.as_view(), name="logout"),
]
