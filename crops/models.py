from django.db import models
from django.contrib.auth.models import User
from django.db.models.signals import post_save
from django.dispatch import receiver

# 1. User Profile Model (For Phone and Address)
class Profile(models.Model):
    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name='profile')
    phone = models.CharField(max_length=15, blank=True)
    address = models.TextField(blank=True)

    def __str__(self):
        return f'{self.user.username} Profile'

# Signals to auto-create Profile when a User is created
@receiver(post_save, sender=User)
def create_user_profile(sender, instance, created, **kwargs):
    if created:
        Profile.objects.create(user=instance)

@receiver(post_save, sender=User)
def save_user_profile(sender, instance, **kwargs):
    # Profile unteనే save chey, lekapothe create chey ani check chesthunnam
    if hasattr(instance, 'profile'):
        instance.profile.save()
    else:
        Profile.objects.create(user=instance)

# 2. Crop Model
class Crop(models.Model):
    UNIT_CHOICES = [
        ('KG', 'Kilogram'),
        ('QT', 'Quintal (100KG)'),
    ]

    CATEGORY_CHOICES = [
        ('Millets', 'Millets'),
        ('Cereals', 'Cereals'),
        ('Flours', 'Flours'),
        ('Seeds', 'Seeds'),
    ]

    name = models.CharField(max_length=100)
    category = models.CharField(max_length=20, choices=CATEGORY_CHOICES, default='Millets')
    grade = models.CharField(max_length=2)
    price_per_unit = models.DecimalField(max_digits=10, decimal_places=2)
    unit = models.CharField(max_length=2, choices=UNIT_CHOICES, default='KG')
    available_stock = models.DecimalField(max_digits=10, decimal_places=2) 
    image = models.ImageField(upload_to='crop_pics/', null=True, blank=True)

    def __str__(self):
        return f"{self.name} ({self.category}) - {self.price_per_unit} per {self.get_unit_display()}"

# 3. Cart Item Model
class CartItem(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE, null=True, blank=True) 
    crop = models.ForeignKey(Crop, on_delete=models.CASCADE)
    quantity = models.PositiveIntegerField(default=1)
    added_at = models.DateTimeField(auto_now_add=True)

    def total_price(self):
        return self.quantity * self.crop.price_per_unit

    def __str__(self):
        return f"{self.quantity} x {self.crop.name}"

# 4. Order Model
class Order(models.Model):
    STATUS_CHOICES = [
        ('Pending', 'Pending'),             
        ('Order Received', 'Order Received'), 
        ('Shipped', 'Shipped'),
        ('Delivered', 'Delivered'),
        ('Cancelled', 'Cancelled'),
    ]
    
    user = models.ForeignKey(User, on_delete=models.CASCADE)
    address = models.TextField()
    phone = models.CharField(max_length=15)
    total_amount = models.DecimalField(max_digits=10, decimal_places=2)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='Pending')
    created_at = models.DateTimeField(auto_now_add=True)
    
    # Razorpay Fields
    razorpay_order_id = models.CharField(max_length=100, blank=True, null=True)
    is_paid = models.BooleanField(default=False)

    def __str__(self):
        return f"Order {self.id} - {self.user.username} ({self.status})"

# 5. Order Item Model
class OrderItem(models.Model):
    order = models.ForeignKey(Order, on_delete=models.CASCADE, related_name='items')
    crop = models.ForeignKey(Crop, on_delete=models.SET_NULL, null=True)
    quantity = models.PositiveIntegerField()
    price = models.DecimalField(max_digits=10, decimal_places=2)

    def __str__(self):
        return f"{self.quantity} x {self.crop.name if self.crop else 'Unknown'}"