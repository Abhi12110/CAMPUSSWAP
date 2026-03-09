from django import forms
from .models import User, Product
from django.core.validators import FileExtensionValidator

class UserRegistrationForm(forms.ModelForm):
    password = forms.CharField(widget=forms.PasswordInput(attrs={'class': 'minimal-input', 'placeholder': '••••••••'}))
    confirm_password = forms.CharField(widget=forms.PasswordInput(attrs={'class': 'minimal-input', 'placeholder': '••••••••'}))

    class Meta:
        model = User
        fields = ['name', 'college_email', 'phone']
        widgets = {
            'name': forms.TextInput(attrs={'class': 'minimal-input', 'placeholder': 'John Doe'}),
            'college_email': forms.EmailInput(attrs={'class': 'minimal-input', 'placeholder': 'student@heritageit.edu.in'}),
            'phone': forms.TextInput(attrs={'class': 'minimal-input', 'placeholder': 'Phone Number (Optional)'}),
        }

    def clean(self):
        cleaned_data = super().clean()
        password = cleaned_data.get("password")
        confirm_password = cleaned_data.get("confirm_password")

        if password and confirm_password and password != confirm_password:
            self.add_error('confirm_password', "Passwords do not match")
        return cleaned_data

class OTPVerificationForm(forms.Form):
    otp = forms.CharField(max_length=6, min_length=6, widget=forms.TextInput(attrs={'class': 'minimal-input', 'placeholder': 'Enter 6-digit OTP', 'style': 'text-align: center; letter-spacing: 4px; font-size: 20px;'}))

from django.contrib.auth.forms import AuthenticationForm

class UserLoginForm(AuthenticationForm):
    username = forms.CharField(widget=forms.TextInput(attrs={'class': 'minimal-input', 'placeholder': 'student@heritageit.edu.in'}))
    password = forms.CharField(widget=forms.PasswordInput(attrs={'class': 'minimal-input', 'placeholder': '••••••••'}))
    remember_me = forms.BooleanField(required=False, initial=False, widget=forms.CheckboxInput(attrs={'class': 'minimal-checkbox'}))

class ForgotPasswordForm(forms.Form):
    email = forms.EmailField(widget=forms.EmailInput(attrs={'class': 'minimal-input', 'placeholder': 'student@heritageit.edu.in'}))

class ResetPasswordForm(forms.Form):
    otp = forms.CharField(max_length=6, min_length=6, widget=forms.TextInput(attrs={'class': 'minimal-input', 'placeholder': 'Enter 6-digit OTP', 'style': 'text-align: center; letter-spacing: 4px; font-size: 20px;'}))
    new_password = forms.CharField(widget=forms.PasswordInput(attrs={'class': 'minimal-input', 'placeholder': '••••••••'}))
    confirm_password = forms.CharField(widget=forms.PasswordInput(attrs={'class': 'minimal-input', 'placeholder': '••••••••'}))

    def clean(self):
        cleaned_data = super().clean()
        new_password = cleaned_data.get("new_password")
        confirm_password = cleaned_data.get("confirm_password")

        if new_password and confirm_password and new_password != confirm_password:
            self.add_error('confirm_password', "Passwords do not match")
        return cleaned_data

from .models import Product

CATEGORY_CHOICES = [
    ('', '— Select a Category —'),
    ('Books', 'Books'),
    ('Electronics', 'Electronics'),
    ('Furniture', 'Furniture'),
    ('Notes', 'Notes'),
    ('Others', 'Others'),
]

CONDITION_CHOICES = [
    ('', '— Select Condition —'),
    ('new', 'New'),
    ('like_new', 'Like New'),
    ('good', 'Good'),
    ('fair', 'Fair'),
    ('poor', 'Poor'),
]

INPUT_CLASS = {'class': 'settings-input'}

class ProductListingForm(forms.ModelForm):
    # No custom widget — template renders <input type="file" multiple> directly
    images = forms.FileField(
        required=False, 
        label='Product Images (up to 5)',
        validators=[FileExtensionValidator(allowed_extensions=['jpg', 'jpeg', 'png', 'webp'])]
    )

    class Meta:
        model = Product
        fields = ['title', 'description', 'price', 'category', 'condition']
        widgets = {
            'title': forms.TextInput(attrs={**INPUT_CLASS, 'placeholder': 'e.g. University Physics 15th Edition'}),
            'description': forms.Textarea(attrs={**INPUT_CLASS, 'placeholder': 'Describe your item – condition, age, any included accessories…', 'rows': 4}),
            'price': forms.NumberInput(attrs={**INPUT_CLASS, 'placeholder': '0.00', 'min': '0', 'step': '0.01'}),
            'category': forms.Select(attrs=INPUT_CLASS, choices=CATEGORY_CHOICES),
            'condition': forms.Select(attrs=INPUT_CLASS, choices=CONDITION_CHOICES),
        }

    def clean_images(self):
        files = self.files.getlist('images')
        if len(files) > 5:
            raise forms.ValidationError('You can upload a maximum of 5 images.')
        
        # Validate file size (max 5MB per image)
        for f in files:
            if f.size > 5 * 1024 * 1024:
                raise forms.ValidationError(f'Image "{f.name}" is too large (max 5MB).')
                
        return files


