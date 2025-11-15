from django.contrib import admin
from .models import Service, ServiceRequest, ServiceRequestComment, Visitor, PageView

@admin.register(Service)
class ServiceAdmin(admin.ModelAdmin):
    list_display = ('name', 'service_type', 'is_active', 'created_at')
    list_filter = ('is_active', 'service_type')
    search_fields = ('name', 'description')
    ordering = ('-created_at',)

@admin.register(ServiceRequest)
class ServiceRequestAdmin(admin.ModelAdmin):
    list_display = ('service', 'client', 'status', 'created_at')
    list_filter = ('status', 'service', 'created_at')
    search_fields = ('client__email', 'description')
    ordering = ('-created_at',)
    readonly_fields = ('created_at', 'updated_at')

@admin.register(ServiceRequestComment)
class ServiceRequestCommentAdmin(admin.ModelAdmin):
    list_display = ('request', 'author', 'is_internal', 'created_at')
    list_filter = ('is_internal', 'created_at')
    search_fields = ('comment', 'author__email')
    ordering = ('-created_at',)

@admin.register(Visitor)
class VisitorAdmin(admin.ModelAdmin):
    list_display = ('ip_address', 'country', 'city', 'device_type', 'browser', 'user', 'last_visit', 'visit_count')
    list_filter = ('country', 'device_type', 'browser', 'os', 'is_bot', 'last_visit')
    search_fields = ('ip_address', 'country', 'city', 'user__email')
    readonly_fields = ('first_visit', 'last_visit', 'visit_count')
    ordering = ('-last_visit',)
    date_hierarchy = 'last_visit'

@admin.register(PageView)
class PageViewAdmin(admin.ModelAdmin):
    list_display = ('visitor', 'path', 'method', 'status_code', 'created_at')
    list_filter = ('method', 'status_code', 'created_at')
    search_fields = ('path', 'visitor__ip_address')
    readonly_fields = ('created_at',)
    ordering = ('-created_at',)
    date_hierarchy = 'created_at'
