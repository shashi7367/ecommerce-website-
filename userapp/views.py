from django.shortcuts import render, redirect, get_object_or_404
from django.http import Http404
from django.contrib.auth import login, authenticate, logout
from django.contrib.auth.models import User
from django.contrib import messages
from django.conf import settings
import logging
import random
import secrets
from django.utils import timezone
from datetime import timedelta
from shop.settings import EMAIL_HOST_USER
from .models import Product, Category, Cart, CartItem
import uuid

# ==========================================
# Main Navigation Views
# ==========================================

def home(request):
    """
    Renders the home page of the application.
    """
    return render(request, 'home.html')

def collections(request):
    """
    Handles the display of product collections.
    If a category is specified in the GET request, filters products by that category.
    Otherwise, displays all categories.
    """
    category_slug = request.GET.get('category')
    if category_slug:
        # Try to match slug case-insensitively, then fall back to name (case-insensitive)
        category = Category.objects.filter(slug__iexact=category_slug).first()
        if not category:
            category = Category.objects.filter(name__iexact=category_slug).first()
        if not category:
            # No matching category: fall back to searching products whose category name contains the query
            products = Product.objects.filter(category__name__icontains=category_slug)
            category_name = category_slug
        else:
            products = Product.objects.filter(category=category)
            category_name = category.name
        return render(request, 'collections.html', {'category': category_slug, 'products': products, 'category_name': category_name})
    else:
        # Fetch all categories to display
        categories = Category.objects.all()
        return render(request, 'collections.html', {'categories': categories})

def aboutus(request):
    """
    Renders the About Us page.
    """
    return render(request, 'aboutus.html')

def contact(request):
    """
    Renders the Contact Us page.
    """
    return render(request, 'contact.html')

# ==========================================
# User Authentication Views
# ==========================================

def register(request):
    """
    Handles user registration.
    Validates input, checks for existing users, and creates a new user account.
    """
    if request.method == 'POST':
        fullname = request.POST.get('fullname')
        email = request.POST.get('email')
        password = request.POST.get('password')
        confirm_password = request.POST.get('confirm_password')

        # Validate password match
        if password != confirm_password:
            messages.error(request, "Passwords do not match!")
            return render(request, 'register.html')
        
        # Check if email already exists
        if User.objects.filter(email=email).exists():
            messages.error(request, "Email already registered!")
            return render(request, 'register.html')
        
        # Check if username already exists (using email as username)
        if User.objects.filter(username=email).exists():
            messages.error(request, "Username already taken!")
            return render(request, 'register.html')

        # Create user
        # Generate a unique username based on the email
        username = email.split('@')[0]
        base_username = username
        counter = 1
        while User.objects.filter(username=username).exists():
            username = f"{base_username}{counter}"
            counter += 1

        user = User.objects.create_user(username=username, email=email, password=password)
        user.first_name = fullname
        email_subject = 'Welcome to VESTURE 🎉'
        email_body = f"Hi {fullname},\n\nWelcome to VESTURE!\n\nWe’re delighted to have you with us. Your journey into style, quality, and confidence starts here.\nAt VESTURE, we bring you the latest trends, premium collections, and a seamless shopping experience.\n\nExplore. Express. Elevate your style.\n\nIf you ever need help, our team is just a message away.\n\nWarm regards,\nVESTURE Team"
        user.email_user(email_subject, email_body, from_email=EMAIL_HOST_USER)
        

        user.save()

        messages.success(request, "Registration successful! Please login.")
        return redirect('login')

    return render(request, 'register.html')

def login_view(request):
    """
    Handles user login.
    Authenticates the user using username/email and password.
    """
    if request.method == 'POST':
        email_or_username = request.POST.get('username')
        password = request.POST.get('password')

        user = authenticate(request, username=email_or_username, password=password)
        
        # Try finding user by email if username auth failed
        if user is None:
            try:
                user_obj = User.objects.get(email=email_or_username)
                user = authenticate(request, username=user_obj.username, password=password)
            except User.DoesNotExist:
                pass

        if user is not None:
            login(request, user)
            messages.success(request, f"Welcome back, {user.username}!")
            return redirect('home')
        else:
            messages.error(request, "Invalid username or password.")

    return render(request, 'login.html')

def request_otp(request):
    """Request an OTP to be sent to the user's email.
    Stores the OTP and expiry in the session under 'otp_info'.
    """
    if request.method == 'POST':
        email = request.POST.get('email')
        if not email:
            messages.error(request, "Please provide an email address.")
            return render(request, 'otp_request.html')
        try:
            user = User.objects.get(email=email)
        except User.DoesNotExist:
            messages.error(request, "No account found with that email address.")
            return render(request, 'otp_request.html')

        # Generate a 6-digit OTP and store it with expiry (10 minutes)
        otp = f"{secrets.randbelow(10**6):06d}"
        expiry = (timezone.now() + timedelta(minutes=10)).timestamp()
        request.session['otp_info'] = {'email': email, 'otp': otp, 'expires': expiry}

        # Send OTP to user's email
        subject = 'Your Vesture OTP'
        message = f"Your One-Time Password (OTP) is {otp}. It will expire in 10 minutes."
        user.email_user(subject, message, from_email=EMAIL_HOST_USER)

        # DEV: Log OTP to debug logger when DEBUG=True (no on-screen exposure)
        if settings.DEBUG:
            logger = logging.getLogger(__name__)
            logger.debug(f"[DEV] OTP for {email}: {otp}")

        messages.success(request, "OTP sent to your email address.")
        return redirect('login_otp_verify')

    return render(request, 'otp_request.html')

def verify_otp(request):
    """Verify the OTP entered by the user and log them in if it matches."""
    otp_info = request.session.get('otp_info')
    if not otp_info:
        messages.error(request, "No OTP request found. Please request an OTP first.")
        return redirect('login_otp_request')

    if request.method == 'POST':
        entered = request.POST.get('otp')
        now_ts = timezone.now().timestamp()
        if now_ts > otp_info.get('expires', 0):
            # expired
            request.session.pop('otp_info', None)
            messages.error(request, "OTP has expired. Please request a new one.")
            return redirect('login_otp_request')

        if entered == otp_info.get('otp'):
            # successful verification
            try:
                user = User.objects.get(email=otp_info.get('email'))
            except User.DoesNotExist:
                messages.error(request, "No associated account found.")
                return redirect('login_otp_request')

            # Log in the user
            login(request, user)
            request.session.pop('otp_info', None)
            messages.success(request, f"Welcome back, {user.username}!")
            return redirect('home')
        else:
            messages.error(request, "Invalid OTP. Please try again.")

    return render(request, 'otp_verify.html')

def logout_view(request):
    """
    Logs out the current user and redirects to the home page.
    """
    logout(request)
    messages.success(request, "Logged out successfully!")
    return redirect('home')

# ==========================================
# User Functional Views
# ==========================================

from django.db.models import Q

def see_products(request):
    """
    Displays the list of products.
    Supports search functionality via the 'q' GET parameter.
    """
    query = request.GET.get('q')
    products = Product.objects.all()
    
    if query:
        products = products.filter(
            Q(name__icontains=query) | 
            Q(description__icontains=query) |
            Q(category__name__icontains=query)
        )
            
    return render(request, 'products.html', {'products': products, 'query': query})

def place_order(request):
    """
    Renders the place order page.
    """
    return render(request, 'place_order.html')

def my_orders(request):
    """
    Renders the user's order history page.
    """
    return render(request, 'my_orders.html')

# ==========================================
# Cart Functionality
# ==========================================

def _get_cart_id(request):
    """
    Helper function to get the session key for cart identification.
    Creates a new session if one does not exist.
    """
    if not request.session.session_key:
        request.session.create()
    return request.session.session_key

def add_to_cart(request, product_id):
    """
    Adds a product to the user's cart.
    Handles both authenticated (DB-based) and anonymous (session-based) carts.
    """
    product = get_object_or_404(Product, id=product_id)
    
    if request.user.is_authenticated:
        cart, created = Cart.objects.get_or_create(user=request.user)
    else:
        session_id = _get_cart_id(request)
        cart, created = Cart.objects.get_or_create(session_id=session_id)
    
    cart_item, item_created = CartItem.objects.get_or_create(cart=cart, product=product)
    
    if not item_created:
        cart_item.quantity += 1
        cart_item.save()
        messages.info(request, "Product quantity updated in cart.")
    else:
        messages.success(request, "Product added to cart.")
    
    return redirect('cart_view')

def cart_view(request):
    """
    Displays the current cart contents and total price.
    """
    cart = None
    cart_items = []
    total = 0
    
    try:
        if request.user.is_authenticated:
            cart = Cart.objects.get(user=request.user)
        else:
            session_id = _get_cart_id(request)
            cart = Cart.objects.get(session_id=session_id)
            
        cart_items = CartItem.objects.filter(cart=cart)
        total = cart.total_price
    except Cart.DoesNotExist:
        pass
        
    context = {
        'cart_items': cart_items,
        'total': total,
        'cart': cart
    }
    return render(request, 'place_order.html', context) # Reusing place_order.html as cart page for now

def remove_from_cart(request, item_id):
    """
    Removes an item from the cart.
    Includes security check to ensure the item belongs to the current user/session.
    """
    cart_item = get_object_or_404(CartItem, id=item_id)
    # Security check: ensure item belongs to user's cart
    if request.user.is_authenticated:
        if cart_item.cart.user != request.user:
            return redirect('cart_view')
    else:
        if cart_item.cart.session_id != request.session.session_key:
             return redirect('cart_view')
             
    cart_item.delete()
    messages.success(request, "Item removed from cart.")
    return redirect('cart_view')

def update_cart(request, item_id):
    """
    Updates the quantity of a cart item.
    """
    if request.method == 'POST':
        quantity = int(request.POST.get('quantity', 1))
        cart_item = get_object_or_404(CartItem, id=item_id)
        
        # Verify user owns this item
        if request.user.is_authenticated:
            if cart_item.cart.user != request.user:
                return redirect('cart_view')
        else:
            if cart_item.cart.session_id != request.session.session_key:
                return redirect('cart_view')

        if quantity > 0:
            cart_item.quantity = quantity
            cart_item.save()
        else:
            cart_item.delete()
            
    return redirect('cart_view')




