from django.db import models
from django.contrib.auth.models import AbstractBaseUser, BaseUserManager, PermissionsMixin
from django.core.validators import RegexValidator, FileExtensionValidator
from django.core.exceptions import ValidationError

class UserManager(BaseUserManager):
    def create_user(self, college_email, name, password=None, **extra_fields):
        if not college_email:
            raise ValueError('The College Email must be set')
        email = self.normalize_email(college_email)
        user = self.model(college_email=email, name=name, **extra_fields)
        user.set_password(password)
        user.save(using=self._db)
        return user

    def create_superuser(self, college_email, name, password=None, **extra_fields):
        extra_fields.setdefault('is_staff', True)
        extra_fields.setdefault('is_superuser', True)
        return self.create_user(college_email, name, password, **extra_fields)


class User(AbstractBaseUser, PermissionsMixin):
    """
    Custom User model strictly enforcing college email registration
    (e.g., @heritageit.edu.in or other .edu/.edu.in domains).
    """
    college_email_validator = RegexValidator(
        regex=r'^[\w\.-]+@([\w\.-]+\.edu(\.[a-z]{2})?|heritageit\.edu\.in)$',
        message="Registration is restricted to valid college email addresses."
    )

    name = models.CharField(max_length=255)
    college_email = models.EmailField(
        unique=True, 
        validators=[college_email_validator],
        help_text="Required. Must be a valid college email address."
    )
    phone = models.CharField(max_length=20, blank=True, null=True)
    profile_picture = models.ImageField(
        upload_to='profiles/', 
        blank=True, 
        null=True,
        validators=[
            FileExtensionValidator(allowed_extensions=['jpg', 'jpeg', 'png', 'webp']),
            # Custom validator for size in clean() or here
        ]
    )
    college_name = models.CharField(max_length=255)
    created_at = models.DateTimeField(auto_now_add=True)
    
    is_active = models.BooleanField(default=True)
    is_staff = models.BooleanField(default=False)

    objects = UserManager()

    def clean(self):
        super().clean()
        if self.profile_picture:
            if self.profile_picture.size > 2 * 1024 * 1024:
                raise ValidationError("Profile picture must be under 2MB.")

    @property
    def average_rating(self):
        ratings = self.received_ratings.all()
        if not ratings:
            return 0
        return round(sum(r.rating for r in ratings) / ratings.count(), 1)

    @property
    def rating_count(self):
        return self.received_ratings.count()

    USERNAME_FIELD = 'college_email'
    REQUIRED_FIELDS = ['name', 'college_name']

    def __str__(self):
        return f"{self.name} ({self.college_email})"


class Product(models.Model):
    STATUS_CHOICES = (
        ('available', 'Available'),
        ('sold', 'Sold'),
    )
    CONDITION_CHOICES = (
        ('new', 'New'),
        ('like_new', 'Like New'),
        ('good', 'Good'),
        ('fair', 'Fair'),
        ('poor', 'Poor'),
    )

    title = models.CharField(max_length=255)
    description = models.TextField()
    price = models.DecimalField(max_digits=10, decimal_places=2)
    category = models.CharField(max_length=100)
    condition = models.CharField(max_length=20, choices=CONDITION_CHOICES)
    seller = models.ForeignKey(User, on_delete=models.CASCADE, related_name='products')
    
    # Using JSONField to store an array of image URLs/paths (supported in SQLite with Django 3.1+)
    images = models.JSONField(default=list, blank=True, help_text="List of related image URLs/paths") 
    
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='available')
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.title} - {self.status}"


class Order(models.Model):
    STATUS_CHOICES = (
        ('pending', 'Pending'),
        ('accepted', 'Accepted'),
        ('completed', 'Completed'),
        ('rejected', 'Rejected'),
        ('cancelled', 'Cancelled'),
    )

    buyer = models.ForeignKey(User, on_delete=models.CASCADE, related_name='purchases')
    seller = models.ForeignKey(User, on_delete=models.CASCADE, related_name='sales_orders')
    product = models.ForeignKey(Product, on_delete=models.CASCADE, related_name='orders')
    price = models.DecimalField(max_digits=10, decimal_places=2)
    order_status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='pending')
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"Order #{self.id}: {self.product.title}"


class UserRating(models.Model):
    order = models.OneToOneField(Order, on_delete=models.CASCADE, related_name='rating', null=True, blank=True)
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='received_ratings')
    rater = models.ForeignKey(User, on_delete=models.CASCADE, related_name='given_ratings')
    rating = models.IntegerField(choices=[(i, i) for i in range(1, 6)])
    review = models.TextField(blank=True, null=True)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"Rating for {self.user.name} by {self.rater.name}: {self.rating}/5"


class Message(models.Model):
    sender = models.ForeignKey(User, on_delete=models.CASCADE, related_name='sent_messages')
    receiver = models.ForeignKey(User, on_delete=models.CASCADE, related_name='received_messages')
    
    # Optional field linking the chat strictly to a product 
    product = models.ForeignKey(Product, on_delete=models.SET_NULL, null=True, blank=True, related_name='messages')
    
    content = models.TextField()
    is_read = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"From {self.sender.name} to {self.receiver.name} at {self.created_at}"


class OTPVerification(models.Model):
    email = models.EmailField()
    otp = models.CharField(max_length=6)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.email} - {self.otp}"


class Notification(models.Model):
    NOTIFICATION_TYPES = (
        ('message', 'New Message'),
        ('request', 'Purchase Request'),
        ('status_change', 'Order Status Update'),
    )

    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='notifications')
    notification_type = models.CharField(max_length=20, choices=NOTIFICATION_TYPES)
    content = models.TextField()
    target_id = models.IntegerField(null=True, blank=True) # ID of Order or Message
    is_read = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        return f"Notification for {self.user.name}: {self.notification_type}"


class ProductView(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='product_views')
    product = models.ForeignKey(Product, on_delete=models.CASCADE, related_name='views')
    viewed_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-viewed_at']

    def __str__(self):
        return f"{self.user.name} viewed {self.product.title} at {self.viewed_at}"
