from django.db import models

from django.db import models
from django.db.models import F
from django.db.models.functions import Coalesce


class Category(models.Model):
    id = models.BigAutoField(primary_key=True)
    name = models.CharField(max_length=255, unique=True)

    class Meta:
        managed = False
        db_table = 'category'
        verbose_name = 'Категория'
        verbose_name_plural = 'Категории'
        ordering = ('name',)

    def __str__(self):
        return self.name


class Details(models.Model):
    id = models.BigAutoField(primary_key=True)
    name = models.CharField(max_length=255, unique=True)

    class Meta:
        managed = False
        db_table = 'details'
        verbose_name = 'Деталь'
        verbose_name_plural = 'Детали'
        ordering = ('name',)

    def __str__(self):
        return self.name


class Account(models.Model):
    id = models.BigAutoField(primary_key=True)
    name = models.CharField(max_length=255, unique=True)

    class Meta:
        managed = False
        db_table = 'accounts'
        verbose_name = 'Счёт'
        verbose_name_plural = 'Счета'
        ordering = ('name',)

    def __str__(self):
        return self.name


class Operation(models.Model):
    id = models.BigAutoField(primary_key=True)
    date = models.DateField()
    category = models.ForeignKey(
        Category, on_delete=models.RESTRICT, db_column='category_id',
    )
    details = models.ForeignKey(
        Details, on_delete=models.RESTRICT, db_column='details_id',
    )

    account = models.ForeignKey(
        Account, on_delete=models.RESTRICT, db_column='account',
        related_name='operations_main',
    )
    value = models.DecimalField(max_digits=14, decimal_places=2)

    account_1 = models.ForeignKey(
        Account, on_delete=models.RESTRICT, db_column='account_1',
        null=True, blank=True, related_name='operations_1',
    )
    value_1 = models.DecimalField(max_digits=14, decimal_places=2, null=True, blank=True)

    account_2 = models.ForeignKey(
        Account, on_delete=models.RESTRICT, db_column='account_2',
        null=True, blank=True, related_name='operations_2',
    )
    value_2 = models.DecimalField(max_digits=14, decimal_places=2, null=True, blank=True)

    account_3 = models.ForeignKey(
        Account, on_delete=models.RESTRICT, db_column='account_3',
        null=True, blank=True, related_name='operations_3',
    )
    value_3 = models.DecimalField(max_digits=14, decimal_places=2, null=True, blank=True)

    sum = models.GeneratedField(
        expression=(
            F('value')
            + Coalesce(F('value_1'), 0)
            + Coalesce(F('value_2'), 0)
            + Coalesce(F('value_3'), 0)
        ),
        output_field=models.DecimalField(max_digits=14, decimal_places=2),
        db_persist=True,
    )

    notes = models.TextField(null=True, blank=True)

    class Meta:
        managed = False
        db_table = 'operations'
        verbose_name = 'Операция'
        verbose_name_plural = 'Операции'
        ordering = ('-date', '-id')

    def __str__(self):
        return f'{self.date} | {self.category} | {self.sum}'
