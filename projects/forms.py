from django import forms
from django.utils import timezone
from .models import Project, ProjectStage, ProjectDocument, ProgressReport, Budget
from django.contrib.auth import get_user_model
from .models import ProjectStage, BOQItem 
from .models import Project, PORT_LOCATION_CHOICES, DEPARTMENT_CHOICES

User = get_user_model()

class BudgetItemSelect(forms.Select):
    """Custom select widget that shows budget items grouped by budget"""
    def get_context(self, name, value, attrs):
        context = super().get_context(name, value, attrs)
        # Add Select2 class for searchable dropdown
        if 'widget' in context and 'attrs' in context['widget']:
            context['widget']['attrs']['class'] = context['widget']['attrs'].get('class', '') + ' select2-search'
            context['widget']['attrs']['data-allow-clear'] = 'true'
            context['widget']['attrs']['style'] = 'width: 100%'
        return context
    
    def create_option(self, name, value, label, selected, index, attrs=None, renderer=None, subindex=None):
        # Call parent to get base option dict
        option = super().create_option(name, value, label, selected, index, attrs, renderer)
        
        # Add data-department attribute if value exists
        if value:
            try:
                # Convert value to string/int
                pk_value = int(str(value))
                budget = Budget.objects.get(pk=pk_value)
                if 'attrs' not in option:
                    option['attrs'] = {}
                option['attrs']['data-department'] = budget.department
            except (Budget.DoesNotExist, ValueError, TypeError):
                pass
        
        return option

class ProjectForm(forms.ModelForm):
    budget = forms.ModelChoiceField(
        queryset=Budget.objects.none(),
        required=True,
        label='Budget Head',
        widget=BudgetItemSelect(attrs={
            'class': 'form-control select2-search',
            'id': 'id_budget',
            'data-allow-clear': 'true',
            'style': 'width: 100%'
        }),
        help_text='Select a budget head from your department'
    )
    
    class Meta:
        model = Project
        fields = [
            'title', 'description', 'project_type', 'department', 'location', 'other_location',
            'estimated_budget', 'proposed_start_date', 'proposed_end_date',
            'priority'
        ]
        widgets = {
            'proposed_start_date': forms.DateInput(attrs={'type': 'date', 'class': 'form-control'}),
            'proposed_end_date': forms.DateInput(attrs={'type': 'date', 'class': 'form-control'}),
            'description': forms.Textarea(attrs={'rows': 4, 'placeholder': 'Project description...'}),
            'other_location': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Specify location'}),
        }
        labels = {
            'estimated_budget': 'Estimated Budget (₦)',
            'other_location': 'Other Location (specify)',
        }
    
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        # Start with ALL budgets so options are available for JS filtering
        self.fields['budget'].queryset = Budget.objects.all().order_by('-year', 'budget_code')
        
        if 'department' in self.data:
            try:
                department = self.data.get('department')
                # Server-side filter for POST requests
                self.fields['budget'].queryset = Budget.objects.filter(
                    department=department
                ).order_by('-year', 'budget_code')
                # Set the budget field value if editing
                if self.instance.pk and self.instance.department:
                    # Get the budget allocation for this project
                    from .models import ProjectBudgetAllocation
                    allocation = self.instance.budget_allocations.first()
                    if allocation:
                        self.fields['budget'].initial = allocation.budget.id
            except (ValueError, TypeError):
                pass
        elif self.instance.pk and self.instance.department:
            # For editing existing projects
            self.fields['budget'].queryset = Budget.objects.filter(
                department=self.instance.department
            ).order_by('-year', 'budget_code')
            # Set the budget field value if editing
            from .models import ProjectBudgetAllocation
            allocation = self.instance.budget_allocations.first()
            if allocation:
                self.fields['budget'].initial = allocation.budget.id
    
    def clean(self):
        cleaned_data = super().clean()
        location = cleaned_data.get('location')
        other_location = cleaned_data.get('other_location')
        department = cleaned_data.get('department')
        budget = cleaned_data.get('budget')
        
        # Validate other_location is provided if location is 'other'
        if location == 'other' and not other_location:
            raise forms.ValidationError("Please specify the location when 'Other' is selected")
        
        # Validate budget head is selected
        if not budget:
            raise forms.ValidationError("You must select a budget head for this project")
        
        # Validate budget department matches project department
        if budget and department and budget.department != department:
            raise forms.ValidationError("Budget head department must match the project department")
        
        # Dates are now optional, so only validate if both are provided
        start_date = cleaned_data.get('proposed_start_date')
        end_date = cleaned_data.get('proposed_end_date')
        
        if start_date and end_date and start_date > end_date:
            raise forms.ValidationError("Start date cannot be after end date")
        
        return cleaned_data

class ProjectStageForm(forms.ModelForm):
    class Meta:
        model = ProjectStage
        fields = ['status', 'start_date', 'end_date', 'assigned_to', 
                 'contractor', 'contract_reference', 'contract_date',
                 'document', 'notes']
        widgets = {
            'start_date': forms.DateInput(attrs={'type': 'date'}),
            'end_date': forms.DateInput(attrs={'type': 'date'}),
            'contract_date': forms.DateInput(attrs={'type': 'date'}),
            'notes': forms.Textarea(attrs={'rows': 3, 'placeholder': 'Stage notes...'}),
        }
    
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        # Filter users based on role for assignment
        from django.contrib.auth import get_user_model
        User = get_user_model()
        self.fields['assigned_to'].queryset = User.objects.filter(
            office='engineer'
        ).order_by('first_name')

class ProjectDocumentForm(forms.ModelForm):
    class Meta:
        model = ProjectDocument
        fields = ['document_type', 'title', 'description', 'file']
        widgets = {
            'description': forms.Textarea(attrs={'rows': 3, 'placeholder': 'Document description...'}),
        }

class ProgressReportForm(forms.ModelForm):
    class Meta:
        model = ProgressReport
        fields = ['report_date', 'period_start', 'period_end',
                 'percentage_complete', 'work_accomplished', 'challenges',
                 'next_activities']
        widgets = {
            'report_date': forms.DateInput(attrs={'type': 'date'}),
            'period_start': forms.DateInput(attrs={'type': 'date'}),
            'period_end': forms.DateInput(attrs={'type': 'date'}),
            'work_accomplished': forms.Textarea(attrs={'rows': 4, 'placeholder': 'Describe work accomplished...'}),
            'challenges': forms.Textarea(attrs={'rows': 3, 'placeholder': 'Describe challenges faced...'}),
            'next_activities': forms.Textarea(attrs={'rows': 3, 'placeholder': 'Describe next activities...'}),
        }
    
    def clean(self):
        cleaned_data = super().clean()
        period_start = cleaned_data.get('period_start')
        period_end = cleaned_data.get('period_end')
        percentage = cleaned_data.get('percentage_complete')
        
        if period_start and period_end and period_start > period_end:
            raise forms.ValidationError("Period start cannot be after period end")
        
        if percentage and (percentage < 0 or percentage > 100):
            raise forms.ValidationError("Percentage must be between 0 and 100")
        
        return cleaned_data
    
from .models import Budget, BudgetItem, DEPARTMENT_CHOICES

class BudgetForm(forms.ModelForm):
    class Meta:
        model = Budget
        fields = ['budget_head', 'department', 'year', 'budget_type']
        widgets = {
            'budget_head': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'e.g., Headquarters Solar Project'}),
            'department': forms.Select(attrs={'class': 'form-control'}),
            'year': forms.NumberInput(attrs={'class': 'form-control', 'min': 2020, 'max': 2030}),
            'budget_type': forms.Select(attrs={'class': 'form-control'}),
        }
        labels = {
            'budget_head': 'Budget Head Description',
        }

class SiteInspectionForm(forms.ModelForm):
    inspection_date = forms.DateField(widget=forms.DateInput(attrs={'type': 'date'}))
    inspection_team = forms.CharField(widget=forms.Textarea(attrs={'rows': 2}))
    findings = forms.CharField(widget=forms.Textarea(attrs={'rows': 4}))
    
    class Meta:
        model = ProjectStage
        fields = ['status', 'start_date', 'end_date', 'assigned_to', 'document', 'notes']
    
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['document'].label = "Inspection Report"

class ProjectProposalForm(forms.ModelForm):
    proposal_number = forms.CharField(max_length=50)
    proposal_date = forms.DateField(widget=forms.DateInput(attrs={'type': 'date'}))
    estimated_cost = forms.DecimalField(max_digits=15, decimal_places=2)
    
    class Meta:
        model = ProjectStage
        fields = ['status', 'start_date', 'end_date', 'assigned_to', 'document', 'notes']

# projects/forms.py
from django import forms
from .models import ProjectStage, Contractor

class ContractorForm(forms.ModelForm):
    class Meta:
        model = Contractor
        fields = [
            'name', 'registration_number', 'contact_person', 
            'phone', 'email', 'address', 'tax_id', 'classification'
        ]
        widgets = {
            'name': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'MESSRS Contractor Name'}),
            'registration_number': forms.TextInput(attrs={'class': 'form-control'}),
            'contact_person': forms.TextInput(attrs={'class': 'form-control'}),
            'phone': forms.TextInput(attrs={'class': 'form-control', 'placeholder': '+234-XXX-XXX-XXXX'}),
            'email': forms.EmailInput(attrs={'class': 'form-control'}),
            'address': forms.Textarea(attrs={'class': 'form-control', 'rows': 3}),
            'tax_id': forms.TextInput(attrs={'class': 'form-control'}),
            'classification': forms.TextInput(attrs={'class': 'form-control'}),
        }
        labels = {
            'name': 'Contractor Name',
            'registration_number': 'Registration Number',
            'contact_person': 'Contact Person',
            'phone': 'Phone Number',
            'email': 'Email Address',
            'address': 'Address',
            'tax_id': 'Tax ID / VAT Number',
            'classification': 'Classification',
        }

class ContractAwardForm(forms.ModelForm):
    # Keep contractor as ModelChoiceField but customize the display
    contractor = forms.ModelChoiceField(
        queryset=Contractor.objects.all(),
        required=True,
        label="Contractor",
        widget=forms.Select(attrs={'class': 'form-control'})
    )
    
    # Add a display field for "MESSRS" prefix
    contractor_display = forms.CharField(
        max_length=200,
        required=False,
        label="Contractor Name",
        widget=forms.TextInput(attrs={
            'class': 'form-control',
            'readonly': 'readonly',
            'style': 'background-color: #f8f9fa;'
        })
    )
    
    contract_amount = forms.DecimalField(
        max_digits=15, 
        decimal_places=2, 
        label="Contract Amount (₦)",
        widget=forms.NumberInput(attrs={'class': 'form-control', 'step': '0.01'})
    )
    
    contract_duration = forms.IntegerField(
        help_text="Duration in days",
        widget=forms.NumberInput(attrs={'class': 'form-control'})
    )
    
    performance_bond = forms.DecimalField(
        max_digits=15, 
        decimal_places=2, 
        required=False,
        label="Performance Bond (₦)",
        widget=forms.NumberInput(attrs={'class': 'form-control', 'step': '0.01'})
    )
    
    advance_payment = forms.DecimalField(
        max_digits=15, 
        decimal_places=2, 
        required=False,
        label="Advance Payment (₦)",
        widget=forms.NumberInput(attrs={'class': 'form-control', 'step': '0.01'})
    )
    
    retention_percentage = forms.DecimalField(
        max_digits=5, 
        decimal_places=2, 
        required=False,
        label="Retention Percentage (%)",
        initial=5.00,
        widget=forms.NumberInput(attrs={'class': 'form-control', 'step': '0.01'})
    )
    
    completion_date = forms.DateField(
        required=False,
        label="Expected Completion Date",
        widget=forms.DateInput(attrs={'type': 'date', 'class': 'form-control'})
    )
    
    class Meta:
        model = ProjectStage
        fields = ['status', 'start_date', 'contract_date', 'contract_reference', 
                 'document', 'notes']
        widgets = {
            'start_date': forms.DateInput(attrs={'type': 'date', 'class': 'form-control'}),
            'contract_date': forms.DateInput(attrs={'type': 'date', 'class': 'form-control'}),
            'contract_reference': forms.TextInput(attrs={'class': 'form-control'}),
            'status': forms.Select(attrs={'class': 'form-control'}),
            'notes': forms.Textarea(attrs={'rows': 3, 'class': 'form-control'}),
            'document': forms.FileInput(attrs={'class': 'form-control'}),
        }
    
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        # Make contractor_display show MESSRS + contractor name
        if self.instance and self.instance.contractor:
            self.fields['contractor_display'].initial = f"MESSRS {self.instance.contractor.name}"
            
from django.forms import modelformset_factory, inlineformset_factory

class BOQItemForm(forms.ModelForm):
    class Meta:
        model = BOQItem
        fields = ['section', 'item_number', 'description', 'quantity', 'unit', 'rate', 'notes']
        widgets = {
            'description': forms.Textarea(attrs={'rows': 2, 'class': 'form-control'}),
            'quantity': forms.NumberInput(attrs={'class': 'form-control quantity-input', 'step': '0.01'}),
            'rate': forms.NumberInput(attrs={'class': 'form-control rate-input', 'step': '0.01'}),
            'unit': forms.Select(attrs={'class': 'form-control'}),
            'section': forms.TextInput(attrs={'class': 'form-control'}),
            'item_number': forms.TextInput(attrs={'class': 'form-control'}),
            'notes': forms.TextInput(attrs={'class': 'form-control'}),
        }

# Create formset factory
BOQItemFormSet = inlineformset_factory(
    ProjectStage,
    BOQItem,
    form=BOQItemForm,
    extra=1,  # Start with 1 empty row
    can_delete=True,
    can_order=False,
)

        
class DueDiligenceForm(forms.ModelForm):
    due_diligence_date = forms.DateField(widget=forms.DateInput(attrs={'type': 'date'}))
    site_conditions = forms.CharField(widget=forms.Textarea(attrs={'rows': 3}), 
                                     label="Site Conditions Assessment")
    environmental_impact = forms.CharField(widget=forms.Textarea(attrs={'rows': 3}), 
                                         label="Environmental Impact Assessment")
    risk_assessment = forms.CharField(widget=forms.Textarea(attrs={'rows': 3}), 
                                     label="Risk Assessment")
    legal_clearance = forms.BooleanField(required=False, label="Legal Clearance Obtained")
    regulatory_compliance = forms.BooleanField(required=False, label="Regulatory Compliance")
    
    class Meta:
        model = ProjectStage
        fields = ['status', 'start_date', 'end_date', 'assigned_to', 'document', 'notes']
    
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['document'].label = "Due Diligence Report"

# projects/forms.py
from django import forms
from .models import PaymentCertificate

class PaymentCertificateForm(forms.ModelForm):
    class Meta:
        model = PaymentCertificate
        fields = [
            'certificate_no', 'certificate_date',
            'contingencies', 'estimated_omission', 'estimated_addition',
            'work_completed_to_date', 'cost_of_escalation', 'materials_on_site',
            'retention_rate', 'fluctuation_claims', 'refund_advance_payment',
            'amount_previously_certified'
        ]
        widgets = {
            'certificate_date': forms.DateInput(attrs={'type': 'date', 'class': 'form-control'}),
            'certificate_no': forms.TextInput(attrs={'class': 'form-control'}),
            'contingencies': forms.NumberInput(attrs={'class': 'form-control', 'step': '0.01'}),
            'estimated_omission': forms.NumberInput(attrs={'class': 'form-control', 'step': '0.01'}),
            'estimated_addition': forms.NumberInput(attrs={'class': 'form-control', 'step': '0.01'}),
            'work_completed_to_date': forms.NumberInput(attrs={'class': 'form-control', 'step': '0.01'}),
            'cost_of_escalation': forms.NumberInput(attrs={'class': 'form-control', 'step': '0.01'}),
            'materials_on_site': forms.NumberInput(attrs={'class': 'form-control', 'step': '0.01'}),
            'retention_rate': forms.NumberInput(attrs={'class': 'form-control', 'step': '0.01'}),
            'fluctuation_claims': forms.NumberInput(attrs={'class': 'form-control', 'step': '0.01'}),
            'refund_advance_payment': forms.NumberInput(attrs={'class': 'form-control', 'step': '0.01'}),
            'amount_previously_certified': forms.NumberInput(attrs={'class': 'form-control', 'step': '0.01'}),
        }
        labels = {
            'certificate_no': 'Payment Certificate No',
            'certificate_date': 'Date',
            'contingencies': 'LESS CONTINGENCIES',
            'estimated_omission': 'LESS ESTIMATED OMISSION',
            'estimated_addition': 'ADD ESTIMATED ADDITION',
            'work_completed_to_date': 'WORK COMPLETED TO DATE',
            'cost_of_escalation': 'COST OF ESCALATION',
            'materials_on_site': 'MATERIALS ON SITE',
            'retention_rate': 'RETENTION RATE (%)',
            'fluctuation_claims': 'FLUCTUATION/OTHER CLAIMS',
            'refund_advance_payment': 'REFUND OF ADVANCE PAYMENT',
            'amount_previously_certified': 'AMOUNT PREVIOUSLY CERTIFIED',
        }


from .models import ProjectNomination


from .models import User

class ProjectNominationForm(forms.Form):
    # Hidden fields to store selected IDs
    project_managers = forms.CharField(
        required=False,
        widget=forms.HiddenInput(),
        label="Project Managers"
    )
    
    supervisors = forms.CharField(
        required=False,
        widget=forms.HiddenInput(),
        label="Project Supervisors"
    )
    
    project_location = forms.CharField(
        max_length=200,
        widget=forms.TextInput(attrs={'class': 'form-control', 'readonly': 'readonly'}),
        label="Project Location"
    )
    
    def __init__(self, *args, **kwargs):
        self.project = kwargs.pop('project', None)
        super().__init__(*args, **kwargs)
        
        if self.project:
            # Exclude already approved personnel
            approved_pms = ProjectNomination.objects.filter(
                project=self.project,
                nomination_type='project_manager',
                status='approved'
            ).values_list('nominee_id', flat=True)
            
            approved_sups = ProjectNomination.objects.filter(
                project=self.project,
                nomination_type='supervisor',
                status='approved'
            ).values_list('nominee_id', flat=True)
            
            # Store available users for use in JS
            self.available_managers = list(User.objects.filter(
                is_active=True
            ).exclude(
                id__in=approved_pms
            ).order_by('last_name').values('id', 'first_name', 'last_name', 'office', 'department'))
            
            self.available_supervisors = list(User.objects.filter(
                is_active=True
            ).exclude(
                id__in=approved_sups
            ).order_by('last_name').values('id', 'first_name', 'last_name', 'office', 'department'))
    
    def clean(self):
        cleaned_data = super().clean()
        pms = cleaned_data.get('project_managers', '')
        sups = cleaned_data.get('supervisors', '')
        
        if not pms and not sups:
            raise forms.ValidationError("Please nominate at least one Project Manager or Supervisor.")
        
        return cleaned_data