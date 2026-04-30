"""
URL configuration for on_Class project.

The `urlpatterns` list routes URLs to views. For more information please see:
    https://docs.djangoproject.com/en/4.2/topics/http/urls/
Examples:
Function views
    1. Add an import:  from my_app import views
    2. Add a URL to urlpatterns:  path('', views.home, name='home')
Class-based views
    1. Add an import:  from other_app.views import Home
    2. Add a URL to urlpatterns:  path('', Home.as_view(), name='home')
Including another URLconf
    1. Import the include() function: from django.urls import include, path
    2. Add a URL to urlpatterns:  path('blog/', include('blog.urls'))
"""

from django.contrib import admin
from django.urls import path,include
from try_mysql import views

urlpatterns = [
    path("admin/", admin.site.urls),
    # 指向app的文件里，但是注意，不需要带参数就可访问
    path("",include("try_mysql.urls")),
    path("type_name/",views.question_2,name ="q2")

]
