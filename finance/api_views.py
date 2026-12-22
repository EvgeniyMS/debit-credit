from decimal import Decimal
from django.db import connection
from rest_framework import status
from rest_framework.response import Response
from rest_framework.views import APIView

from .models import Operation, Category, Details, Account
from .api_serializers import OperationIdSerializer, OperationNameSerializer


def _list_operations(request, serializer_class):
    try:
        limit = int(request.query_params.get('limit', 20))
        offset = int(request.query_params.get('offset', 0))
    except (TypeError, ValueError):
        return Response(
            {'detail': 'limit и offset должны быть целыми числами.'},
            status=status.HTTP_400_BAD_REQUEST,
        )

    limit = max(1, min(limit, 200))
    offset = max(0, offset)

    qs = Operation.objects.select_related(
        'category', 'details',
        'account', 'account_1', 'account_2', 'account_3',
    ).order_by('-date', '-id')

    total = qs.count()
    items = qs[offset:offset + limit]
    data = serializer_class(items, many=True).data

    return Response({
        'count': total,
        'limit': limit,
        'offset': offset,
        'results': data,
    })


class OperationsAPIView(APIView):
    serializer_class = OperationIdSerializer

    def get(self, request):
        return _list_operations(request, self.serializer_class)

    def post(self, request):
        serializer = self.serializer_class(data=request.data)
        serializer.is_valid(raise_exception=True)
        op = serializer.save()
        op.refresh_from_db()
        return Response(
            self.serializer_class(op).data,
            status=status.HTTP_201_CREATED,
        )


class OperationsByNameAPIView(APIView):
    serializer_class = OperationNameSerializer

    def get(self, request):
        return _list_operations(request, self.serializer_class)

    def post(self, request):
        serializer = self.serializer_class(data=request.data)
        serializer.is_valid(raise_exception=True)
        op = serializer.save()
        op.refresh_from_db()
        return Response(
            self.serializer_class(op).data,
            status=status.HTTP_201_CREATED,
        )


class BalancesAPIView(APIView):
    def get(self, request):
        with connection.cursor() as cursor:
            cursor.execute(
                "SELECT account_id, account, balance, operations_count "
                "FROM v_account_balances ORDER BY account"
            )
            rows = cursor.fetchall()

        accounts = []
        total = Decimal('0.00')

        for account_id, account, balance, operations_count in rows:
            b = balance if isinstance(balance, Decimal) else Decimal(str(balance))
            total += b
            accounts.append({
                'account_id': account_id,
                'account': account,
                'balance': f'{b:.2f}',
                'operations_count': operations_count,
            })

        return Response({
            'total_balance': f'{total:.2f}',
            'accounts': accounts,
        })


class DictionariesAPIView(APIView):
    """Справочники — чтобы клиенты могли выбирать значения."""
    def get(self, request):
        return Response({
            'categories': list(Category.objects.values('id', 'name')),
            'details': list(Details.objects.values('id', 'name')),
            'accounts': list(Account.objects.values('id', 'name')),
        })