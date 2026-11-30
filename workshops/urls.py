"""URL routing for workshops app."""

from django.urls import path

from . import views

app_name = "workshops"

urlpatterns = [
    path("", views.workshop_list, name="list"),
    path("workshops/create/", views.workshop_create, name="create"),
    path("workshops/<int:pk>/", views.workshop_detail, name="detail"),
    path("workshops/<int:pk>/edit/", views.workshop_update, name="update"),
    path("workshops/<int:pk>/delete/", views.workshop_delete, name="delete"),
    path(
        "workshops/<int:pk>/reserve/",
        views.toggle_seat_reservation,
        name="toggle_reserve",
    ),
    path("proposals/", views.proposal_list, name="proposal_list"),
    path("proposals/submit/", views.proposal_create, name="proposal_create"),
    path(
        "proposals/<int:pk>/status/<str:status>/",
        views.proposal_update_status,
        name="proposal_status",
    ),
]
