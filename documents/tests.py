from unittest.mock import patch

from django.contrib.auth import get_user_model
from django.db import IntegrityError, models as django_models
from django.test import Client, TestCase
from django.urls import reverse

from .models import Category, DocumentSection, DocumentSource, NursingDocument, Tag


User = get_user_model()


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

    def test_admin_document_creation_enforces_minimum_lengths(self):
        self.client.force_login(self.admin)
        url = reverse("admin:documents_nursingdocument_add")
        data = {
            "title": "abc",
            "description": "1234567890",
            "read_time": "10 mins (estimated)",
            "publish_date": "2026-12-02",
            "is_published": "on",
            "content_sections-TOTAL_FORMS": "0",
            "content_sections-INITIAL_FORMS": "0",
            "sources-TOTAL_FORMS": "0",
            "sources-INITIAL_FORMS": "0",
        }

        invalid_cases = (
            ("title", "ab", "Document title must be at least 3 characters long."),
            (
                "description",
                "123456789",
                "Description must be at least 10 characters long.",
            ),
        )
        for field, value, error in invalid_cases:
            invalid_data = data.copy()
            invalid_data[field] = value
            with self.subTest(field=field):
                response = self.client.post(url, invalid_data)
                self.assertEqual(response.status_code, 200)
                self.assertContains(response, error)

        valid_response = self.client.post(url, data)
        self.assertEqual(valid_response.status_code, 302)
        document = NursingDocument.objects.get(title="abc")
        self.assertEqual(len(document.title), 3)
        self.assertEqual(len(document.description), 10)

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
