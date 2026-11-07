from django.conf import settings
from django.conf.urls.static import static
from django.contrib import admin
from django.urls import path, include
from django.views.generic import RedirectView
from drf_spectacular.views import SpectacularAPIView, SpectacularSwaggerView
from core.cms_admin import content_admin_site  # NEW

urlpatterns = [
    path("admin/", admin.site.urls),         # full admin (superuser)
    path("cms/", content_admin_site.urls),   # restricted admin for Editors

    path("api/schema/", SpectacularAPIView.as_view(), name="schema"),
    path(
        "api/docs/",
        SpectacularSwaggerView.as_view(url_name="schema"),
        name="swagger-ui",
    ),
    path("api/v1/", include("api.urls")),
    # NEW: Frontend root → serve static index.html
    path(
        "",
        RedirectView.as_view(
            url="/static/index.html",
            permanent=False,
            query_string=True,
        ),
        name="frontend-root",
    ),
]

if settings.DEBUG:
    urlpatterns += static(
        settings.MEDIA_URL,
        document_root=settings.MEDIA_ROOT
    )
