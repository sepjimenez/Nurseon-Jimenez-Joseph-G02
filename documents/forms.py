import re
from django import forms
from django.core.exceptions import ValidationError
from django.forms import inlineformset_factory

from .models import (
    Category,
    DocumentSection,
    DocumentSource,
    NursingDocument,
)


class StyledModelForm(forms.ModelForm):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for field in self.fields.values():
            if not isinstance(field.widget, forms.CheckboxInput):
                field.widget.attrs["class"] = (
                    "w-full rounded-xl border border-slate-300 px-3 py-2 "
                    "text-sm focus:border-teal-600 focus:outline-none "
                    "focus:ring-2 focus:ring-teal-100"
                )


class DocumentFilterForm(forms.Form):
    q = forms.CharField(
        required=False,
        max_length=100,
        strip=True,
        error_messages={
            "max_length": "Search query cannot exceed 100 characters.",
        },
    )
    category = forms.SlugField(
        required=False,
        max_length=120,
        error_messages={
            "invalid": "Invalid category filter selected.",
        },
    )

    def __init__(self, *args, valid_categories=None, **kwargs):
        super().__init__(*args, **kwargs)
        self.valid_categories = valid_categories

    def clean_q(self):
        value = self.cleaned_data.get("q", "").strip()
        # Collapse repeated whitespace
        return re.sub(r"\s+", " ", value)

    def clean_category(self):
        slug = self.cleaned_data.get("category", "").strip()
        if not slug:
            return ""
        qs = self.valid_categories if self.valid_categories is not None else Category.objects.all()
        if not qs.filter(slug=slug).exists():
            raise ValidationError("Selected category does not exist.")
        return slug


class DocumentManagementFilterForm(DocumentFilterForm):
    status = forms.ChoiceField(
        required=False,
        choices=(
            ("", "All publication statuses"),
            ("published", "Published"),
            ("draft", "Draft"),
        ),
    )


class NursingDocumentForm(StyledModelForm):
    class Meta:
        model = NursingDocument
        fields = (
            "title",
            "description",
            "category",
            "tags",
            "read_time",
            "publish_date",
            "is_published",
        )
        widgets = {
            "description": forms.Textarea(attrs={"rows": 5}),
            "publish_date": forms.DateInput(attrs={"type": "date"}),
            "tags": forms.SelectMultiple(attrs={"size": 5}),
        }

    def clean(self):
        cleaned_data = super().clean()
        if (
            self.instance.pk
            and "tags" not in self.data
            and "tags_control_present" not in self.data
        ):
            cleaned_data["tags"] = self.instance.tags.all()
        return cleaned_data

    def clean_title(self):
        title = (self.cleaned_data.get("title") or "").strip()
        if len(title) < 3:
            raise ValidationError("Document title must be at least 3 characters long.")
        return title

    def clean_description(self):
        description = (self.cleaned_data.get("description") or "").strip()
        if len(description) < 10:
            raise ValidationError("Description must be at least 10 characters long.")
        return description

    def clean_read_time(self):
        read_time = (self.cleaned_data.get("read_time") or "").strip()
        if not re.search(r"\d+", read_time):
            raise ValidationError("Estimated read time must include a numeric duration (e.g., '10 mins (estimated)').")
        return read_time


class DocumentSectionForm(StyledModelForm):
    class Meta:
        model = DocumentSection
        fields = ("order", "section_type", "text")
        widgets = {"text": forms.Textarea(attrs={"rows": 3})}


class DocumentSourceForm(StyledModelForm):
    class Meta:
        model = DocumentSource
        fields = ("order", "text")
        widgets = {"text": forms.Textarea(attrs={"rows": 2})}


DocumentSectionFormSet = inlineformset_factory(
    NursingDocument,
    DocumentSection,
    form=DocumentSectionForm,
    extra=1,
    can_delete=True,
)
DocumentSourceFormSet = inlineformset_factory(
    NursingDocument,
    DocumentSource,
    form=DocumentSourceForm,
    extra=1,
    can_delete=True,
)