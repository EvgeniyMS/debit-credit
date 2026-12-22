from rest_framework import serializers
from .models import Category, Details, Account, Operation


def validate_account_pairs(attrs):
    errors = {}
    pairs = [
        ('account_1', 'value_1', '№1'),
        ('account_2', 'value_2', '№2'),
        ('account_3', 'value_3', '№3'),
    ]

    for acc_field, val_field, label in pairs:
        acc = attrs.get(acc_field)
        val = attrs.get(val_field)
        if (acc is None) != (val is None):
            errors[acc_field] = (
                f'Для счёта {label} должны быть заполнены и счёт, и сумма.'
            )

    if attrs.get('account_2') is not None and attrs.get('account_1') is None:
        errors['account_2'] = 'Нельзя заполнить счёт №2, не заполнив счёт №1.'
    if attrs.get('account_3') is not None and attrs.get('account_2') is None:
        errors['account_3'] = 'Нельзя заполнить счёт №3, не заполнив счёт №2.'

    if errors:
        raise serializers.ValidationError(errors)
    return attrs


class OperationIdSerializer(serializers.ModelSerializer):
    category = serializers.PrimaryKeyRelatedField(queryset=Category.objects.all())
    details = serializers.PrimaryKeyRelatedField(queryset=Details.objects.all())
    account = serializers.PrimaryKeyRelatedField(queryset=Account.objects.all())

    account_1 = serializers.PrimaryKeyRelatedField(
        queryset=Account.objects.all(), required=False, allow_null=True
    )
    account_2 = serializers.PrimaryKeyRelatedField(
        queryset=Account.objects.all(), required=False, allow_null=True
    )
    account_3 = serializers.PrimaryKeyRelatedField(
        queryset=Account.objects.all(), required=False, allow_null=True
    )

    value_1 = serializers.DecimalField(
        max_digits=14, decimal_places=2, required=False, allow_null=True
    )
    value_2 = serializers.DecimalField(
        max_digits=14, decimal_places=2, required=False, allow_null=True
    )
    value_3 = serializers.DecimalField(
        max_digits=14, decimal_places=2, required=False, allow_null=True
    )

    sum = serializers.DecimalField(
        max_digits=14, decimal_places=2, read_only=True
    )

    class Meta:
        model = Operation
        fields = [
            'id', 'date', 'category', 'details',
            'account', 'value',
            'account_1', 'value_1',
            'account_2', 'value_2',
            'account_3', 'value_3',
            'sum', 'notes',
        ]
        read_only_fields = ('id', 'sum')

    def validate(self, attrs):
        return validate_account_pairs(attrs)


class OperationNameSerializer(serializers.ModelSerializer):
    category = serializers.SlugRelatedField(
        slug_field='name', queryset=Category.objects.all()
    )
    details = serializers.SlugRelatedField(
        slug_field='name', queryset=Details.objects.all()
    )
    account = serializers.SlugRelatedField(
        slug_field='name', queryset=Account.objects.all()
    )

    account_1 = serializers.SlugRelatedField(
        slug_field='name', queryset=Account.objects.all(),
        required=False, allow_null=True
    )
    account_2 = serializers.SlugRelatedField(
        slug_field='name', queryset=Account.objects.all(),
        required=False, allow_null=True
    )
    account_3 = serializers.SlugRelatedField(
        slug_field='name', queryset=Account.objects.all(),
        required=False, allow_null=True
    )

    value_1 = serializers.DecimalField(
        max_digits=14, decimal_places=2, required=False, allow_null=True
    )
    value_2 = serializers.DecimalField(
        max_digits=14, decimal_places=2, required=False, allow_null=True
    )
    value_3 = serializers.DecimalField(
        max_digits=14, decimal_places=2, required=False, allow_null=True
    )

    sum = serializers.DecimalField(
        max_digits=14, decimal_places=2, read_only=True
    )

    class Meta:
        model = Operation
        fields = [
            'id', 'date', 'category', 'details',
            'account', 'value',
            'account_1', 'value_1',
            'account_2', 'value_2',
            'account_3', 'value_3',
            'sum', 'notes',
        ]
        read_only_fields = ('id', 'sum')

    def validate(self, attrs):
        return validate_account_pairs(attrs)