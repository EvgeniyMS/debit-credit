from decimal import Decimal
from django.db import connection
from django.db.models import Q
from django.core.paginator import Paginator
from django.shortcuts import render, redirect, get_object_or_404
from django.http import HttpResponse
from .models import Operation, Category, Details, Account
from .forms import OperationForm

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

def all_operations(request):
    # Обработка POST (добавление/удаление) — можно переиспользовать логику dashboard
    if request.method == 'POST':
        if 'delete_id' in request.POST:
            op = get_object_or_404(Operation, id=request.POST['delete_id'])
            op.delete()
            return redirect(request.get_full_path())
        
        operation_id = request.POST.get('operation_id')
        instance = Operation.objects.get(id=operation_id) if operation_id else None
        form = OperationForm(request.POST, instance=instance)
        if form.is_valid():
            form.save()
            return redirect(request.get_full_path())
    else:
        form = OperationForm()

    # --- Фильтры ---
    qs = Operation.objects.select_related(
        'category', 'details', 'account', 'account_1', 'account_2', 'account_3'
    )

    date_from = request.GET.get('date_from')
    date_to = request.GET.get('date_to')
    category_id = request.GET.get('category')
    details_id = request.GET.get('details')
    account_id = request.GET.get('account')
    search = request.GET.get('search', '').strip()

    if date_from:
        qs = qs.filter(date__gte=date_from)
    if date_to:
        qs = qs.filter(date__lte=date_to)
    if category_id:
        qs = qs.filter(category_id=category_id)
    if details_id:
        qs = qs.filter(details_id=details_id)
    if account_id:
        # Счёт может быть в любой из 4 позиций
        qs = qs.filter(
            Q(account_id=account_id) |
            Q(account_1_id=account_id) |
            Q(account_2_id=account_id) |
            Q(account_3_id=account_id)
        )
    if search:
        qs = qs.filter(notes__icontains=search)

    qs = qs.order_by('-date', '-id')

    # --- Пагинация ---
    paginator = Paginator(qs, 50)
    page_number = request.GET.get('page', 1)
    page_obj = paginator.get_page(page_number)

    # --- Справочники для выпадающих списков ---
    categories = Category.objects.all()
    details_all = Details.objects.all()
    accounts_all = Account.objects.all()

    # Сохраняем текущие фильтры для пагинации
    query_params = request.GET.copy()
    query_params.pop('page', None)

    context = {
        'page_obj': page_obj,
        'form': form,
        'categories': categories,
        'details_all': details_all,
        'accounts_all': accounts_all,
        'filters': {
            'date_from': date_from or '',
            'date_to': date_to or '',
            'category': category_id or '',
            'details': details_id or '',
            'account': account_id or '',
            'search': search,
        },
        'query_params': query_params.urlencode(),
    }
    return render(request, 'finance/all_operations.html', context)

from django.db import connection
from django.shortcuts import render

MONTH_NAMES = ['янв', 'фев', 'мар', 'апр', 'май', 'июн', 'июл', 'авг', 'сен', 'окт', 'ноя', 'дек']

def fmt_money(v):
    """Формат как в Excel: 127 298р., -2 700р., пусто для 0."""
    if v is None or v == 0:
        return ''
    # Если копейки нулевые — выводим целое, иначе 2 знака
    if v == v.to_integral_value():
        s = f"{int(v):,}".replace(",", "\u00a0")
    else:
        s = f"{v:,.2f}".replace(",", "\u00a0").replace(".", ",")
    return f"{s}р."


def pivot_report(request):
    with connection.cursor() as cursor:
        # Все доступные годы
        cursor.execute(
            "SELECT DISTINCT EXTRACT(YEAR FROM date)::int "
            "FROM operations ORDER BY 1 DESC"
        )
        years = [r[0] for r in cursor.fetchall()]

        # Выбранный год (из GET, иначе текущий/последний доступный)
        raw_year = request.GET.get('year')
        if raw_year and raw_year.isdigit():
            selected_year = int(raw_year)
        elif years:
            selected_year = years[0]
        else:
            import datetime
            selected_year = datetime.date.today().year

        # Агрегация по месяцу, категории и детали
        cursor.execute("""
            SELECT
                EXTRACT(MONTH FROM o.date)::int AS m,
                c.id, c.name,
                d.id, d.name,
                SUM(o.sum) AS total
            FROM operations o
            JOIN category c ON c.id = o.category_id
            JOIN details  d ON d.id = o.details_id
            WHERE EXTRACT(YEAR FROM o.date)::int = %s
            GROUP BY m, c.id, c.name, d.id, d.name
            ORDER BY c.id, d.id
        """, [selected_year])
        raw_rows = cursor.fetchall()

    # Собираем дерево: category_id -> {name, months: [12], details: {details_id -> ...}}
    categories = {}
    for m, cid, cname, did, dname, total in raw_rows:
        cat = categories.setdefault(cid, {
            'id': cid,
            'name': cname,
            'months': [0] * 12,
            'details': {},
        })
        det = cat['details'].setdefault(did, {
            'id': did,
            'name': dname,
            'months': [0] * 12,
        })
        # Decimal + Decimal; начинаем с int 0, поэтому приведём к Decimal
        from decimal import Decimal
        val = total if isinstance(total, Decimal) else Decimal(str(total))
        det['months'][m - 1] += val
        cat['months'][m - 1] += val

    # Преобразуем в список строк, отбрасывая строки, где все месяцы = 0
    pivot_categories = []
    col_totals = [0] * 12
    grand_total = 0

    from decimal import Decimal
    col_totals = [Decimal(0)] * 12
    grand_total = Decimal(0)

    for cid in sorted(categories.keys()):
        cat = categories[cid]
        detail_rows = []
        for did in sorted(cat['details'].keys()):
            det = cat['details'][did]
            if all(v == 0 for v in det['months']):
                continue
            formatted = [fmt_money(v) for v in det['months']]
            row_total = sum(det['months'], Decimal(0))
            detail_rows.append({
                'id': did,
                'name': det['name'],
                'cells': formatted,
                'total': fmt_money(row_total),
                'is_negative': row_total < 0,
            })
        if not detail_rows and all(v == 0 for v in cat['months']):
            continue
        cat_total = sum(cat['months'], Decimal(0))
        cat_formatted = [fmt_money(v) for v in cat['months']]
        # Обновляем итоги по столбцам и общий
        for i, v in enumerate(cat['months']):
            col_totals[i] += v
        grand_total += cat_total

        pivot_categories.append({
            'id': cid,
            'name': cat['name'],
            'cells': cat_formatted,
            'total': fmt_money(cat_total),
            'is_negative': cat_total < 0,
            'details': detail_rows,
        })

        context = {
            'years': years or [selected_year],
            'selected_year': selected_year,
            'month_names': MONTH_NAMES,
            'categories': pivot_categories,
            'col_totals': [{'text': fmt_money(v), 'neg': v < 0} for v in col_totals],
            'grand_total': fmt_money(grand_total),
            'grand_total_neg': grand_total < 0,
        }
        return render(request, 'finance/pivot.html', context)