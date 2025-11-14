from django.contrib import admin
from django.urls import path, include
from django.views.generic import TemplateView
from messmate.admin_views import AnalyticsDashboardView
from django.conf import settings
from django.conf.urls.static import static

urlpatterns = [
    path('', TemplateView.as_view(template_name='home.html'), name='home'),
    path('admin/analytics/', AnalyticsDashboardView.as_view(), name='admin_analytics'),
    path('admin/', admin.site.urls),
    path('accounts/', include('accounts.urls')),
    path('restaurants/', include('restaurants.urls')),
    path('orders/', include('orders.urls')),
    path('payments/', include('payments.urls')),
    path('reviews/', include('reviews.urls')),
]

if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
    # Serve static files from STATICFILES_DIRS in development (no collectstatic needed)
    if getattr(settings, 'STATICFILES_DIRS', None):
        urlpatterns += static(settings.STATIC_URL, document_root=settings.STATICFILES_DIRS[0])

# Error handlers
handler404 = 'messmate.views.custom_404'
handler500 = 'messmate.views.custom_500'
handler403 = 'messmate.views.custom_403'
handler400 = 'messmate.views.custom_400'
