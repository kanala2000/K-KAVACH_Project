from django.contrib import admin
from django.utils.html import format_html
from .models import Crop, Order, OrderItem, CartItem, Profile

# 1. Profile Admin (Combined View of User + Profile)
@admin.register(Profile)
class ProfileAdmin(admin.ModelAdmin):
    # Ikkada user details ni rābattadaniki functions rāsam
    list_display = ('get_username', 'get_full_name', 'get_email', 'phone', 'address')
    search_fields = ('user__username', 'user__first_name', 'user__email', 'phone')

    # Functions to fetch data from related User model
    def get_username(self, obj):
        return obj.user.username
    get_username.short_description = 'Username'

    def get_full_name(self, obj):
        return f"{obj.user.first_name} {obj.user.last_name}"
    get_full_name.short_description = 'Full Name'

    def get_email(self, obj):
        return obj.user.email
    get_email.short_description = 'Email Address'

# 2. Order Items Inline
class OrderItemInline(admin.TabularInline):
    model = OrderItem
    extra = 0
    readonly_fields = ('crop', 'quantity', 'price')
    can_delete = False

# 3. Order Admin
@admin.register(Order)
class OrderAdmin(admin.ModelAdmin):
    list_display = ('id', 'user', 'total_amount', 'status', 'delivery_indicator', 'is_paid', 'created_at')
    list_editable = ('status',) 
    list_filter = ('status', 'is_paid', 'created_at')
    search_fields = ('user__username', 'phone', 'razorpay_order_id')
    inlines = [OrderItemInline]

    def delivery_indicator(self, obj):
        status_colors = {
            'Pending': '#f59e0b',
            'Order Received': '#10b981',
            'Shipped': '#3b82f6',
            'Delivered': '#064e3b',
            'Cancelled': '#ef4444',
        }
        color = status_colors.get(obj.status, '#6b7280')
        return format_html(
            '<b style="color: {}; text-transform: uppercase; font-size: 10px;">● {}</b>',
            color, obj.status
        )
    delivery_indicator.short_description = 'Live Status'

# 4. Crop Admin
@admin.register(Crop)
class CropAdmin(admin.ModelAdmin):
    list_display = ('name', 'category', 'available_stock', 'price_per_unit', 'unit')
    list_editable = ('available_stock', 'category', 'price_per_unit')
    list_filter = ('category', 'unit')
    search_fields = ('name',)

admin.site.register(CartItem)