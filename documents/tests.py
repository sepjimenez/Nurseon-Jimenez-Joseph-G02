from unittest.mock import patch

from django.contrib import admin
from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group
from django.db import IntegrityError, models as django_models
from django.test import Client, TestCase
from django.urls import reverse

from .models import Category, DocumentSection, DocumentSource, NursingDocument, Tag


User = get_user_model()


class DocumentAdminRegistrationTests(TestCase):
    password = "NoCommonPhrase!8472"

    def setUp(self):
        self.admin_user = User.objects.create_user(
            username="administrator",
            email="admin@example.com",
            password=self.password,
            role=User.Role.ADMIN,
        )
        self.client.force_login(self.admin_user)

    def test_document_models_are_absent_but_users_and_groups_remain_in_admin(self):
        response = self.client.get(reverse("admin:index"))

        self.assertEqual(response.status_code, 200)
        model_names = {
            model["name"].casefold()
            for app in response.context["app_list"]
            for model in app["models"]
        }
        for model in (Category, NursingDocument, Tag):
            with self.subTest(model=model.__name__):
                self.assertFalse(admin.site.is_registered(model))
                self.assertNotIn(model._meta.verbose_name_plural.casefold(), model_names)

        for model, url_name in (
            (User, "admin:accounts_customuser_changelist"),
            (Group, "admin:auth_group_changelist"),
        ):
            with self.subTest(model=model.__name__):
                self.assertTrue(admin.site.is_registered(model))
                self.assertEqual(self.client.get(reverse(url_name)).status_code, 200)


class DocumentManagementTests(TestCase):
    password = "NoCommonPhrase!8472"

    def setUp(self):
        self.admin = User.objects.create_user(
            username="administrator",
            email="admin@example.com",
            password=self.password,
            role=User.Role.ADMIN,
        )
        self.student = User.objects.create_user(
            username="student",
            email="student@example.com",
            password=self.password,
            role=User.Role.STUDENT,
        )
        self.category = Category.objects.create(name="Fundamentals")
        self.other_category = Category.objects.create(name="Community Health")
        self.tag = Tag.objects.create(name="Patient Safety")
        self.document = NursingDocument.objects.create(
            title="Patient safety essentials",
            description="A guide to safe nursing practice.",
            category=self.category,
            created_by=self.admin,
            is_published=False,
        )
        self.document.tags.add(self.tag)
        self.section = DocumentSection.objects.create(
            document=self.document,
            order=1,
            section_type="heading",
            text="Core principles",
        )
        self.source = DocumentSource.objects.create(
            document=self.document,
            order=1,
            text="Nursing practice reference",
        )

    def document_form_data(self, **overrides):
        data = {
            "title": "New nursing reference",
            "description": "A useful guide for nursing students.",
            "category": str(self.category.pk),
            "tags": [str(self.tag.pk)],
            "read_time": "12 mins (estimated)",
            "publish_date": "2026-12-02",
            "is_published": "on",
            "sections-TOTAL_FORMS": "1",
            "sections-INITIAL_FORMS": "0",
            "sections-MIN_NUM_FORMS": "0",
            "sections-MAX_NUM_FORMS": "1000",
            "sections-0-order": "1",
            "sections-0-section_type": "paragraph",
            "sections-0-text": "A concise clinical learning section.",
            "sources-TOTAL_FORMS": "1",
            "sources-INITIAL_FORMS": "0",
            "sources-MIN_NUM_FORMS": "0",
            "sources-MAX_NUM_FORMS": "1000",
            "sources-0-order": "1",
            "sources-0-text": "A nursing reference source.",
        }
        data.update(overrides)
        return data

    def existing_formset_data(self, prefix, objects, document):
        data = {
            f"{prefix}-TOTAL_FORMS": str(len(objects) + 1),
            f"{prefix}-INITIAL_FORMS": str(len(objects)),
            f"{prefix}-MIN_NUM_FORMS": "0",
            f"{prefix}-MAX_NUM_FORMS": "1000",
        }
        for index, obj in enumerate(objects):
            data[f"{prefix}-{index}-id"] = str(obj.pk)
            data[f"{prefix}-{index}-document"] = str(document.pk)
            data[f"{prefix}-{index}-order"] = str(obj.order)
            data[f"{prefix}-{index}-text"] = obj.text
            if isinstance(obj, DocumentSection):
                data[f"{prefix}-{index}-section_type"] = obj.section_type
        extra_index = len(objects)
        data[f"{prefix}-{extra_index}-order"] = "0"
        data[f"{prefix}-{extra_index}-text"] = ""
        if prefix == "sections":
            data[f"{prefix}-{extra_index}-section_type"] = "paragraph"
        return data

    def test_admin_can_list_filter_and_view_all_documents(self):
        self.client.force_login(self.admin)
        response = self.client.get(reverse("dashboard:admin_panel"))
        self.assertContains(response, reverse("dashboard:document_management"))
        self.assertContains(response, "Manage Documents")

        response = self.client.get(reverse("dashboard:document_management"))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, self.document.title)
        self.assertContains(response, self.document.doc_id)
        self.assertContains(response, "Draft")
        self.assertContains(response, self.category.name)

        filtered = self.client.get(
            reverse("dashboard:document_management"),
            {
                "q": "Patient Safety",
                "category": self.category.slug,
                "status": "draft",
            },
        )
        self.assertContains(filtered, self.document.title)
        self.assertNotContains(
            self.client.get(
                reverse("dashboard:document_management"),
                {"status": "published"},
            ),
            self.document.title,
        )

        detail = self.client.get(
            reverse("documents:detail", args=[self.document.pk])
        )
        self.assertContains(detail, "Core principles")
        self.assertContains(detail, "Nursing practice reference")
        self.assertContains(
            detail,
            reverse("dashboard:document_update", args=[self.document.pk]),
        )

    def test_create_document_saves_relations_sections_sources_and_generated_id(self):
        self.client.force_login(self.admin)

        response = self.client.post(
            reverse("dashboard:document_create"),
            self.document_form_data(),
        )

        self.assertRedirects(response, reverse("dashboard:document_management"))
        document = NursingDocument.objects.get(title="New nursing reference")
        self.assertRegex(document.doc_id, r"^doc_\d{2,}$")
        self.assertEqual(document.created_by, self.admin)
        self.assertEqual(document.category, self.category)
        self.assertQuerySetEqual(document.tags.all(), [self.tag], transform=lambda tag: tag)
        self.assertEqual(document.content_sections.get().text, "A concise clinical learning section.")
        self.assertEqual(document.sources.get().text, "A nursing reference source.")

    def test_document_form_requires_fields_and_enforces_minimum_lengths(self):
        self.client.force_login(self.admin)
        url = reverse("dashboard:document_create")
        cases = (
            ({"title": ""}, "title"),
            ({"title": "ab"}, "title"),
            ({"description": "Too short"}, "description"),
        )
        for overrides, field in cases:
            with self.subTest(field=field, value=overrides[field]):
                response = self.client.post(
                    url,
                    self.document_form_data(**overrides),
                )
                self.assertEqual(response.status_code, 200)
                self.assertIn(field, response.context["form"].errors)
        self.assertFalse(NursingDocument.objects.filter(title="New nursing reference").exists())

    def test_update_changes_document_and_preserves_or_updates_related_content(self):
        self.client.force_login(self.admin)
        data = self.document_form_data(
            title="Updated patient safety guide",
            category=str(self.other_category.pk),
        )
        data.pop("tags")
        data.update(
            self.existing_formset_data(
                "sections",
                [self.section],
                self.document,
            )
        )
        data.update(
            self.existing_formset_data(
                "sources",
                [self.source],
                self.document,
            )
        )
        data["sections-0-text"] = "Updated section text."
        data["sources-0-text"] = "Updated source text."

        response = self.client.post(
            reverse("dashboard:document_update", args=[self.document.pk]),
            data,
        )

        self.assertRedirects(response, reverse("dashboard:document_management"))
        self.document.refresh_from_db()
        self.assertEqual(self.document.title, "Updated patient safety guide")
        self.assertEqual(self.document.category, self.other_category)
        self.assertQuerySetEqual(self.document.tags.all(), [self.tag], transform=lambda tag: tag)
        self.assertEqual(self.document.content_sections.count(), 1)
        self.assertEqual(self.document.content_sections.get().text, "Updated section text.")
        self.assertEqual(self.document.sources.count(), 1)
        self.assertEqual(self.document.sources.get().text, "Updated source text.")

    def test_delete_requires_confirmation_and_deletes_document_children(self):
        self.client.force_login(self.admin)
        url = reverse("dashboard:document_delete", args=[self.document.pk])

        confirmation = self.client.get(url)
        self.assertEqual(confirmation.status_code, 200)
        self.assertContains(confirmation, self.document.title)
        self.assertTrue(NursingDocument.objects.filter(pk=self.document.pk).exists())
        self.assertEqual(self.client.delete(url).status_code, 405)

        response = self.client.post(url)

        self.assertRedirects(response, reverse("dashboard:document_management"))
        self.assertFalse(NursingDocument.objects.filter(pk=self.document.pk).exists())
        self.assertFalse(DocumentSection.objects.filter(pk=self.section.pk).exists())
        self.assertFalse(DocumentSource.objects.filter(pk=self.source.pk).exists())
        self.assertTrue(Category.objects.filter(pk=self.category.pk).exists())
        self.assertTrue(Tag.objects.filter(pk=self.tag.pk).exists())

    def test_document_delete_rejects_posts_without_csrf_token(self):
        client = Client(enforce_csrf_checks=True)
        client.force_login(self.admin)
        url = reverse("dashboard:document_delete", args=[self.document.pk])

        response = client.post(url)

        self.assertEqual(response.status_code, 403)
        self.assertTrue(NursingDocument.objects.filter(pk=self.document.pk).exists())

    def test_students_cannot_access_document_management_or_change_records(self):
        self.client.force_login(self.student)
        list_url = reverse("dashboard:document_management")
        create_url = reverse("dashboard:document_create")
        update_url = reverse("dashboard:document_update", args=[self.document.pk])
        delete_url = reverse("dashboard:document_delete", args=[self.document.pk])

        for url in (list_url, create_url, update_url, delete_url):
            with self.subTest(url=url):
                self.assertEqual(self.client.get(url).status_code, 302)

        self.client.post(create_url, self.document_form_data())
        self.client.post(update_url, self.document_form_data(title="Unauthorized update"))
        self.client.post(delete_url)

        self.document.refresh_from_db()
        self.assertEqual(self.document.title, "Patient safety essentials")
        self.assertFalse(
            NursingDocument.objects.filter(title="New nursing reference").exists()
        )
        self.assertTrue(NursingDocument.objects.filter(pk=self.document.pk).exists())

    def test_anonymous_users_are_redirected_from_document_management(self):
        urls = (
            reverse("dashboard:document_management"),
            reverse("dashboard:document_create"),
            reverse("dashboard:document_update", args=[self.document.pk]),
            reverse("dashboard:document_delete", args=[self.document.pk]),
        )
        for url in urls:
            with self.subTest(url=url):
                response = self.client.get(url)
                self.assertEqual(response.status_code, 302)
                self.assertIn(reverse("login"), response.url)


class DocumentLibraryTests(TestCase):
    password = "NoCommonPhrase!8472"

    def setUp(self):
        self.student = User.objects.create_user(
            username="student",
            email="student@example.com",
            password=self.password,
            role=User.Role.STUDENT,
        )
        self.other_student = User.objects.create_user(
            username="other",
            email="other@example.com",
            password=self.password,
            role=User.Role.STUDENT,
        )
        self.admin = User.objects.create_user(
            username="administrator",
            email="admin@example.com",
            password=self.password,
            role=User.Role.ADMIN,
        )
        self.category = Category.objects.create(name="Fundamentals")
        self.tag = Tag.objects.create(name="Patient Safety")
        self.public_document = NursingDocument.objects.create(
            title="Patient safety essentials",
            description="A guide to safe nursing practice.",
            category=self.category,
            created_by=self.admin,
        )
        self.public_document.tags.add(self.tag)
        self.private_document = NursingDocument.objects.create(
            title="Private student notes",
            description="Personal study notes.",
            created_by=self.other_student,
        )
        self.unpublished_document = NursingDocument.objects.create(
            title="Unpublished reference",
            description="Not ready for students.",
            created_by=self.admin,
            is_published=False,
        )

    def test_login_required_for_document_views(self):
        protected_urls = [
            reverse("documents:list"),
            reverse("documents:detail", args=[self.public_document.pk]),
            reverse("documents:bookmark", args=[self.public_document.pk]),
        ]
        for url in protected_urls:
            with self.subTest(url=url):
                response = self.client.get(url)
                self.assertEqual(response.status_code, 302)
                self.assertIn(reverse("login"), response.url)

    def test_dashboard_displays_recent_documents_and_link_to_library(self):
        self.client.force_login(self.student)

        response = self.client.get(reverse("dashboard:home"))

        self.assertContains(response, self.public_document.title)
        self.assertContains(response, reverse("documents:list"))
        self.assertNotContains(response, self.private_document.title)
        self.assertNotContains(response, self.unpublished_document.title)

    def test_library_searches_document_tags(self):
        self.client.force_login(self.student)

        response = self.client.get(reverse("documents:list"), {"q": "Patient Safety"})

        self.assertContains(response, self.public_document.title)
        self.assertNotContains(response, self.private_document.title)

    def test_library_filters_by_category(self):
        self.client.force_login(self.student)

        response = self.client.get(
            reverse("documents:list"),
            {"category": self.category.slug},
        )

        self.assertContains(response, self.public_document.title)
        self.assertNotContains(response, self.private_document.title)

    def test_library_rejects_invalid_filter_inputs_gracefully(self):
        self.client.force_login(self.student)

        response = self.client.get(
            reverse("documents:list"),
            {"q": "x" * 150, "category": "nonexistent-category"},
        )

        self.assertEqual(response.status_code, 200)
        messages = list(response.context["messages"])
        self.assertTrue(len(messages) >= 1)

    def test_document_detail_renders_sections_and_sources(self):
        DocumentSection.objects.create(
            document=self.public_document,
            section_type="heading",
            text="Core principles",
        )
        DocumentSource.objects.create(
            document=self.public_document,
            order=1,
            text="Nursing practice reference",
        )
        self.client.force_login(self.student)

        response = self.client.get(
            reverse("documents:detail", args=[self.public_document.pk])
        )

        self.assertContains(response, "Core principles")
        self.assertContains(response, "Nursing practice reference")

    def test_students_cannot_read_other_students_private_documents(self):
        self.client.force_login(self.student)

        response = self.client.get(
            reverse("documents:detail", args=[self.private_document.pk])
        )

        self.assertEqual(response.status_code, 404)

    def test_students_cannot_read_unpublished_or_missing_documents(self):
        self.client.force_login(self.student)

        unpublished_response = self.client.get(
            reverse("documents:detail", args=[self.unpublished_document.pk])
        )
        missing_response = self.client.get(
            reverse("documents:detail", args=[999999])
        )

        self.assertEqual(unpublished_response.status_code, 404)
        self.assertEqual(missing_response.status_code, 404)

    def test_bookmark_add_and_remove_requests_are_idempotent(self):
        self.client.force_login(self.student)
        url = reverse("documents:bookmark", args=[self.public_document.pk])
        detail_url = reverse("documents:detail", args=[self.public_document.pk])

        get_response = self.client.get(url)
        self.assertEqual(get_response.status_code, 405)

        detail_response = self.client.get(detail_url)
        self.assertContains(detail_response, 'name="action"')
        self.assertContains(detail_response, 'value="add"')

        for _ in range(2):
            add_response = self.client.post(url, {"action": "add"})
            self.assertRedirects(add_response, detail_url)
        self.assertEqual(
            self.public_document.bookmarks.filter(pk=self.student.pk).count(),
            1,
        )

        detail_response = self.client.get(detail_url)
        self.assertContains(detail_response, 'name="action"')
        self.assertContains(detail_response, 'value="remove"')

        for _ in range(2):
            remove_response = self.client.post(url, {"action": "remove"})
            self.assertRedirects(remove_response, detail_url)
        self.assertFalse(self.public_document.bookmarks.filter(pk=self.student.pk).exists())

    def test_bookmark_requests_only_change_the_requesting_users_bookmark(self):
        self.public_document.bookmarks.add(self.student)
        self.client.force_login(self.other_student)

        response = self.client.post(
            reverse("documents:bookmark", args=[self.public_document.pk]),
            {"action": "remove"},
        )

        self.assertEqual(response.status_code, 302)
        self.assertTrue(
            self.public_document.bookmarks.filter(pk=self.student.pk).exists()
        )
        self.assertFalse(
            self.public_document.bookmarks.filter(pk=self.other_student.pk).exists()
        )

    def test_bookmark_rejects_invalid_action_and_document_id(self):
        self.client.force_login(self.student)
        url = reverse("documents:bookmark", args=[self.public_document.pk])

        invalid_action_response = self.client.post(url, {"action": "toggle"})
        invalid_document_response = self.client.post(
            reverse("documents:bookmark", args=[999999]),
            {"action": "add"},
        )

        self.assertEqual(invalid_action_response.status_code, 400)
        self.assertEqual(invalid_document_response.status_code, 404)
        self.assertFalse(
            self.public_document.bookmarks.filter(pk=self.student.pk).exists()
        )

    def test_doc_id_auto_generation_avoids_collisions(self):
        existing = NursingDocument.objects.create(
            doc_id="doc_99",
            title="Manual ID doc",
            description="Occupies doc_99.",
            created_by=self.admin,
        )
        self.assertEqual(existing.doc_id, "doc_99")

        auto_doc = NursingDocument.objects.create(
            title="Next auto doc",
            description="Should skip doc_99 to doc_100.",
            created_by=self.admin,
        )
        self.assertEqual(auto_doc.doc_id, "doc_100")

    def test_auto_generated_doc_ids_are_unique_and_keep_the_existing_format(self):
        first = NursingDocument.objects.create(
            title="First generated document",
            description="A document with a generated identifier.",
            created_by=self.admin,
        )
        second = NursingDocument.objects.create(
            title="Second generated document",
            description="Another document with a generated identifier.",
            created_by=self.admin,
        )

        self.assertRegex(first.doc_id, r"^doc_\d{2,}$")
        self.assertRegex(second.doc_id, r"^doc_\d{2,}$")
        self.assertNotEqual(first.doc_id, second.doc_id)
        self.assertEqual(
            NursingDocument.objects.filter(
                doc_id__in=(first.doc_id, second.doc_id)
            ).count(),
            2,
        )

    def test_auto_generated_doc_id_retries_after_a_concurrent_collision(self):
        latest = (
            NursingDocument.objects.filter(doc_id__startswith="doc_")
            .order_by("-id")
            .first()
        )
        next_number = int(latest.doc_id.split("_", 1)[1]) + 1
        collided_id = f"doc_{next_number:02d}"
        next_id = f"doc_{next_number + 1:02d}"

        original_save = django_models.Model.save
        original_filter = NursingDocument.objects.filter
        save_attempts = 0
        collision_checks = 0

        def save_with_collision(instance, *args, **kwargs):
            nonlocal save_attempts
            if isinstance(instance, NursingDocument) and save_attempts == 0:
                save_attempts += 1
                raise IntegrityError("Simulated unique identifier collision")
            return original_save(instance, *args, **kwargs)

        class CollisionQuery:
            def __init__(self, queryset):
                self.queryset = queryset

            def exists(self):
                nonlocal collision_checks
                collision_checks += 1
                if collision_checks == 2:
                    return True
                return self.queryset.exists()

        def filter_with_collision(*args, **kwargs):
            queryset = original_filter(*args, **kwargs)
            if kwargs == {"doc_id": collided_id}:
                return CollisionQuery(queryset)
            return queryset

        with patch.object(django_models.Model, "save", new=save_with_collision):
            with patch.object(
                NursingDocument.objects,
                "filter",
                side_effect=filter_with_collision,
            ):
                document = NursingDocument.objects.create(
                    title="Collision retry document",
                    description="Created after an identifier collision.",
                    created_by=self.admin,
                )

        self.assertEqual(document.doc_id, next_id)
        self.assertEqual(save_attempts, 1)

    def test_deleting_user_does_not_delete_documents(self):
        # User creates a doc
        doc = NursingDocument.objects.create(
            title="Survivor doc",
            description="This should survive user deletion.",
            created_by=self.student,
        )
        
        # Delete the user
        self.student.delete()
        
        # Verify document still exists and created_by is null
        doc.refresh_from_db()
        self.assertIsNone(doc.created_by)
        self.assertEqual(NursingDocument.objects.filter(pk=doc.pk).count(), 1)

    def test_cannot_bookmark_another_users_private_document(self):
        self.client.force_login(self.student)
        response = self.client.post(reverse("documents:bookmark", args=[self.private_document.pk]))
        self.assertEqual(response.status_code, 404)
        self.assertFalse(self.private_document.bookmarks.filter(pk=self.student.pk).exists())

    def test_bookmark_post_without_csrf_token_is_rejected(self):
        client = Client(enforce_csrf_checks=True)
        client.force_login(self.student)
        response = client.post(reverse("documents:bookmark", args=[self.public_document.pk]))
        self.assertEqual(response.status_code, 403)

    def test_custom_404_page_is_used(self):
        self.client.force_login(self.student)
        response = self.client.get("/documents/999999/")
        self.assertContains(response, "Page or document not found", status_code=404)
