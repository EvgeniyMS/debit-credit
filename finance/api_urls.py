from django.urls import path
from . import api_views

urlpatterns = [
    path('operations/', api_views.OperationsAPIView.as_view(), name='api_operations'),
    path('operations/by-name/', api_views.OperationsByNameAPIView.as_view(), name='api_operations_by_name'),
    path('balances/', api_views.BalancesAPIView.as_view(), name='api_balances'),
    path('dictionaries/', api_views.DictionariesAPIView.as_view(), name='api_dictionaries'),
]