from django.urls import path

from .views import (
    cancel_customer_booking,
    customer_booking_detail,
    customer_bookings,
)

urlpatterns = [
    path("", customer_bookings, name="customer-bookings"),
    path("<int:booking_id>/", customer_booking_detail, name="booking-detail"),
    path("<int:booking_id>/cancel/", cancel_customer_booking, name="booking-cancel"),
]
