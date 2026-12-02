from django.shortcuts import render, redirect
from django.contrib.auth import login
from django.contrib.auth.forms import UserCreationForm
from django.contrib import messages

def signup_view(request):
    if request.method == 'POST':
        form = UserCreationForm(request.POST)
        if form.is_valid():
            user = form.save()
            login(request, user) # Log the user in immediately after signup
            messages.success(request, f"Account created for {user.username}!")
            return redirect('store_home') # Redirect to your store homepage
    else:
        form = UserCreationForm()
    return render(request, 'accounts/signup.html', {'form': form})