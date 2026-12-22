import random
from datetime import date, timedelta
from decimal import Decimal

from django.core.management.base import BaseCommand
from django.db import transaction

from finance.models import Category, Details, Account, Operation


class Command(BaseCommand):
    help = 'Генерация тестовых операций за 2026 год (январь — сегодня)'

    def add_arguments(self, parser):
        parser.add_argument(
            '--per-month', type=int, default=35,
            help='Сколько операций на месяц (по умолчанию 35)',
        )
        parser.add_argument(
            '--clear', action='store_true',
            help='Удалить все существующие операции перед генерацией',
        )

    def handle(self, *args, **options):
        per_month = options['per_month']

        if options['clear']:
            deleted, _ = Operation.objects.all().delete()
            self.stdout.write(self.style.WARNING(f'Удалено операций: {deleted}'))

        # --- Справочники ---
        categories = {c.name: c for c in Category.objects.all()}
        details = {d.name: d for d in Details.objects.all()}
        accounts = {a.name: a for a in Account.objects.all()}

        if not categories or not details or not accounts:
            self.stdout.write(self.style.ERROR(
                'Справочники пусты. Сначала заполните category, details, accounts.'
            ))
            return

        # --- Пул шаблонов операций ---
        # (category, details, основной счёт, диапазон сумм)
        # Отрицательные = расход, положительные = приход
        single_templates = [
            ('Супермаркет', 'Корм', 'Сбер', (-2500, -800)),
            ('Супермаркет', 'Одежда', 'ТБ Black', (-9000, -1500)),
            ('Обед', 'Кафе и Ресторан', 'Сбер', (-2500, -400)),
            ('Обед', 'Обед', 'ТБ Black', (-1200, -300)),
            ('Транспорт', 'Бензин', 'ТБ Black', (-5000, -1500)),
            ('Транспорт', 'Мойка', 'ТБ Black', (-1500, -500)),
            ('Транспорт', 'Платная дорога', 'ТБ Black', (-1200, -200)),
            ('Авто', 'ТО', 'ТБ Black', (-15000, -3000)),
            ('Авто', 'Гараж', 'Сбер', (-4000, -1000)),
            ('Авто', 'ОСАГО', 'ТБ Black', (-9000, -5000)),
            ('Здоровье', 'Аптека', 'Сбер', (-3000, -400)),
            ('Здоровье', 'Клиника', 'Сбер', (-9000, -1500)),
            ('Здоровье', 'Бассейн', 'Сбер', (-3000, -800)),
            ('Связь', 'МТС', 'Сбер', (-900, -300)),
            ('Связь', '2КОМ', 'Сбер', (-900, -300)),
            ('Связь', 'МГТС, Раменки', 'Сбер', (-900, -300)),
            ('Раменки', 'Квартплата', 'Сбер', (-12000, -4000)),
            ('Раменки', 'Дом', 'Сбер', (-4000, -800)),
            ('Раменки', 'Ремонт', 'ТБ Black', (-15000, -2000)),
            ('Раменки', 'МЭС', 'Сбер', (-1200, -400)),
            ('Прочее', 'Прочее', 'Наличные', (-5000, -300)),
            ('Прочее', 'Оповещение', 'Сбер', (-300, -50)),
            ('Прочее', 'Обслуживание карты', 'Сбер', (-300, -50)),
            ('Малинки', 'Корм', 'Сбер', (-5000, -800)),
            ('Малинки', 'Аптека', 'Сбер', (-3000, -500)),
            ('Наташа', 'Цветы', 'Сбер', (-6000, -1000)),
            ('Наташа', 'Кафе и Ресторан', 'ТБ Black', (-5000, -1000)),
            ('Помощь', 'Маше', 'Сбер', (-10000, -2000)),
            ('Помощь', 'Приют', 'Сбер', (-5000, -500)),
            ('Помощь', 'Фонд', 'Сбер', (-5000, -500)),
            ('НЕКСТБИ', 'Сервис', 'Сбер', (-10000, -1000)),
            ('НЕКСТБИ', 'ИнтэлВэй', 'Сбер', (-10000, -1000)),
            # Приходы
            ('Приход', 'ЗП', 'Сбер', (150000, 250000)),
            ('Приход', 'Кэшбэк', 'ТБ Black', (300, 2500)),
            ('Приход', 'Проценты', 'Альфа накопит', (100, 3000)),
            ('Приход', 'ДР', 'Сбер', (3000, 15000)),
        ]

        # Переводы между своими счетами: сумма уходит в минус с одного счёта
        # и приходит в плюс на другой(ие). Итог = 0.
        transfer_templates = [
            ('Банк', 'Операция', 'Сбер', 'ТБ накопит', (5000, 30000)),
            ('Банк', 'Операция', 'Сбер', 'Альфа вклад', (5000, 40000)),
            ('Банк', 'Операция', 'ТБ Black', 'ТБ накопит', (3000, 20000)),
            ('Банк', 'Операция', 'Альфа', 'Альфа вклад', (5000, 25000)),
            ('Банк', 'Операция', 'ВТБ Мир', 'ВТБ вклад', (5000, 20000)),
        ]

        # Смешанные оплаты: часть с одного счёта, часть с другого (2 счёта)
        mixed_templates = [
            ('Супермаркет', 'Одежда', 'ТБ Black', 'Наличные', (-9000, -2000)),
            ('Супермаркет', 'Корм', 'Сбер', 'Наличные', (-4000, -1000)),
            ('Обед', 'Кафе и Ресторан', 'ТБ Black', 'Наличные', (-3000, -800)),
            ('Авто', 'Бензин', 'Сбер', 'Наличные', (-5000, -1500)),
            ('Раменки', 'Ремонт', 'ТБ Black', 'Наличные', (-15000, -3000)),
        ]

        # Разбивка перевода на 2 получателя (для account_1 + account_2)
        split_transfer_templates = [
            ('Банк', 'Операция', 'Сбер', ['ТБ накопит', 'ТБ вклад'], (6000, 25000)),
            ('Банк', 'Операция', 'ТБ Black', ['Альфа вклад', 'ВТБ вклад'], (5000, 20000)),
        ]

        start = date(2026, 1, 1)
        today = date.today()

        # Строим все даты по месяцам
        month_dates = {}
        cur = start
        while cur <= today:
            month_dates.setdefault((cur.year, cur.month), []).append(cur)
            cur += timedelta(days=1)

        created = 0

        with transaction.atomic():
            for (year, month), dates in sorted(month_dates.items()):
                for _ in range(per_month):
                    op_date = random.choice(dates)
                    roll = random.random()

                    if roll < 0.72:
                        # Обычная односчётная операция
                        cat_name, det_name, acc_name, (lo, hi) = random.choice(single_templates)
                        op = self._build_single(
                            op_date, categories, details, accounts,
                            cat_name, det_name, acc_name, lo, hi,
                        )

                    elif roll < 0.86:
                        # Перевод на один другой счёт (2 счёта, sum = 0)
                        cat_name, det_name, from_name, to_name, (lo, hi) = random.choice(transfer_templates)
                        op = self._build_transfer(
                            op_date, categories, details, accounts,
                            cat_name, det_name, from_name, [to_name], lo, hi,
                            split=False,
                        )

                    elif roll < 0.94:
                        # Смешанная оплата (2 счёта, sum != 0)
                        cat_name, det_name, acc1_name, acc2_name, (lo, hi) = random.choice(mixed_templates)
                        op = self._build_mixed(
                            op_date, categories, details, accounts,
                            cat_name, det_name, acc1_name, acc2_name, lo, hi,
                        )

                    else:
                        # Перевод, разбитый на 2 получателя (3 счёта)
                        cat_name, det_name, from_name, to_names, (lo, hi) = random.choice(split_transfer_templates)
                        op = self._build_transfer(
                            op_date, categories, details, accounts,
                            cat_name, det_name, from_name, to_names, lo, hi,
                            split=True,
                        )

                    if op is not None:
                        created += 1

        self.stdout.write(self.style.SUCCESS(
            f'Создано операций: {created} (январь — {today:%d.%m.%Y})'
        ))

    # --- Вспомогательные методы ---

    def _rand_money(self, lo, hi):
        cents = random.randint(lo * 100, hi * 100)
        return Decimal(cents) / Decimal(100)

    def _get(self, mapping, name):
        return mapping.get(name)

    def _build_single(self, op_date, categories, details, accounts,
                      cat_name, det_name, acc_name, lo, hi):
        c = self._get(categories, cat_name)
        d = self._get(details, det_name)
        a = self._get(accounts, acc_name)
        if not (c and d and a):
            return None
        value = self._rand_money(lo, hi)
        return Operation.objects.create(
            date=op_date,
            category=c,
            details=d,
            account=a,
            value=value,
            notes='',
        )

    def _build_transfer(self, op_date, categories, details, accounts,
                        cat_name, det_name, from_name, to_names, lo, hi,
                        split=False):
        c = self._get(categories, cat_name)
        d = self._get(details, det_name)
        from_acc = self._get(accounts, from_name)
        tos = [self._get(accounts, n) for n in to_names]
        if not (c and d and from_acc) or any(t is None for t in tos):
            return None

        total = self._rand_money(lo, hi)

        if split and len(tos) >= 2:
            # Разбиваем сумму на 2 части
            first = (total / 2).quantize(Decimal('0.01'))
            second = total - first
            return Operation.objects.create(
                date=op_date,
                category=c,
                details=d,
                account=from_acc, value=-total,
                account_1=tos[0], value_1=first,
                account_2=tos[1], value_2=second,
                notes='Перевод (разбит на 2 счёта)',
            )
        else:
            return Operation.objects.create(
                date=op_date,
                category=c,
                details=d,
                account=from_acc, value=-total,
                account_1=tos[0], value_1=total,
                notes='Перевод',
            )

    def _build_mixed(self, op_date, categories, details, accounts,
                     cat_name, det_name, acc1_name, acc2_name, lo, hi):
        c = self._get(categories, cat_name)
        d = self._get(details, det_name)
        a1 = self._get(accounts, acc1_name)
        a2 = self._get(accounts, acc2_name)
        if not (c and d and a1 and a2):
            return None

        total = self._rand_money(lo, hi)  # отрицательное
        # Разбиваем: ~60% на первую карту, остальное — наличные
        first = (total * Decimal('0.6')).quantize(Decimal('0.01'))
        second = total - first
        return Operation.objects.create(
            date=op_date,
            category=c,
            details=d,
            account=a1, value=first,
            account_1=a2, value_1=second,
            notes='Смешанная оплата',
        )