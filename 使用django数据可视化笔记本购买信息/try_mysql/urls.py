from django.urls import path
from try_mysql import views

urlpatterns = [
    path("", views.index, name="index"),
    path("cpu-analysis/", views.cpu_analysis, name="cpu_analysis"),
    path("screen-analysis/", views.screen_analysis, name="screen_analysis"),
    path("brand-analysis/", views.brand_analysis, name="brand_analysis"),
    path("product-type-analysis/", views.product_type_analysis, name="product_type_analysis"),
]