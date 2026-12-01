from django.contrib import admin, messages
from django.contrib.admin.helpers import ACTION_CHECKBOX_NAME
from django.contrib.admin.options import ActionLocation
from django.contrib.auth.admin import UserAdmin
from django.db import router, transaction
from django.http import HttpResponseRedirect
from django.urls import reverse

from .models import CustomUser


@admin.register(CustomUser)
class    CustomUserAdmin(UserAdmin):
    list_display = ['username', 'email', 'role', 'is_student']
    fieldsets = UserAdmin.fieldsets + (
        ('Nurseon Profile', {'fields': ('role', 'specialization')}),
    )
    add_fieldsets = UserAdmin.add_fieldsets + (
        ('Nurseon Profile', {'fields': ('role', 'specialization')}),
    )

    def _lock_administrator_ids(self, using):
        return list(
            self.model._default_manager.using(using)
            .select_for_update()
            .filter(role=CustomUser.Role.ADMIN)
            .order_by("pk")
            .values_list("pk", flat=True)
        )

    def _changelist_url(self):
        return reverse(
            f"{self.admin_site.name}:{self.opts.app_label}_{self.opts.model_name}_changelist"
        )

    def delete_view(self, request, object_id, extra_context=None):
        if request.method != "POST":
            return super().delete_view(request, object_id, extra_context)

        using = router.db_for_write(self.model)
        with transaction.atomic(using=using):
            administrator_ids = self._lock_administrator_ids(using)
            user = self.get_object(request, object_id)
            if (
                user is not None
                and user.role == CustomUser.Role.ADMIN
                and len(administrator_ids) <= 1
            ):
                self.message_user(
                    request,
                    "At least one administrator account must remain. This account was not deleted.",
                    level=messages.ERROR,
                )
                return HttpResponseRedirect(self._changelist_url())

            return super().delete_view(request, object_id, extra_context)

    def response_action(
        self,
        request,
        queryset,
        action_location=ActionLocation.CHANGE_LIST,
    ):
        actions = request.POST.getlist("action")
        try:
            action_index = int(request.POST.get("index", 0))
            action = actions[action_index]
        except (IndexError, ValueError):
            action = None

        if action != "delete_selected" or not request.POST.get("post"):
            return super().response_action(request, queryset, action_location)

        using = router.db_for_write(self.model)
        with transaction.atomic(using=using):
            administrator_ids = set(self._lock_administrator_ids(using))
            selected_queryset = queryset
            if request.POST.get("select_across") != "1":
                selected_queryset = queryset.filter(
                    pk__in=request.POST.getlist(ACTION_CHECKBOX_NAME)
                )
            selected_administrator_ids = set(
                selected_queryset.using(using)
                .filter(role=CustomUser.Role.ADMIN)
                .values_list("pk", flat=True)
            )

            if administrator_ids and administrator_ids.issubset(
                selected_administrator_ids
            ):
                self.message_user(
                    request,
                    "At least one administrator account must remain. The selected users were not deleted.",
                    level=messages.ERROR,
                )
                return HttpResponseRedirect(request.get_full_path())

            return super().response_action(request, queryset, action_location)