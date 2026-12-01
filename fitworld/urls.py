from django.conf import settings
from django.conf.urls.static import static
from django.contrib import admin
from django.urls import include, path

admin.site.site_header = "Fit World admin"
admin.site.site_title = "Fit World admin"
admin.site.index_title = "Products and orders"

urlpatterns = [
    path("admin/", admin.site.urls),
    path("manage/", include("shop.manage_urls")),
    path("", include("shop.urls")),
]

# Uploaded product photos. For production, serve /media/ from nginx (see README).
urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
