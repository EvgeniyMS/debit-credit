from django import forms
from .models import Operation

class OperationForm(forms.ModelForm):
    class Meta:
        model = Operation
        fields = [
            'date', 'category', 'details', 'notes',
            'account', 'value',
            'account_1', 'value_1',
            'account_2', 'value_2',
            'account_3', 'value_3',
        ]
        widgets = {
            'date': forms.DateInput(attrs={'type': 'date', 'class': 'form-control'}),
            'notes': forms.Textarea(attrs={'rows': 2, 'class': 'form-control'}),
        }

    def clean(self):
        cleaned_data = super().clean()
        a1, v1 = cleaned_data.get('account_1'), cleaned_data.get('value_1')
        a2, v2 = cleaned_data.get('account_2'), cleaned_data.get('value_2')
        a3, v3 = cleaned_data.get('account_3'), cleaned_data.get('value_3')

        if (a1 is None) != (v1 is None):
            raise forms.ValidationError("Для счета №1 должны быть заполнены и счет, и сумма.")
        if (a2 is None) != (v2 is None):
            raise forms.ValidationError("Для счета №2 должны быть заполнены и счет, и сумма.")
        if (a3 is None) != (v3 is None):
            raise forms.ValidationError("Для счета №3 должны быть заполнены и счет, и сумма.")
        if a2 and not a1:
            raise forms.ValidationError("Нельзя заполнить счет №2, не заполнив счет №1.")
        if a3 and not a2:
            raise forms.ValidationError("Нельзя заполнить счет №3, не заполнив счет №2.")
        return cleaned_data