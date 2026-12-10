from django.urls import path
from . import views as v
urlpatterns = [path("admin/analytics/dashboard/", v.Dashboard.as_view()), path("admin/analytics/sales/", v.Sales.as_view()),
               path("admin/analytics/products/", v.Products.as_view()), path("admin/analytics/customers/", v.Customers.as_view())]
