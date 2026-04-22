from django.contrib import admin
from django.urls import include, path

from config.schema import schema_view
from config.views import SwaggerUIView

urlpatterns = [
    path('admin/', admin.site.urls),
    path('api/schema/', schema_view, name='openapi-schema'),
    path('api/docs/', SwaggerUIView.as_view(), name='swagger-ui'),
    path('api/auth/', include('users.urls')),
    path('api/', include('blog.urls')),
    path('api/ai/', include('ai_services.urls')),
]
