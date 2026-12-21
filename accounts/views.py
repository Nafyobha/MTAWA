from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.contrib.auth.models import User
from django.contrib import messages
from .models import UserProfile


@login_required
def user_list(request):
    users = User.objects.all().select_related('profile').order_by('username')
    return render(request, 'accounts/user_list.html', {'users': users})


@login_required
def add_user(request):
    if request.method == 'POST':
        username = request.POST.get('username')
        email    = request.POST.get('email')
        password = request.POST.get('password')
        role     = request.POST.get('role')
        phone    = request.POST.get('phone')

        if User.objects.filter(username=username).exists():
            messages.error(request, 'Jina hili tayari lipo!')
            return redirect('add_user')

        user = User.objects.create_user(username=username, email=email, password=password)
        UserProfile.objects.create(user=user, role=role, phone=phone)
        messages.success(request, f'Mtumiaji {username} ameongezwa!')
        return redirect('user_list')

    return render(request, 'accounts/add_user.html')


@login_required
def delete_user(request, user_id):
    user = get_object_or_404(User, id=user_id)
    if user != request.user:
        user.delete()
        messages.success(request, 'Mtumiaji amefutwa!')
    return redirect('user_list')
