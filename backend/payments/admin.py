from django.contrib import admin

from .models import Order


@admin.register(Order)
class OrderAdmin(admin.ModelAdmin):
    list_display = (
        'user', 'guest_email', 'guest_phone', 'course', 'modality', 'amount', 'currency',
        'status', 'payment_method', 'created_at', 'paid_at',
    )
    list_filter = ('status', 'payment_method', 'modality', 'course')
    search_fields = ('user__email', 'guest_email', 'guest_phone', 'course__title', 'stripe_checkout_session_id')
    readonly_fields = ('stripe_checkout_session_id', 'stripe_payment_intent_id', 'created_at', 'paid_at')
    list_select_related = ('user', 'course')
