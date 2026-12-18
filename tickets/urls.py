from django.urls import path
from .views import (
    HealthView,
    TicketListCreateView,
    TicketDetailView,
    ReplyListCreateView,
    StatsView,
)
from .auth_views import RegisterView, LoginView, MeView
from .session_views import SessionLoginView, SessionLogoutView, SessionMeView

urlpatterns = [
    path("health", HealthView.as_view()),
    path("auth/register", RegisterView.as_view()),
    path("auth/login", LoginView.as_view()),
    path("auth/me", MeView.as_view()),
    path("auth/session", SessionLoginView.as_view()),
    path("auth/session/logout", SessionLogoutView.as_view()),
    path("auth/session/me", SessionMeView.as_view()),
    path("api/tickets", TicketListCreateView.as_view()),
    path("api/tickets/stats", StatsView.as_view()),          
    path("api/tickets/<int:pk>", TicketDetailView.as_view()),
    path("api/tickets/<int:ticket_id>/replies", ReplyListCreateView.as_view()),
]