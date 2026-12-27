from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.shortcuts import get_object_or_404, redirect
from catalog.models import Work
from .forms import ReviewForm
@login_required
def add(request, work_id):
    work = get_object_or_404(Work, pk=work_id)
    if request.method == "POST":
        form = ReviewForm(request.POST, instance=work.reviews.filter(user=request.user).first())
        if form.is_valid(): obj = form.save(commit=False); obj.user = request.user; obj.work = work; obj.save(); messages.success(request, "نظر شما ثبت شد.")
        else: messages.error(request, "نظر یا امتیاز را بررسی کنید.")
    return redirect(work.get_absolute_url())
