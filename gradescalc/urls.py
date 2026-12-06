from django.urls import path

from . import views

app_name = "gradescalc"

urlpatterns = [
    path("", views.home, name="home"),
    path("jhs/", views.jhs, name="jhs"),
    path("shs/", views.shs_track, name="shs_track"),
    path("shs/<str:track>/", views.shs_grade, name="shs_grade"),
    path("shs/<str:track>/<int:grade>/", views.shs_workspace, name="shs_workspace"),
    path("api/compute/", views.compute, name="compute"),
    path("report/", views.report, name="report"),
]
