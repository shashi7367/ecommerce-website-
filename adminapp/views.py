from django.shortcuts import render

def view_all_users(request):
    return render(request, 'admin/view_all_users.html')

def add_product(request):
    return render(request, 'admin/add_product.html')

def view_orders(request):
    return render(request, 'admin/view_orders.html')

def sale_report(request):
    return render(request, 'admin/sale_report.html')

def admin_logout(request):
    return render(request, 'admin/logout.html')
