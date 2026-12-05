from django.contrib import messages
from django.contrib.auth.mixins import LoginRequiredMixin
from django.db import transaction
from django.db.models import Q
from django.http import HttpResponseBadRequest
from django.shortcuts import get_object_or_404, redirect
from django.views import View
from django.views.generic import CreateView, DeleteView, DetailView, ListView, UpdateView
from django.core.exceptions import PermissionDenied
from django.urls import reverse_lazy
from accounts.views import AdminRoleRequiredMixin

from .forms import (
    DocumentFilterForm,
    DocumentManagementFilterForm,
    DocumentSectionFormSet,
    DocumentSourceFormSet,
    NursingDocumentForm,
)
from .models import Category, NursingDocument, visible_documents_for


class DocumentListView(LoginRequiredMixin, ListView):
    model = NursingDocument
    template_name = "documents/list.html"
    context_object_name = "documents"

    def _get_visible_categories(self):
        visible_documents = visible_documents_for(self.request.user)
        return Category.objects.filter(documents__in=visible_documents).distinct()

    def get_filter_form(self):
        if not hasattr(self, "_filter_form"):
            self._filter_form = DocumentFilterForm(
                self.request.GET or None,
                valid_categories=self._get_visible_categories(),
            )
        return self._filter_form

    def get_queryset(self):
        queryset = visible_documents_for(self.request.user)
        form = self.get_filter_form()

        if self.request.GET and not form.is_valid():
            for field_errors in form.errors.values():
                for err in field_errors:
                    messages.error(self.request, err)
            return queryset

        search_query = form.cleaned_data.get("q", "") if form.is_bound else ""
        category_slug = form.cleaned_data.get("category", "") if form.is_bound else ""

        if search_query:
            queryset = queryset.filter(
                Q(title__icontains=search_query)
                | Q(description__icontains=search_query)
                | Q(doc_id__icontains=search_query)
                | Q(tags__name__icontains=search_query)
            ).distinct()
        if category_slug:
            queryset = queryset.filter(category__slug=category_slug)
        return queryset

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        form = self.get_filter_form()
        context["categories"] = self._get_visible_categories()
        context["filter_form"] = form
        context["search_query"] = (
            form.cleaned_data.get("q", "")
            if form.is_bound and form.is_valid()
            else self.request.GET.get("q", "").strip()
        )
        context["selected_category"] = (
            form.cleaned_data.get("category", "")
            if form.is_bound and form.is_valid()
            else ""
        )
        return context


class DocumentDetailView(LoginRequiredMixin, DetailView):
    model = NursingDocument
    template_name = "documents/detail.html"
    context_object_name = "document"

    def get_queryset(self):
        return visible_documents_for(self.request.user).prefetch_related(
            "content_sections",
            "sources",
        )

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["is_bookmarked"] = self.object.bookmarks.filter(
            pk=self.request.user.pk
        ).exists()
        context["can_manage_documents"] = self.request.user.is_admin_role()
        return context


class DocumentManagementListView(AdminRoleRequiredMixin, ListView):
    model = NursingDocument
    template_name = "dashboard/document_management_list.html"
    context_object_name = "documents"
    paginate_by = 20

    def get_queryset(self):
        queryset = NursingDocument.objects.select_related(
            "category"
        ).prefetch_related("tags")
        self.filter_form = DocumentManagementFilterForm(
            self.request.GET or None,
            valid_categories=Category.objects.all(),
        )

        if self.filter_form.is_bound:
            if self.filter_form.is_valid():
                filters = self.filter_form.cleaned_data
                query = filters["q"]
                if query:
                    queryset = queryset.filter(
                        Q(title__icontains=query)
                        | Q(description__icontains=query)
                        | Q(doc_id__icontains=query)
                        | Q(tags__name__icontains=query)
                    ).distinct()
                if filters["category"]:
                    queryset = queryset.filter(category__slug=filters["category"])
                if filters["status"] == "published":
                    queryset = queryset.filter(is_published=True)
                elif filters["status"] == "draft":
                    queryset = queryset.filter(is_published=False)
            else:
                for field_errors in self.filter_form.errors.values():
                    for error in field_errors:
                        messages.error(self.request, error)

        return queryset

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["filter_form"] = self.filter_form
        query_params = self.request.GET.copy()
        query_params.pop("page", None)
        context["query_string"] = query_params.urlencode()
        return context


class DocumentManagementFormsetsMixin:
    template_name = "dashboard/document_management_form.html"
    success_url = reverse_lazy("dashboard:document_management")

    def get_formsets(self, form=None):
        instance = form.instance if form is not None else getattr(self, "object", None)
        data = self.request.POST if self.request.method == "POST" else None
        return (
            DocumentSectionFormSet(data, instance=instance, prefix="sections"),
            DocumentSourceFormSet(data, instance=instance, prefix="sources"),
        )

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        section_formset = context.get("section_formset")
        source_formset = context.get("source_formset")
        if section_formset is None or source_formset is None:
            section_formset, source_formset = self.get_formsets(context.get("form"))
        context["section_formset"] = section_formset
        context["source_formset"] = source_formset
        return context

    def form_valid(self, form):
        section_formset, source_formset = self.get_formsets(form)
        if not section_formset.is_valid() or not source_formset.is_valid():
            return self.render_to_response(
                self.get_context_data(
                    form=form,
                    section_formset=section_formset,
                    source_formset=source_formset,
                )
            )

        with transaction.atomic():
            document = form.save(commit=False)
            if document._state.adding:
                document.created_by = self.request.user
            document.save()
            form.save_m2m()
            section_formset.instance = document
            source_formset.instance = document
            section_formset.save()
            source_formset.save()

        self.object = document
        messages.success(self.request, f'"{document.title}" was saved successfully.')
        return redirect(self.get_success_url())


class DocumentManagementCreateView(
    AdminRoleRequiredMixin,
    DocumentManagementFormsetsMixin,
    CreateView,
):
    form_class = NursingDocumentForm
    http_method_names = ["get", "post", "head", "options"]


class DocumentManagementUpdateView(
    AdminRoleRequiredMixin,
    DocumentManagementFormsetsMixin,
    UpdateView,
):
    model = NursingDocument
    form_class = NursingDocumentForm
    http_method_names = ["get", "post", "head", "options"]


class DocumentManagementDeleteView(AdminRoleRequiredMixin, DeleteView):
    model = NursingDocument
    template_name = "dashboard/document_management_delete.html"
    success_url = reverse_lazy("dashboard:document_management")
    http_method_names = ["get", "post", "head", "options"]

    def form_valid(self, form):
        title = self.object.title
        response = super().form_valid(form)
        messages.success(self.request, f'"{title}" was deleted.')
        return response


class DocumentBookmarkView(LoginRequiredMixin, View):
    http_method_names = ["post"]

    def post(self, request, pk):
        # get_object_or_404 prevents the app from crashing if the ID is fake
        document = get_object_or_404(visible_documents_for(request.user), pk=pk)
        
        if not document.can_view(request.user):
             raise PermissionDenied("You do not have permission to bookmark this document.")

        action = request.POST.get("action")
        if action not in {"add", "remove"}:
            return HttpResponseBadRequest("Invalid bookmark action.")

        with transaction.atomic():
            if action == "remove":
                document.bookmarks.remove(request.user)
                messages.info(request, f'Removed "{document.title}" from your bookmarks.')
            else:
                document.bookmarks.add(request.user)
                messages.success(request, f'Bookmarked "{document.title}".')
                
        return redirect("documents:detail", pk=document.pk)