import razorpay
from django.conf import settings
from django.shortcuts import render, get_object_or_404, redirect
from django.contrib.auth.forms import UserCreationForm, AuthenticationForm
from django.contrib.auth import login, logout, authenticate
from django.contrib.auth.decorators import login_required
from django.http import JsonResponse, HttpResponse
from django.core.mail import send_mail
from .models import Crop, Order, OrderItem, Profile # Profile add chesa
from .forms import CustomSignupForm

# PDF Generation Imports
from io import BytesIO
from reportlab.pdfgen import canvas
from reportlab.lib.pagesizes import letter
from reportlab.lib import colors

# Razorpay Keys
RAZORPAY_KEY_ID = 'rzp_test_SVwYgGfQGltPjI'
RAZORPAY_KEY_SECRET = 'GYeY7Y5pQw69OgQPCVi71XCL'

# 1. Home Page with Category & Search Filters
def home(request):
    category = request.GET.get('category')
    search_query = request.GET.get('search', '')
    all_crops = Crop.objects.all()
    if category:
        all_crops = all_crops.filter(category=category)
    if search_query:
        all_crops = all_crops.filter(name__icontains=search_query)
    return render(request, 'crops/home.html', {'crops': all_crops, 'current_category': category})

# 2. Add to Cart Logic
def add_to_cart(request, crop_id):
    cart = request.session.get('cart', {})
    crop_id_str = str(crop_id)
    cart[crop_id_str] = cart.get(crop_id_str, 0) + 1
    request.session['cart'] = cart
    request.session.modified = True
    return redirect('view_cart')

def add_to_cart_ajax(request, crop_id, quantity):
    cart = request.session.get('cart', {})
    crop_id_str = str(crop_id)
    quantity = int(quantity)
    if quantity > 0:
        cart[crop_id_str] = quantity
    elif crop_id_str in cart:
        del cart[crop_id_str]
    request.session['cart'] = cart
    request.session.modified = True
    return JsonResponse({'success': True, 'cart_count': len(cart)})

def view_cart(request):
    cart = request.session.get('cart', {})
    cart_items = []
    total_price = 0
    for crop_id, quantity in cart.items():
        crop = get_object_or_404(Crop, id=int(crop_id))
        subtotal = crop.price_per_unit * quantity
        total_price += subtotal
        cart_items.append({'crop': crop, 'quantity': quantity, 'subtotal': subtotal})
    return render(request, 'crops/cart.html', {'cart_items': cart_items, 'total_price': total_price})

def increase_quantity(request, crop_id):
    cart = request.session.get('cart', {})
    crop_id_str = str(crop_id)
    if crop_id_str in cart: cart[crop_id_str] += 1
    request.session['cart'] = cart
    request.session.modified = True
    return redirect('view_cart')

def decrease_quantity(request, crop_id):
    cart = request.session.get('cart', {})
    crop_id_str = str(crop_id)
    if crop_id_str in cart and cart[crop_id_str] > 1:
        cart[crop_id_str] -= 1
    else:
        cart.pop(crop_id_str, None)
    request.session['cart'] = cart
    request.session.modified = True
    return redirect('view_cart')

# 3. Auth Views
def signup_view(request):
    if request.method == 'POST':
        form = CustomSignupForm(request.POST)
        if form.is_valid():
            user = form.save()
            login(request, user)
            return redirect('home')
    else: form = CustomSignupForm()
    return render(request, 'crops/signup.html', {'form': form})

def login_view(request):
    if request.method == 'POST':
        form = AuthenticationForm(data=request.POST)
        if form.is_valid():
            login(request, form.get_user())
            return redirect('home')
    else: form = AuthenticationForm()
    return render(request, 'crops/login.html', {'form': form})

def logout_view(request):
    logout(request)
    return redirect('home')

# 4. Profile View (NEW - Fixed AttributeError)
@login_required
def profile_view(request):
    if request.method == 'POST':
        user = request.user
        user.first_name = request.POST.get('first_name')
        user.last_name = request.POST.get('last_name')
        user.email = request.POST.get('email')
        user.save()
        
        profile, created = Profile.objects.get_or_create(user=user)
        profile.phone = request.POST.get('phone')
        profile.address = request.POST.get('address')
        profile.save()
        return redirect('profile')
        
    return render(request, 'crops/profile.html')

# 5. Checkout
@login_required
def checkout(request):
    cart = request.session.get('cart', {})
    if not cart: return redirect('home')
    
    total_price = 0
    cart_items = []
    for crop_id, quantity in cart.items():
        crop = get_object_or_404(Crop, id=int(crop_id))
        total_price += (crop.price_per_unit * quantity)
        cart_items.append({'crop': crop, 'quantity': quantity})

    if request.method == 'POST':
        address = request.POST.get('address')
        phone = request.POST.get('phone')

        amount_in_paise = int(float(total_price) * 100)
        client = razorpay.Client(auth=(RAZORPAY_KEY_ID, RAZORPAY_KEY_SECRET))
        payment = client.order.create({
            'amount': amount_in_paise,
            'currency': 'INR',
            'payment_capture': '1'
        })

        order = Order.objects.create(
            user=request.user, address=address, phone=phone,
            total_amount=total_price, razorpay_order_id=payment['id']
        )
        
        for item in cart_items:
            OrderItem.objects.create(
                order=order, crop=item['crop'], 
                quantity=item['quantity'], price=item['crop'].price_per_unit
            )

        return render(request, 'crops/payment_page.html', {
            'order': order, 'payment': payment, 'razorpay_key_id': RAZORPAY_KEY_ID,
        })

    return render(request, 'crops/checkout.html', {'total_price': total_price})

# 6. Payment Success Logic
def payment_success(request):
    order_id = request.GET.get('order_id')
    payment_id = request.GET.get('payment_id') 
    
    if order_id:
        order = get_object_or_404(Order, id=order_id)
        
        if not order.is_paid:
            order.is_paid = True
            order.status = 'Order Received' 
            
            if payment_id:
                order.razorpay_order_id = payment_id 
            order.save()

            # Stock reduction
            for item in order.items.all():
                crop = item.crop
                if crop and crop.available_stock >= item.quantity:
                    crop.available_stock -= item.quantity
                    crop.save()
            
            # Email Notification
            try:
                subject = f'K-KAVACH: Order Confirmed #{order.id}'
                message = f'Hi {request.user.username},\n\nMee order receive ayindi bro! Memu packing start chesthunnam.\n\nOrder Details:\nID: #{order.id}\nAmount: Rs. {order.total_amount}\n\nTeam K-KAVACH'
                email_from = settings.EMAIL_HOST_USER
                recipient_list = [request.user.email,]
                send_mail(subject, message, email_from, recipient_list)
            except Exception as e:
                print(f"Email error: {e}")

            request.session['cart'] = {}
            request.session.modified = True
        
        return render(request, 'crops/order_success.html', {'order': order})
    
    return redirect('home')

# 7. My Orders & Invoice
@login_required
def my_orders(request):
    orders = Order.objects.filter(user=request.user).order_by('-created_at')
    return render(request, 'crops/my_orders.html', {'orders': orders})

@login_required
def download_invoice(request, order_id):
    order = get_object_or_404(Order, id=order_id, user=request.user)
    buffer = BytesIO()
    p = canvas.Canvas(buffer, pagesize=letter)
    p.setFont("Helvetica-Bold", 24)
    p.setFillColorRGB(0.06, 0.45, 0.33) 
    p.drawString(200, 750, "K-KAVACH")
    p.setFont("Helvetica", 10)
    p.setFillColor(colors.black)
    p.drawString(200, 735, "Premium Agri-Tech Millets & Cereals")
    p.setFont("Helvetica-Bold", 12)
    p.drawString(50, 680, f"INVOICE ID: #INV-{order.id}")
    p.setFont("Helvetica", 10)
    p.drawString(50, 660, f"Date: {order.created_at.strftime('%d-%m-%Y %H:%M')}")
    full_name = order.user.get_full_name().upper() if order.user.get_full_name() else order.user.username.upper()
    p.drawString(50, 640, f"Customer Name: {full_name}")
    p.drawString(50, 620, f"Contact No: {order.phone}")
    p.drawString(50, 600, f"Shipping Address: {order.address}")
    p.line(50, 585, 550, 585)
    p.setFont("Helvetica-Bold", 11)
    p.drawString(60, 570, "ITEM DESCRIPTION")
    p.drawString(300, 570, "QTY")
    p.drawString(400, 570, "UNIT PRICE")
    p.drawString(500, 570, "TOTAL")
    p.line(50, 560, 550, 560)
    y = 540
    p.setFont("Helvetica", 10)
    for item in order.items.all():
        p.drawString(60, y, f"{item.crop.name}")
        p.drawString(300, y, f"{item.quantity}")
        p.drawString(400, y, f"Rs. {item.price}")
        p.drawString(500, y, f"Rs. {item.quantity * item.price}")
        y -= 25
    p.line(50, y, 550, y)
    y -= 30
    p.setFont("Helvetica-Bold", 14)
    p.drawString(380, y, f"GRAND TOTAL: Rs. {order.total_amount}")
    p.setFont("Helvetica-Oblique", 9)
    p.drawString(200, 50, "Thank you for shopping with K-KAVACH. Eat Healthy, Live Strong!")
    p.showPage()
    p.save()
    buffer.seek(0)
    filename = f"K-KAVACH_Invoice_{order.id}.pdf"
    return HttpResponse(buffer, content_type='application/pdf', headers={'Content-Disposition': f'attachment; filename="{filename}"'})