from django.shortcuts import render, redirect, get_object_or_404
from django.db.models import Count, Avg, Sum
from django.db.models.functions import ExtractMonth, ExtractYear
from django.contrib import messages
from django.core.mail import send_mail
from django.utils.crypto import get_random_string
from django.contrib.auth import login, authenticate
from django.contrib.auth.forms import AuthenticationForm
from django.contrib.auth.decorators import login_required
from django.views.decorators.http import require_POST
from django.http import JsonResponse
from .forms import UserRegistrationForm, OTPVerificationForm
from .models import User, OTPVerification

def register_view(request):
    if request.method == 'POST':
        form = UserRegistrationForm(request.POST)
        if form.is_valid():
            email = form.cleaned_data.get('college_email')
            
            # Check if user already exists
            if User.objects.filter(college_email=email).exists():
                messages.error(request, "Account with this email already exists.")
                return render(request, 'accounts/register.html', {'form': form})
            
            # Generate OTP 
            otp = get_random_string(length=6, allowed_chars='0123456789')
            OTPVerification.objects.create(email=email, otp=otp)
            
            # Send Email (using console backend logically prints it to terminal)
            send_mail(
                'CampusSwap - Verify your college email',
                f'Your verification code is: {otp}',
                'noreply@campusswap.com',
                [email],
                fail_silently=False,
            )
            
            # Temporarily store registration data in session
            request.session['registration_data'] = form.cleaned_data
            
            messages.success(request, f'OTP sent to {email}. Please verify.')
            return redirect('accounts:verify_otp')
    else:
        form = UserRegistrationForm()
        
    return render(request, 'accounts/register.html', {'form': form})


def verify_otp_view(request):
    registration_data = request.session.get('registration_data')
    if not registration_data:
        messages.error(request, 'Session expired. Please register again.')
        return redirect('accounts:register')
        
    email = registration_data.get('college_email')
        
    if request.method == 'POST':
        form = OTPVerificationForm(request.POST)
        if form.is_valid():
            entered_otp = form.cleaned_data.get('otp')
            
            # Verify OTP
            otp_record = OTPVerification.objects.filter(email=email).order_by('-created_at').first()
            
            if otp_record and otp_record.otp == entered_otp:
                # Create user
                user = User.objects.create_user(
                    college_email=email,
                    name=registration_data.get('name'),
                    college_name=registration_data.get('college_name'),
                    phone=registration_data.get('phone', ''),
                    password=registration_data.get('password')
                )
                
                # Cleanup OTP session/records
                OTPVerification.objects.filter(email=email).delete()
                del request.session['registration_data']
                
                messages.success(request, 'Account created successfully! You can now log in.')
                return redirect('accounts:login')
            else:
                messages.error(request, 'Invalid or expired OTP.')
    else:
        form = OTPVerificationForm()
        
    return render(request, 'accounts/verify_otp.html', {'form': form, 'email': email})

from .forms import UserRegistrationForm, OTPVerificationForm, UserLoginForm, ForgotPasswordForm, ResetPasswordForm

from django.core.cache import cache

def login_view(request):
    # Simple rate limiting per IP
    ip = request.META.get('REMOTE_ADDR')
    cache_key = f'login_attempts_{ip}'
    attempts = cache.get(cache_key, 0)

    if attempts >= 5:
        messages.error(request, "Too many login attempts. Please try again in 5 minutes.")
        return render(request, 'accounts/login.html', {'form': UserLoginForm()})

    if request.method == 'POST':
        form = UserLoginForm(request, data=request.POST)
        if form.is_valid():
            user = form.get_user()
            if not user.is_active:
                messages.error(request, "Your account has been suspended. Please contact support.")
                return render(request, 'accounts/login.html', {'form': form})
                
            login(request, user)
            cache.delete(cache_key) # Reset attempts on success
            
            # Handle Remember Me
            if not form.cleaned_data.get('remember_me'):
                request.session.set_expiry(0)
            
            return redirect('accounts:dashboard')
        else:
            # Increment attempts on failure
            cache.set(cache_key, attempts + 1, 300) # 5 minutes
    else:
        form = UserLoginForm()
        
    return render(request, 'accounts/login.html', {'form': form})


def forgot_password_view(request):
    if request.method == 'POST':
        form = ForgotPasswordForm(request.POST)
        if form.is_valid():
            email = form.cleaned_data.get('email')
            if User.objects.filter(college_email=email).exists():
                otp = get_random_string(length=6, allowed_chars='0123456789')
                OTPVerification.objects.create(email=email, otp=otp)
                
                send_mail(
                    'CampusSwap - Password Reset OTP',
                    f'Your password reset code is: {otp}',
                    'noreply@campusswap.com',
                    [email],
                    fail_silently=False,
                )
                request.session['reset_email'] = email
                messages.success(request, f'Password reset OTP sent to {email}.')
                return redirect('accounts:reset_password')
            else:
                messages.error(request, 'No account found with this email.')
    else:
        form = ForgotPasswordForm()
        
    return render(request, 'accounts/forgot_password.html', {'form': form})

def reset_password_view(request):
    email = request.session.get('reset_email')
    if not email:
        messages.error(request, 'Session expired. Please request a new OTP.')
        return redirect('accounts:forgot_password')
        
    if request.method == 'POST':
        form = ResetPasswordForm(request.POST)
        if form.is_valid():
            entered_otp = form.cleaned_data.get('otp')
            otp_record = OTPVerification.objects.filter(email=email).order_by('-created_at').first()
            
            if otp_record and otp_record.otp == entered_otp:
                user = User.objects.get(college_email=email)
                user.set_password(form.cleaned_data.get('new_password'))
                user.save()
                
                OTPVerification.objects.filter(email=email).delete()
                del request.session['reset_email']
                
                messages.success(request, 'Password reset successfully! Please log in.')
                return redirect('accounts:login')
            else:
                messages.error(request, 'Invalid or expired OTP.')
    else:
        form = ResetPasswordForm()
        
    return render(request, 'accounts/reset_password.html', {'form': form, 'email': email})

from django.contrib.auth.decorators import login_required

@login_required(login_url='/accounts/login/')
def dashboard_view(request):
    from .models import Product, Order, Message

    user = request.user

    my_listings = Product.objects.filter(seller=user).order_by('-created_at')

    # My Purchases (Orders where I am the buyer)
    purchases = Order.objects.filter(buyer=user).select_related('product', 'seller').order_by('-created_at')

    # Selling Requests (Orders where I am the seller)
    selling_requests = Order.objects.filter(seller=user).select_related('product', 'buyer').order_by('-created_at')

    # Messages threads - unique conversations
    received = Message.objects.filter(receiver=user).select_related('sender', 'product')
    unread_count = Message.objects.filter(receiver=user, is_read=False).count()

    # Recent marketplace products (exclude own)
    recent_products = Product.objects.exclude(seller=user).filter(status='available').order_by('-created_at')[:8]

    context = {
        'user': user,
        'my_listings': my_listings,
        'purchases': purchases,
        'selling_requests': selling_requests,
        'received_messages': received,
        'unread_count': unread_count,
        'recent_products': recent_products,
    }

    return render(request, 'accounts/dashboard.html', context)


@login_required(login_url='/accounts/login/')
@require_POST
def submit_rating_api(request):
    try:
        import json
        from .models import Order, UserRating
        data = json.loads(request.body)
        order_id = data.get('order_id')
        rating_value = data.get('rating')
        review_text = data.get('review', '')

        order = get_object_or_404(Order, id=order_id, buyer=request.user)

        if order.order_status != 'completed':
            return JsonResponse({'status': 'error', 'error': 'Ratings can only be submitted for completed orders.'}, status=400)
        
        if hasattr(order, 'rating'):
            return JsonResponse({'status': 'error', 'error': 'This transaction has already been rated.'}, status=400)

        # Create the rating
        UserRating.objects.create(
            order=order,
            user=order.seller,
            rater=request.user,
            rating=rating_value,
            review=review_text
        )

        return JsonResponse({'status': 'success', 'message': 'Rating submitted successfully!'})
    except Exception as e:
        return JsonResponse({'status': 'error', 'error': str(e)}, status=500)


# ═══ Admin Panel Views ═══

def staff_required(view_func):
    @login_required(login_url='/accounts/login/')
    def _wrapped_view(request, *args, **kwargs):
        if not request.user.is_staff:
            return redirect('accounts:dashboard')
        return view_func(request, *args, **kwargs)
    return _wrapped_view

@staff_required
def admin_dashboard_view(request):
    from .models import User, Product, Order
    context = {
        'total_users': User.objects.count(),
        'total_listings': Product.objects.count(),
        'total_transactions': Order.objects.count(),
        'recent_orders': Order.objects.order_by('-created_at')[:5],
        'pending_listings': Product.objects.filter(status='available').order_by('-created_at')[:5]
    }
    return render(request, 'accounts/admin_dashboard.html', context)

@staff_required
def admin_users_view(request):
    from .models import User
    users = User.objects.order_by('-created_at')
    return render(request, 'accounts/admin_users.html', {'users': users})

@staff_required
def admin_listings_view(request):
    from .models import Product
    listings = Product.objects.order_by('-created_at')
    return render(request, 'accounts/admin_listings.html', {'listings': listings})

@staff_required
def admin_transactions_view(request):
    from .models import Order
    orders = Order.objects.order_by('-created_at')
    return render(request, 'accounts/admin_transactions.html', {'orders': orders})

@staff_required
def admin_analytics_view(request):
    from .models import User, Product, Order
    from django.db.models import Avg, Count
    from django.db.models.functions import ExtractMonth, ExtractYear

    # 1. Active Users
    active_users_count = User.objects.filter(is_active=True).count()

    # 2. Most Listed Product Categories
    top_categories = Product.objects.values('category').annotate(
        count=Count('category')
    ).order_by('-count')[:5]

    # 3. Average Selling Price (of completed orders)
    avg_price_data = Order.objects.filter(order_status='completed').aggregate(Avg('price'))
    avg_price = avg_price_data['price__avg'] or 0

    # 4. Total Transactions (completed orders)
    total_transactions = Order.objects.filter(order_status='completed').count()

    # 5. Monthly Growth of Listings
    monthly_growth = Product.objects.annotate(
        month=ExtractMonth('created_at'),
        year=ExtractYear('created_at')
    ).values('year', 'month').annotate(
        count=Count('id')
    ).order_by('year', 'month')

    context = {
        'active_users': active_users_count,
        'top_categories': top_categories,
        'avg_price': round(avg_price, 2),
        'total_transactions': total_transactions,
        'monthly_growth': monthly_growth,
    }
    return render(request, 'accounts/admin_analytics.html', context)

@staff_required
@require_POST
def admin_action_api(request):
    try:
        import json
        from .models import User, Product
        data = json.loads(request.body)
        action = data.get('action')
        target_id = data.get('target_id')
        target_type = data.get('target_type')

        if target_type == 'user':
            user = get_object_or_404(User, id=target_id)
            if action == 'ban':
                user.is_active = False
                user.save()
            elif action == 'unban':
                user.is_active = True
                user.save()
        elif target_type == 'listing':
            product = get_object_or_404(Product, id=target_id)
            if action == 'delete':
                product.delete()

        return JsonResponse({'status': 'success'})
    except Exception as e:
        return JsonResponse({'status': 'error', 'error': str(e)}, status=500)


@login_required(login_url='/accounts/login/')
def public_profile_view(request, user_id):
    from .models import User, Product, UserRating
    profile_user = get_object_or_404(User, id=user_id)
    products = Product.objects.filter(seller=profile_user, status='available').order_by('-created_at')
    ratings = UserRating.objects.filter(user=profile_user).select_related('rater').order_by('-created_at')
    
    context = {
        'profile_user': profile_user,
        'products': products,
        'ratings': ratings,
    }
    return render(request, 'accounts/profile.html', context)


@login_required(login_url='/accounts/login/')
def edit_profile_view(request):
    if request.method == 'POST':
        user = request.user
        user.name = request.POST.get('name', user.name)
        user.phone = request.POST.get('phone', user.phone)
        user.college_name = request.POST.get('college_name', user.college_name)
        
        if 'profile_picture' in request.FILES:
            user.profile_picture = request.FILES['profile_picture']
            
        user.save()
        messages.success(request, 'Profile updated successfully!')
        # Use the name 'profile' as it's common for public profiles
        return redirect('accounts:profile', user_id=user.id)
    
    return render(request, 'accounts/edit_profile.html')

def home_view(request):
    if request.user.is_authenticated:
        return redirect('accounts:dashboard')
    return render(request, 'index.html')


@login_required(login_url='/accounts/login/')
def create_listing_view(request):
    from .forms import ProductListingForm
    from .models import Product
    import os, uuid
    from django.conf import settings as django_settings

    if request.method == 'POST':
        form = ProductListingForm(request.POST, request.FILES)
        if form.is_valid():
            product = form.save(commit=False)
            product.seller = request.user

            # Handle multi-image upload (up to 5)
            image_files = request.FILES.getlist('images')
            image_paths = []
            upload_dir = os.path.join(django_settings.MEDIA_ROOT, 'products')
            os.makedirs(upload_dir, exist_ok=True)

            for img_file in image_files[:5]:
                ext = os.path.splitext(img_file.name)[1]
                filename = f"{uuid.uuid4().hex}{ext}"
                file_path = os.path.join(upload_dir, filename)
                with open(file_path, 'wb+') as dest:
                    for chunk in img_file.chunks():
                        dest.write(chunk)
                image_paths.append(f"products/{filename}")

            product.images = image_paths
            product.save()

            messages.success(request, f'"{product.title}" listed successfully!')
            return redirect('accounts:dashboard')
    else:
        form = ProductListingForm()

    return render(request, 'accounts/create_listing.html', {'form': form})


def get_recommendations(user):
    from .models import Product, ProductView
    from django.db.models import Count
    from datetime import timedelta
    from django.utils import timezone
    import random

    recommendations = []
    
    if user.is_authenticated:
        # 1. Based on Browsing History (Similar Categories)
        recent_views = ProductView.objects.filter(user=user).select_related('product').order_by('-viewed_at')[:10]
        recent_categories = set(v.product.category for v in recent_views)
        viewed_product_ids = [v.product.id for v in recent_views]

        if recent_categories:
            category_recommendations = Product.objects.filter(
                status='available',
                category__in=recent_categories
            ).exclude(
                id__in=viewed_product_ids
            ).exclude(
                seller=user
            ).order_by('?')[:6]
            recommendations.extend(list(category_recommendations))

    # 2. Popular Products (Most viewed in last 7 days)
    last_week = timezone.now() - timedelta(days=7)
    popular_ids = ProductView.objects.filter(
        viewed_at__gte=last_week
    ).values('product').annotate(
        view_count=Count('product')
    ).order_by('-view_count')[:10]
    
    popular_products = Product.objects.filter(
        id__in=[p['product'] for p in popular_ids],
        status='available'
    )
    if user.is_authenticated:
        popular_products = popular_products.exclude(seller=user)
    
    popular_list = list(popular_products)
    recommendations.extend(popular_list)

    # Remove duplicates and shuffle
    seen = set()
    unique_recs = []
    for p in recommendations:
        if p.id not in seen:
            unique_recs.append(p)
            seen.add(p.id)
    
    random.shuffle(unique_recs)
    return unique_recs[:8]

def marketplace_view(request):
    from .models import Product
    from django.core.paginator import Paginator

    qs = Product.objects.filter(status='available').select_related('seller')

    # ── Filters ──────────────────────────────
    q          = request.GET.get('q', '').strip()
    category   = request.GET.get('category', '')
    condition  = request.GET.get('condition', '')
    price_min  = request.GET.get('price_min', '')
    price_max  = request.GET.get('price_max', '')
    sort       = request.GET.get('sort', 'newest')

    if q:
        qs = qs.filter(title__icontains=q)
    if category:
        qs = qs.filter(category=category)
    if condition:
        qs = qs.filter(condition=condition)
    if price_min:
        try:
            qs = qs.filter(price__gte=float(price_min))
        except ValueError:
            pass
    if price_max:
        try:
            qs = qs.filter(price__lte=float(price_max))
        except ValueError:
            pass

    # ── Sort ──────────────────────────────────
    if sort == 'price_asc':
        qs = qs.order_by('price')
    elif sort == 'price_desc':
        qs = qs.order_by('-price')
    else:                         # newest (default)
        qs = qs.order_by('-created_at')

    # ── Pagination ────────────────────────────
    paginator  = Paginator(qs, 12)
    page_num   = request.GET.get('page', 1)
    page_obj   = paginator.get_page(page_num)

    total_count = qs.count()

    context = {
        'products':    page_obj,
        'page_obj':    page_obj,
        'paginator':   paginator,
        'total_count': total_count,
        # current filter state (so form stays filled after submit)
        'q':          q,
        'category':   category,
        'condition':  condition,
        'price_min':  price_min,
        'price_max':  price_max,
        'sort':       sort,
        # for sidebar filter lists
        'categories': ['Books', 'Electronics', 'Furniture', 'Notes', 'Others'],
        'conditions': [('new', 'New'), ('like_new', 'Like New'), ('good', 'Good'), ('fair', 'Fair'), ('poor', 'Poor')],
        'recommendations': get_recommendations(request.user) if not (q or category or condition or price_min or price_max) else [],
    }
    return render(request, 'accounts/marketplace.html', context)


def product_detail_view(request, pk):
    from .models import Product, Message, Order, ProductView
    from django.shortcuts import get_object_or_404

    product  = get_object_or_404(Product, pk=pk)
    
    if request.user.is_authenticated:
        # Record browsing history
        ProductView.objects.create(user=request.user, product=product)

    seller   = product.seller
    is_owner = request.user.is_authenticated and request.user == seller

    # Related listings (same seller, different product, available)
    related = Product.objects.filter(
        seller=seller, status='available'
    ).exclude(pk=pk)[:4]

    context = {
        'product':  product,
        'seller':   seller,
        'is_owner': is_owner,
        'related':  related,
    }
    return render(request, 'accounts/product_detail.html', context)


@login_required(login_url='/accounts/login/')
def send_message_view(request, product_pk):
    """POST: save a message from the logged-in user to the product's seller."""
    from .models import Product, Message
    from django.shortcuts import get_object_or_404

    product = get_object_or_404(Product, pk=product_pk)

    if request.method == 'POST':
        content = request.POST.get('content', '').strip()
        if content and request.user != product.seller:
            Message.objects.create(
                sender=request.user,
                receiver=product.seller,
                product=product,
                content=content,
            )
            # Create notification
            from .models import Notification
            Notification.objects.create(
                user=product.seller,
                notification_type='message',
                content=f"New message from {request.user.name} regarding {product.title}",
                target_id=product.id
            )
            messages.success(request, 'Message sent to the seller!')
        else:
            messages.error(request, 'Could not send message.')

    return redirect('accounts:product_detail', pk=product_pk)


@login_required(login_url='/accounts/login/')
def buy_request_view(request, product_pk):
    """POST: create a pending Order for the product."""
    from .models import Product, Order
    from django.shortcuts import get_object_or_404

    product = get_object_or_404(Product, pk=product_pk, status='available')

    if request.method == 'POST' and request.user != product.seller:
        Order.objects.get_or_create(
            buyer=request.user,
            product=product,
            defaults={
                'seller': product.seller,
                'price':  product.price,
                'order_status': 'pending',
            }
        )
        # Create notification for seller
        from .models import Notification
        Notification.objects.create(
            user=product.seller,
            notification_type='request',
            content=f"{request.user.name} wants to buy your {product.title}",
            target_id=product.id # Or order ID if preferred, but product ID is useful for context
        )
        messages.success(request, f'Buy request sent to {product.seller.name}!')

    return redirect('accounts:product_detail', pk=product_pk)


@login_required(login_url='/accounts/login/')
def inbox_view(request):
    """
    Displays a list of all conversations for the current user.
    """
    from .models import Message, Product
    from django.db.models import Q

    user_messages = Message.objects.filter(Q(sender=request.user) | Q(receiver=request.user))
    
    conversations_data = []
    seen_conversations = set()

    for msg in user_messages.order_by('-created_at'):
        other_user = msg.receiver if msg.sender == request.user else msg.sender
        conv_key = (other_user.id, msg.product.id if msg.product else None)
        
        if conv_key not in seen_conversations:
            seen_conversations.add(conv_key)
            unread_count = Message.objects.filter(
                receiver=request.user, 
                sender=other_user, 
                product=msg.product, 
                is_read=False
            ).count()
            
            conversations_data.append({
                'other_user': other_user,
                'product': msg.product,
                'last_message': msg,
                'unread_count': unread_count
            })

    return render(request, 'accounts/inbox.html', {'conversations': conversations_data})


@login_required(login_url='/accounts/login/')
def chat_thread_api(request, other_user_id, product_id=None):
    """
    JSON API to get message history.
    """
    from .models import Message, User, Product
    from django.http import JsonResponse
    from django.db.models import Q

    other_user = get_object_or_404(User, id=other_user_id)
    product = Product.objects.get(id=product_id) if product_id else None

    messages_qs = Message.objects.filter(
        (Q(sender=request.user, receiver=other_user) | Q(sender=other_user, receiver=request.user)),
        product=product
    ).order_by('created_at')

    # Mark as read
    messages_qs.filter(receiver=request.user, is_read=False).update(is_read=True)

    data = []
    for msg in messages_qs:
        data.append({
            'id': msg.id,
            'sender_id': msg.sender.id,
            'sender_name': msg.sender.name,
            'content': msg.content,
            'created_at': msg.created_at.strftime('%Y-%m-%dT%H:%M:%S'),
            'is_me': msg.sender == request.user
        })

    return JsonResponse({'messages': data})


@login_required(login_url='/accounts/login/')
def send_message_api(request):
    """
    JSON API to send a message.
    """
    from .models import Message, User, Product
    from django.http import JsonResponse
    import json

    if request.method == 'POST':
        try:
            data = json.loads(request.body)
            receiver_id = data.get('receiver_id')
            product_id = data.get('product_id')
            content = data.get('content')

            receiver = User.objects.get(id=receiver_id)
            product = Product.objects.get(id=product_id) if product_id else None

            msg = Message.objects.create(
                sender=request.user,
                receiver=receiver,
                product=product,
                content=content
            )

            # Create notification
            from .models import Notification
            Notification.objects.create(
                user=receiver,
                notification_type='message',
                content=f"New message from {request.user.name}",
                target_id=product.id if product else None
            )

            return JsonResponse({
                'id': msg.id,
                'sender_name': msg.sender.name,
                'content': msg.content,
                'created_at': msg.created_at.strftime('%Y-%m-%dT%H:%M:%S'),
                'is_me': True
            })
        except Exception as e:
            return JsonResponse({'error': str(e)}, status=400)

    return JsonResponse({'error': 'Invalid method'}, status=405)


@login_required(login_url='/accounts/login/')
def unread_count_api(request):
    """
    JSON API to get the total unread count.
    """
    from .models import Message
    from django.http import JsonResponse

    count = Message.objects.filter(receiver=request.user, is_read=False).count()
    return JsonResponse({'unread_count': count})


@login_required(login_url='/accounts/login/')
def order_action_api(request):
    """
    JSON API for sellers to Accept, Reject, or Complete an order request.
    """
    from .models import Order, Product
    from django.http import JsonResponse
    import json

    if request.method == 'POST':
        try:
            data = json.loads(request.body)
            order_id = data.get('order_id')
            action = data.get('action') # 'accept', 'reject', 'complete'

            order = get_object_or_404(Order, id=order_id)

            # Security: Only the seller of the product can take these actions
            if order.seller != request.user:
                return JsonResponse({'error': 'Unauthorized'}, status=403)

            if action == 'accept':
                order.order_status = 'accepted'
                order.save()
            elif action == 'reject':
                order.order_status = 'rejected'
                order.save()
            elif action == 'complete':
                # Mark order as completed and product as sold
                order.order_status = 'completed'
                order.save()
                
                # Mark the product as sold
                product = order.product
                product.status = 'sold'
                product.save()

                # Optional: Cancel all other pending orders for this product
                Order.objects.filter(product=product, order_status='pending').exclude(id=order.id).update(order_status='cancelled')
            else:
                return JsonResponse({'error': 'Invalid action'}, status=400)

            # Create notification for buyer
            from .models import Notification
            Notification.objects.create(
                user=order.buyer,
                notification_type='status_change',
                content=f"Your request for {order.product.title} has been {order.get_order_status_display()}",
                target_id=order.id
            )

            return JsonResponse({'status': 'success', 'new_status': order.get_order_status_display()})
        except Exception as e:
            return JsonResponse({'error': str(e)}, status=400)

    return JsonResponse({'error': 'Invalid method'}, status=405)


@login_required(login_url='/accounts/login/')
def get_notifications_api(request):
    from .models import Notification
    notifications = Notification.objects.filter(user=request.user).order_by('-created_at')[:20]
    unread_count = Notification.objects.filter(user=request.user, is_read=False).count()
    
    data = []
    for n in notifications:
        data.append({
            'id': n.id,
            'type': n.notification_type,
            'content': n.content,
            'is_read': n.is_read,
            'created_at': n.created_at.strftime('%Y-%m-%dT%H:%M:%S'),
            'target_id': n.target_id
        })
    
    return JsonResponse({
        'notifications': data,
        'unread_count': unread_count
    })

@login_required(login_url='/accounts/login/')
@require_POST
def mark_notification_read_api(request):
    import json
    from .models import Notification
    data = json.loads(request.body)
    notification_id = data.get('notification_id')
    
    if notification_id == 'all':
        Notification.objects.filter(user=request.user, is_read=False).update(is_read=True)
    else:
        notification = get_object_or_404(Notification, id=notification_id, user=request.user)
        notification.is_read = True
        notification.save()
        
    return JsonResponse({'status': 'success'})




