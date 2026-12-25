import phonenumbers
from django import forms
from django.contrib.auth.models import User
from api.models import Agent, Announcement, ChargeRule, CompanyInfo, Country, Currency, UploadProofStep, User, WhatsAppContact
from django.contrib.auth.forms import UserCreationForm, UserChangeForm

# Common ISO 4217 currencies, used to auto-fill the currency code from the
# name so admins don't have to know/type it themselves. Not exhaustive —
# anything not listed here falls back to asking for the code directly.
COMMON_CURRENCIES = {
    "ugandan shilling": "UGX",
    "us dollar": "USD",
    "kenyan shilling": "KES",
    "tanzanian shilling": "TZS",
    "rwandan franc": "RWF",
    "burundian franc": "BIF",
    "south sudanese pound": "SSP",
    "ethiopian birr": "ETB",
    "somali shilling": "SOS",
    "nigerian naira": "NGN",
    "ghanaian cedi": "GHS",
    "south african rand": "ZAR",
    "egyptian pound": "EGP",
    "british pound": "GBP",
    "euro": "EUR",
    "canadian dollar": "CAD",
    "australian dollar": "AUD",
    "indian rupee": "INR",
    "chinese yuan": "CNY",
    "uae dirham": "AED",
    "saudi riyal": "SAR",
    "swiss franc": "CHF",
    "japanese yen": "JPY",
}


class CountryForm(forms.ModelForm):
    class Meta:
        model = Country
        fields = ['name', 'code']

class CurrencyForm(forms.ModelForm):
    class Meta:
        model = Currency
        fields = ['country', 'name', 'code']

class ChargeRuleForm(forms.ModelForm):
    country = forms.ModelChoiceField(
        queryset=Country.objects.all(),
        empty_label="Select Country",
        widget=forms.Select(attrs={'class': 'form-control'})
    )

    currency = forms.ModelChoiceField(
        queryset=Currency.objects.all(),
        empty_label="Select Currency",
        widget=forms.Select(attrs={'class': 'form-control'})
    )

    class Meta:
        model = ChargeRule
        fields = ['country', 'currency', 'charge_percentage']
        widgets = {
            'charge_percentage': forms.NumberInput(attrs={'class': 'form-control'}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)

        if 'country' in self.data:
            try:
                country_id = int(self.data.get('country'))
                self.fields['currency'].queryset = Currency.objects.filter(country_id=country_id)
            except (ValueError, TypeError):
                pass

        elif self.instance.pk:
            self.fields['currency'].queryset = Currency.objects.filter(
                country=self.instance.country
            )


class AddCountryCurrencyChargeForm(forms.Form):
    """Single-screen replacement for the old separate Add Country / Add
    Currency / Add Charge Rule pages. `country`/`new_country_name` are
    mutually exclusive: pick an existing country or name a new one.
    Country.code is not collected here — it's set from currency_code
    (the mobile app treats Country.code as "the currency code" for that
    country, so it must match, not be independently typed)."""

    country = forms.ModelChoiceField(
        queryset=Country.objects.all(),
        required=False,
        empty_label="+ Add new country",
        widget=forms.Select(attrs={'class': 'form-control', 'id': 'id_country'})
    )
    new_country_name = forms.CharField(
        required=False,
        label="New country name",
        widget=forms.TextInput(attrs={'class': 'form-control', 'id': 'id_new_country_name', 'placeholder': 'e.g. Uganda'})
    )
    currency_name = forms.CharField(
        label="Currency",
        widget=forms.TextInput(attrs={
            'class': 'form-control',
            'placeholder': 'e.g. Ugandan Shilling',
            'list': 'known_currencies',
            'id': 'id_currency_name',
        })
    )
    # Not required at the HTML/form level: it's auto-filled from
    # currency_name via COMMON_CURRENCIES (see clean()) whenever the typed
    # name is recognized, and only needs to be shown/typed manually for a
    # currency this app hasn't seen before.
    currency_code = forms.CharField(
        max_length=10,
        required=False,
        label="Currency code",
        widget=forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'e.g. UGX', 'id': 'id_currency_code'})
    )
    charge_percentage = forms.DecimalField(
        max_digits=5,
        decimal_places=2,
        initial=0,
        label="Charge percentage",
        widget=forms.NumberInput(attrs={'class': 'form-control'})
    )

    def clean_currency_name(self):
        return self.cleaned_data['currency_name'].strip()

    def clean_currency_code(self):
        return self.cleaned_data['currency_code'].strip().upper()

    def clean(self):
        cleaned = super().clean()
        country = cleaned.get('country')
        new_country_name = (cleaned.get('new_country_name') or '').strip()
        cleaned['new_country_name'] = new_country_name

        if country and new_country_name:
            raise forms.ValidationError("Choose either an existing country or a new one, not both.")
        if not country and not new_country_name:
            raise forms.ValidationError("Select an existing country or enter a name for a new one.")

        if new_country_name and Country.objects.filter(name__iexact=new_country_name).exists():
            raise forms.ValidationError(f'A country named "{new_country_name}" already exists.')

        currency_name = cleaned.get('currency_name') or ''
        currency_code = cleaned.get('currency_code') or ''
        if not currency_code:
            currency_code = COMMON_CURRENCIES.get(currency_name.lower(), '')
            if not currency_code:
                self.add_error('currency_code', f'"{currency_name}" isn\'t a currency we recognize automatically — enter its code (e.g. USD, UGX).')
                return cleaned
            cleaned['currency_code'] = currency_code

        if country and Currency.objects.filter(country=country, code__iexact=currency_code).exists():
            raise forms.ValidationError(f'{country} already has a currency with code "{currency_code}".')

        if not country and Country.objects.filter(code__iexact=currency_code).exists():
            raise forms.ValidationError(f'Currency code "{currency_code}" is already used by another country.')

        return cleaned


class UserRegistrationForm(UserCreationForm):
    class Meta:
        model = User
        fields = ['fullname', 'email', 'phone_number', 'role', 'location', 'profile_image', 'password1', 'password2']
        widgets = {
            'role': forms.Select(attrs={'class': 'form-select'}),
            'fullname': forms.TextInput(attrs={'class': 'form-control'}),
            'email': forms.EmailInput(attrs={'class': 'form-control'}),
            'phone_number': forms.TextInput(attrs={'class': 'form-control'}),
            'location': forms.TextInput(attrs={'class': 'form-control'}),
            'profile_image': forms.ClearableFileInput(attrs={'class': 'form-control'}),
        }

class UserEditForm(UserChangeForm):
    password = forms.CharField(required=False, widget=forms.PasswordInput(attrs={'class': 'form-control'}))
    password1 = forms.CharField(required=False, widget=forms.PasswordInput(attrs={'class': 'form-control'}))
    password2 = forms.CharField(required=False, widget=forms.PasswordInput(attrs={'class': 'form-control'}))

    class Meta:
        model = User
        fields = ['fullname', 'email', 'phone_number', 'role', 'location', 'profile_image', 'password']
        widgets = {
            'role': forms.Select(attrs={'class': 'form-select'}),
            'fullname': forms.TextInput(attrs={'class': 'form-control'}),
            'email': forms.EmailInput(attrs={'class': 'form-control'}),
            'phone_number': forms.TextInput(attrs={'class': 'form-control'}),
            'location': forms.TextInput(attrs={'class': 'form-control'}),
            'profile_image': forms.ClearableFileInput(attrs={'class': 'form-control'}),
        }

    def clean_password(self):
        # Keep old password if blank
        return self.initial["password"]
class UserDetailForm(forms.ModelForm):
    class Meta:
        model = User
        fields = ['fullname', 'email', 'phone_number', 'role', 'location', 'profile_image']
        widgets = {
            'fullname': forms.TextInput(attrs={'class': 'form-control', 'readonly': 'readonly'}),
            'email': forms.EmailInput(attrs={'class': 'form-control', 'readonly': 'readonly'}),
            'phone_number': forms.TextInput(attrs={'class': 'form-control', 'readonly': 'readonly'}),
            'role': forms.Select(attrs={'class': 'form-select', 'disabled': True}),
            'location': forms.TextInput(attrs={'class': 'form-control', 'readonly': 'readonly'}),
            'profile_image': forms.ClearableFileInput(attrs={'class': 'form-control', 'disabled': True}),
        }
class AgentForm(forms.ModelForm):
    class Meta:
        model = Agent
        fields = ['name', 'account_name', 'phone', 'email', 'logo_image', 'notes']
        widgets = {
            'notes': forms.Textarea(attrs={'rows': 3}),
        }
        
TYPE_CHOICES = [
    ('logo', 'Logo'),
    ('about', 'About'),
    ('phone', 'Phone'),
    ('email', 'Email'),
    ('address', 'Address'),
]

TITLE_CHOICES = [
    ('logo', 'Logo'),
    ('about', 'About Us'),
    ('phone', 'Phone Numbers'),
    ('email', 'Email'),
    ('address', 'Address'),
]

ICON_CHOICES = [
    ('info_outline', 'Info Outline'),
    ('phone', 'Phone'),
    ('email', 'Email'),
    ('location_on', 'Location On'),
    ('business', 'Business'),
    ('home', 'Home'),
    ('logo', 'Logo'),
]


class CompanyInfoForm(forms.ModelForm):
    type = forms.ChoiceField(
        choices=TYPE_CHOICES,
        widget=forms.Select(attrs={
            'class': 'form-select',
            'id': 'typeSelect'
        })
    )

    title = forms.ChoiceField(
        choices=TITLE_CHOICES,
        widget=forms.Select(attrs={
            'class': 'form-select',
            'id': 'titleField'
        })
    )

    icon = forms.ChoiceField(
        choices=ICON_CHOICES,
        widget=forms.Select(attrs={
            'class': 'form-select',
            'id': 'iconField'
        })
    )

    color = forms.CharField(
        widget=forms.TextInput(attrs={
            'type': 'color',
            'class': 'form-control',
            'id': 'colorField'
        })
    )

    logo_image = forms.ImageField(
        required=False,
        widget=forms.ClearableFileInput(attrs={
            'class': 'form-control',
            'id': 'logoField'
        })
    )

    content = forms.CharField(
        widget=forms.Textarea(attrs={
            'class': 'form-control',
            'rows': 4,
            'id': 'contentField'
        })
    )

    class Meta:
        model = CompanyInfo
        fields = ['type', 'title', 'content', 'icon', 'color', 'logo_image']

class ProfileForm(forms.ModelForm):
    class Meta:
        model = User
        fields = ['first_name', 'last_name', 'email']
        widgets = {
            'first_name': forms.TextInput(attrs={'class': 'form-control'}),
            'last_name': forms.TextInput(attrs={'class': 'form-control'}),
            'email': forms.EmailInput(attrs={'class': 'form-control'}),
        }

ICON_CHOICES = [
    ("chat", "Chat"),
    ("attach_file", "Attach File"),
    ("image", "Image"),
    ("send", "Send"),
    ("check_circle", "Check Circle"),
    ("info_outline", "Info Outline"),
]

class UploadProofStepForm(forms.ModelForm):
    step_number = forms.IntegerField(widget=forms.NumberInput(attrs={'class': 'form-control'}))
    title = forms.CharField(widget=forms.TextInput(attrs={'class': 'form-control'}))
    description = forms.CharField(widget=forms.Textarea(attrs={'class': 'form-control', 'rows': 4}))
    icon = forms.ChoiceField(choices=ICON_CHOICES, widget=forms.Select(attrs={'class': 'form-select'}))
    color = forms.CharField(widget=forms.TextInput(attrs={'type': 'color', 'class': 'form-control'}))

    class Meta:
        model = UploadProofStep
        fields = ['step_number', 'title', 'description', 'icon', 'color']

class WhatsAppContactForm(forms.ModelForm):
    class Meta:
        model = WhatsAppContact
        fields = ['name', 'phone_number']
        widgets = {
            'name': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'Contact Name'
            }),
            'phone_number': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': '+256772XXXXXX or +211XXXXXX'
            }),
        }

    def clean_phone_number(self):
        raw_number = self.cleaned_data['phone_number']

        try:
            # Parse number (no assumption about country)
            parsed = phonenumbers.parse(raw_number, None)

            # Validate number
            if not phonenumbers.is_valid_number(parsed):
                raise forms.ValidationError("Invalid phone number")

            # Convert to E.164 format (WhatsApp required format)
            formatted = phonenumbers.format_number(
                parsed,
                phonenumbers.PhoneNumberFormat.E164
            )

            # remove "+" for WhatsApp compatibility
            return formatted.replace('+', '')

        except phonenumbers.NumberParseException:
            raise forms.ValidationError(
                "Enter a valid international phone number"
            )

class AnnouncementForm(forms.ModelForm):
    class Meta:
        model = Announcement
        fields = ['title', 'description', 'image', 'is_active', 'start_at', 'end_at']
        widgets = {
            'start_at': forms.DateTimeInput(attrs={'type': 'datetime-local'}),
            'end_at': forms.DateTimeInput(attrs={'type': 'datetime-local'}),
        }