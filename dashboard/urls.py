from django.urls import path
from .views import DashboardHomeView, AdminPanelView
from documents.views import (
    DocumentManagementCreateView,
    DocumentManagementDeleteView,
    DocumentManagementListView,
    DocumentManagementUpdateView,
)

app_name = 'dashboard'

urlpatterns = [
    path('', DashboardHomeView.as_view(), name='home'),
    path('admin-panel/', AdminPanelView.as_view(), name='admin_panel'),
    path(
        'admin-panel/documents/',
        DocumentManagementListView.as_view(),
        name='document_management',
    ),
    path(
        'admin-panel/documents/create/',
        DocumentManagementCreateView.as_view(),
        name='document_create',
    ),
    path(
        'admin-panel/documents/<int:pk>/edit/',
        DocumentManagementUpdateView.as_view(),
        name='document_update',
    ),
    path(
        'admin-panel/documents/<int:pk>/delete/',
        DocumentManagementDeleteView.as_view(),
        name='document_delete',
    ),
]