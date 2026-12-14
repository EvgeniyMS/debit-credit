from decimal import Decimal
from django.db import connection
from django.shortcuts import render, redirect, get_object_or_404
from django.http import JsonResponse
from .models import Operation
from .forms import OperationForm
from django.http import HttpResponse

def dashboard(request):
    # 1. Обработка добавления/редактирования
    operation_id = request.POST.get('operation_id') # Скрытое поле для ID (если редактируем)
    
    if request.method == 'POST':
        if 'delete_id' in request.POST:
            # Удаление
            op = get_object_or_404(Operation, id=request.POST['delete_id'])
            op.delete()
            return redirect('dashboard')
        else:
            # Создание или обновление
            instance = Operation.objects.get(id=operation_id) if operation_id else None
            form = OperationForm(request.POST, instance=instance)
            if form.is_valid():
                form.save()
                return redirect('dashboard')
            # Если форма невалидна, передаем ее с ошибками в контекст
    else:
        form = OperationForm()

    # 2. Получение данных для дашборда (ваш старый код)
    with connection.cursor() as cursor:
        cursor.execute("SELECT account_id, account, balance, operations_count FROM v_account_balances ORDER BY account")
        balances = [{'account_id': r[0], 'account': r[1], 'balance': r[2], 'operations_count': r[3]} for r in cursor.fetchall()]
        total_balance = sum((b['balance'] for b in balances), Decimal(0))

        cursor.execute("SELECT month, category_id, category, income, expense, net, operations_count FROM v_monthly_by_category ORDER BY month DESC, category")
        monthly = [{'month': r[0], 'category_id': r[1], 'category': r[2], 'income': r[3], 'expense': r[4], 'net': r[5], 'operations_count': r[6]} for r in cursor.fetchall() if r[3] != 0 or r[4] != 0]

    by_month = {}
    for row in monthly:
        m = row['month']
        if m not in by_month:
            by_month[m] = {'income': Decimal(0), 'expense': Decimal(0)}
        by_month[m]['income'] += row['income']
        by_month[m]['expense'] += row['expense']

    months_sorted = sorted(by_month.keys())[-12:]
    chart_data = {
        'labels': [m.strftime('%Y-%m') for m in months_sorted],
        'income': [float(by_month[m]['income']) for m in months_sorted],
        'expense': [abs(float(by_month[m]['expense'])) for m in months_sorted],
    }

    # 3. Получение последних 20 операций для таблицы
    recent_operations = Operation.objects.select_related(
        'category', 'details', 'account', 'account_1', 'account_2', 'account_3'
    ).order_by('-date', '-id')[:20]

    context = {
        'balances': balances,
        'total_balance': total_balance,
        'monthly': monthly,
        'chart_data': chart_data,
        'form': form,
        'recent_operations': recent_operations,
    }
    return render(request, 'finance/dashboard.html', context)

def edit_operation(request, pk):
    """Возвращает страницу с открытым модальным окном для редактирования (упрощенный вариант)"""
    # Для простоты мы просто редиректим на главную с GET-параметром ?edit=ID, 
    # но лучше использовать JS для заполнения формы. Пока сделаем серверный вариант.
    operation = get_object_or_404(Operation, pk=pk)
    form = OperationForm(instance=operation)
    
    # Дублируем логику dashboard для контекста...
    # (В идеале вынести в отдельную функцию, но для простоты продублируем)
    # ... (вставьте сюда получение balances, monthly, chart_data, recent_operations как выше)
    
    # Чтобы не дублировать код, просто вернем render с тем же шаблоном и флагом.
    # Но проще всего использовать JS для заполнения формы.
    pass

def load_more_operations(request):
    offset = int(request.GET.get('offset', 0))
    limit = 20
    
    # Получаем следующие 20 операций, пропуская offset
    operations = Operation.objects.select_related(
        'category', 'details', 'account', 'account_1', 'account_2', 'account_3'
    ).order_by('-date', '-id')[offset:offset+limit]
    
    # Если операций больше нет, возвращаем пустую строку
    if not operations:
        return HttpResponse('')
    
    return render(request, 'finance/_operation_rows.html', {'recent_operations': operations})