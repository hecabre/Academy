from django.urls import path

from .views import CheckoutView, ManualOrderView, SalesAnalyticsView, StripeWebhookView

urlpatterns = [
    path('checkout/', CheckoutView.as_view(), name='payments-checkout'),
    path('webhook/', StripeWebhookView.as_view(), name='payments-webhook'),
    path('manual-orders/', ManualOrderView.as_view(), name='payments-manual-orders'),
    path('analytics/', SalesAnalyticsView.as_view(), name='payments-analytics'),
]
