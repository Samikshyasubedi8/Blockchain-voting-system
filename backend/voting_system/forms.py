from django import forms

class CSVImportForm(forms.Form):
    csv_file = forms.FileField(
        label='Select CSV file',
        help_text='Supported format: CSV only',
        widget=forms.FileInput(attrs={'accept': '.csv'})
    )
    
    def clean_csv_file(self):
        file = self.cleaned_data['csv_file']
        
        if not file.name.endswith('.csv'):
            raise forms.ValidationError('Only CSV files are allowed.')
        
        if file.size > 10 * 1024 * 1024:  # 10MB limit
            raise forms.ValidationError('File size must be under 10MB.')
        
        return file