from django.urls import path
from .views import SignUpView, AccountManagementView

urlpatterns = [
    path("signup/", SignUpView.as_view(), name="signup"),
    path("edit_account/", AccountManagementView.as_view(), name="edit_account"),
]
