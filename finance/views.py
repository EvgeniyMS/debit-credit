from django.shortcuts import render

# Create your views here.
from decimal import Decimal
from django.db import connection
from django.shortcuts import render


def dashboard(request):
    with connection.cursor() as cursor:
        cursor.execute(
            "SELECT account_id, account, balance, operations_count "
            "FROM v_account_balances ORDER BY account"
        )
        balances = [
            {
                'account_id': row[0],
                'account': row[1],
                'balance': row[2],
                'operations_count': row[3],
            }
            for row in cursor.fetchall()
        ]
        total_balance = sum((b['balance'] for b in balances), Decimal(0))

        cursor.execute(
            "SELECT month, category_id, category, income, expense, net, operations_count "
            "FROM v_monthly_by_category ORDER BY month DESC, category"
        )
        monthly = [
            {
                'month': row[0],
                'category_id': row[1],
                'category': row[2],
                'income': row[3],
                'expense': row[4],
                'net': row[5],
                'operations_count': row[6],
            }
            for row in cursor.fetchall()
            if row[3] != 0 or row[4] != 0   # отбрасываем нулевые строки
        ]

    # Агрегация по месяцам для графика (последние 12 месяцев)
    by_month = {}
    for row in monthly:
        m = row['month']
        if m not in by_month:
            by_month[m] = {'income': Decimal(0), 'expense': Decimal(0)}
        by_month[m]['income'] += row['income']
        by_month[m]['expense'] += row['expense']

    months_sorted = sorted(by_month.keys())[-12:]  # oldest first
    chart_data = {
        'labels': [m.strftime('%Y-%m') for m in months_sorted],
        'income': [float(by_month[m]['income']) for m in months_sorted],
        'expense': [abs(float(by_month[m]['expense'])) for m in months_sorted],
    }

    context = {
        'balances': balances,
        'total_balance': total_balance,
        'monthly': monthly,
        'chart_data': chart_data,
    }
    return render(request, 'finance/dashboard.html', context)
