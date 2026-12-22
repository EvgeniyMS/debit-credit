import csv
from datetime import datetime
from decimal import Decimal
from io import BytesIO, StringIO

from django.db.models import Q
from django.http import HttpResponse
from openpyxl import Workbook
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.utils import get_column_letter

from .models import Operation

# Названия колонок в одном месте — чтобы CSV и Excel не расходились
COLUMNS = [
    ('id', 'ID'),
    ('date', 'Дата'),
    ('category', 'Категория'),
    ('details', 'Деталь'),
    ('account', 'Счёт'),
    ('value', 'Сумма'),
    ('account_1', 'Счёт 1'),
    ('value_1', 'Сумма 1'),
    ('account_2', 'Счёт 2'),
    ('value_2', 'Сумма 2'),
    ('account_3', 'Счёт 3'),
    ('value_3', 'Сумма 3'),
    ('sum', 'Итог'),
    ('notes', 'Примечание'),
]


def filter_operations(request):
    """Возвращает QuerySet операций с учётом GET-параметров."""
    qs = Operation.objects.select_related(
        'category', 'details',
        'account', 'account_1', 'account_2', 'account_3',
    ).order_by('-date', '-id')

    date_from = request.GET.get('date_from')
    date_to = request.GET.get('date_to')
    category = request.GET.get('category')
    details = request.GET.get('details')
    account = request.GET.get('account')

    if date_from:
        try:
            qs = qs.filter(date__gte=datetime.strptime(date_from, '%Y-%m-%d').date())
        except ValueError:
            pass
    if date_to:
        try:
            qs = qs.filter(date__lte=datetime.strptime(date_to, '%Y-%m-%d').date())
        except ValueError:
            pass
    if category:
        qs = qs.filter(category_id=category)
    if details:
        qs = qs.filter(details_id=details)
    if account:
        qs = qs.filter(
            Q(account_id=account) | Q(account_1_id=account) |
            Q(account_2_id=account) | Q(account_3_id=account)
        )
    return qs


def _row_values(op):
    return [
        op.id,
        op.date.strftime('%Y-%m-%d') if op.date else '',
        op.category.name if op.category else '',
        op.details.name if op.details else '',
        op.account.name if op.account else '',
        f'{op.value:.2f}' if op.value is not None else '',
        op.account_1.name if op.account_1 else '',
        f'{op.value_1:.2f}' if op.value_1 is not None else '',
        op.account_2.name if op.account_2 else '',
        f'{op.value_2:.2f}' if op.value_2 is not None else '',
        op.account_3.name if op.account_3 else '',
        f'{op.value_3:.2f}' if op.value_3 is not None else '',
        f'{op.sum:.2f}' if op.sum is not None else '',
        op.notes or '',
    ]


def export_csv(request):
    qs = filter_operations(request)

    # BOM (utf-8-sig) — чтобы Excel на Windows сразу открыл кириллицу без «кракозябр»
    response = HttpResponse(content_type='text/csv; charset=utf-8-sig')
    response['Content-Disposition'] = (
        f'attachment; filename="operations_{datetime.now():%Y%m%d_%H%M%S}.csv"'
    )
    response.write('\ufeff')  # BOM

    writer = csv.writer(response, delimiter=';', quoting=csv.QUOTE_MINIMAL)
    writer.writerow([title for _, title in COLUMNS])
    for op in qs.iterator():
        writer.writerow(_row_values(op))
    return response


def export_xlsx(request):
    qs = filter_operations(request)

    wb = Workbook()
    ws = wb.active
    ws.title = 'Операции'

    header_font = Font(bold=True, color='FFFFFF')
    header_fill = PatternFill('solid', fgColor='336699')
    header_alignment = Alignment(horizontal='center', vertical='center')

    ws.append([title for _, title in COLUMNS])
    for cell in ws[1]:
        cell.font = header_font
        cell.fill = header_fill
        cell.alignment = header_alignment

    for op in qs.iterator():
        ws.append(_row_values(op))

    # Формат чисел для колонок с суммами
    money_cols = {'F', 'H', 'J', 'L', 'M'}  # Сумма, Сумма1..3, Итог
    for row in ws.iter_rows(min_row=2):
        for cell in row:
            if cell.column_letter in money_cols and cell.value not in ('', None):
                try:
                    cell.value = float(cell.value)
                    cell.number_format = '#,##0.00'
                except (TypeError, ValueError):
                    pass

    # Автоширина колонок (грубо, по максимальной длине)
    for idx, (field, _) in enumerate(COLUMNS, start=1):
        letter = get_column_letter(idx)
        max_len = len(_.replace(' ', '')) if _ else 8
        for row in ws.iter_rows(min_col=idx, max_col=idx, values_only=True):
            v = row[0]
            if v is not None:
                max_len = max(max_len, len(str(v)))
        ws.column_dimensions[letter].width = min(max_len + 2, 40)

    # Закрепим шапку
    ws.freeze_panes = 'A2'
    ws.auto_filter.ref = ws.dimensions

    buf = BytesIO()
    wb.save(buf)
    buf.seek(0)

    response = HttpResponse(
        buf.getvalue(),
        content_type='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet',
    )
    response['Content-Disposition'] = (
        f'attachment; filename="operations_{datetime.now():%Y%m%d_%H%M%S}.xlsx"'
    )
    return response