"""
URL configuration for debit_credit project.

The `urlpatterns` list routes URLs to views. For more information please see:
    https://docs.djangoproject.com/en/6.1/topics/http/urls/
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
from django.urls import path, include
from finance import views
# from finance import views as finance_views
from finance import export as finance_export
from finance import backup as finance_backup

urlpatterns = [
    path('admin/', admin.site.urls),
    path('', views.dashboard, name='dashboard'),
    path('operations/', views.all_operations, name='all_operations'),
    path('operations/load-more/', views.load_more_operations, name='load_more_operations'),
    path('reports/pivot/', views.pivot_report, name='pivot_report'),
    path('api/', include('finance.api_urls')),
    path('operations/export/csv/', finance_export.export_csv, name='export_csv'),
    path('operations/export/xlsx/', finance_export.export_xlsx, name='export_xlsx'),
    path('operations/backup/', finance_backup.create_db_backup, name='create_db_backup'),    
]