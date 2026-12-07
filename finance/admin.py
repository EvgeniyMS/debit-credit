from django.contrib import admin

from django.contrib import admin
from .models import Category, Details, Account, Operation


@admin.register(Category)
class CategoryAdmin(admin.ModelAdmin):
    list_display = ('id', 'name')
    search_fields = ('name',)


@admin.register(Details)
class DetailsAdmin(admin.ModelAdmin):
    list_display = ('id', 'name')
    search_fields = ('name',)


@admin.register(Account)
class AccountAdmin(admin.ModelAdmin):
    list_display = ('id', 'name')
    search_fields = ('name',)


@admin.register(Operation)
class OperationAdmin(admin.ModelAdmin):
    list_display = (
        'date', 'category', 'details', 'account', 'value',
        'account_1', 'value_1', 'sum', 'notes',
    )
    list_filter = ('date', 'category', 'details', 'account')
    search_fields = ('notes',)
    date_hierarchy = 'date'
    list_select_related = ('category', 'details', 'account', 'account_1', 'account_2', 'account_3')
    readonly_fields = ('sum',)
    fieldsets = (
        ('Основное', {
            'fields': ('date', 'category', 'details', 'notes'),
        }),
        ('Основной счёт', {
            'fields': ('account', 'value'),
        }),
        ('Дополнительные счета', {
            'description': 'Заполняйте строго по порядку: сначала №1, потом №2, потом №3.',
            'fields': (
                ('account_1', 'value_1'),
                ('account_2', 'value_2'),
                ('account_3', 'value_3'),
            ),
        }),
        ('Итог', {
            'fields': ('sum',),
        }),
    )
