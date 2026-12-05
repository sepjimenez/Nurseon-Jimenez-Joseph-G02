from unittest.mock import patch

from django.contrib.auth import get_user_model
from django.db import IntegrityError, OperationalError, transaction, connection
from django.template.loader import render_to_string
from django.test import TestCase
from django.urls import reverse

from .backends import EmailOrUsernameModelBackend
from .forms import CustomUserCreationForm, ProfileUpdateForm


User = get_user_model()


class AuthenticationBackendTests(TestCase):
    password = "NoCommonPhrase!8472"

    def setUp(self):
        self.user = User.objects.create_user(
            username="auth-user",
            email="auth-user@example.com",
            password=self.password,
        )
        self.backend = EmailOrUsernameModelBackend()

    def test_backend_authenticates_by_username_and_case_insensitive_email(self):
        self.assertEqual(
            self.backend.authenticate(
                None,
                username=self.user.username,
                password=self.password,
            ),
            self.user,
        )
        self.assertEqual(
            self.backend.authenticate(
                None,
                username=self.user.email.upper(),
                password=self.password,
            ),
            self.user,
        )

    def test_backend_returns_none_for_expected_authentication_failures(self):
        self.assertIsNone(
            self.backend.authenticate(
                None,
                username=self.user.username,
                password="incorrect-password",
            )
        )
        self.assertIsNone(
            self.backend.authenticate(
                None,
                username="unknown@example.com",
                password=self.password,
            )
        )
        self.assertIsNone(
            self.backend.authenticate(
                None,
                username="",
                password=self.password,
            )
        )

        self.user.is_active = False
        self.user.save(update_fields=["is_active"])
        self.assertIsNone(
            self.backend.authenticate(
                None,
                username=self.user.username,
                password=self.password,
            )
        )

    def test_backend_does_not_swallow_unexpected_lookup_errors(self):
        for error in (
            OperationalError("database unavailable"),
            RuntimeError("unexpected backend failure"),
        ):
            with self.subTest(error=type(error).__name__):
                with patch.object(
                    User._default_manager,
                    "filter",
                    side_effect=error,
                ):
                    with self.assertRaises(type(error)):
                        self.backend.authenticate(
                            None,
                            username=self.user.username,
                            password=self.password,
                        )

    def test_login_view_preserves_valid_and_invalid_login_behavior(self):
        login_url = reverse("login")
        for identifier in (self.user.username, self.user.email.upper()):
            with self.subTest(identifier=identifier):
                self.client.logout()
                response = self.client.post(
                    login_url,
                    {"username": identifier, "password": self.password},
                )
                self.assertEqual(response.status_code, 302)
                self.assertIn("_auth_user_id", self.client.session)

        self.client.logout()
        inactive_user = User.objects.create_user(
            username="inactive-user",
            email="inactive@example.com",
            password=self.password,
            is_active=False,
        )
        invalid_credentials = (
            (self.user.username, "incorrect-password"),
            ("unknown@example.com", self.password),
            (inactive_user.username, self.password),
        )
        for identifier, password in invalid_credentials:
            with self.subTest(identifier=identifier):
                response = self.client.post(
                    login_url,
                    {"username": identifier, "password": password},
                )
                self.assertEqual(response.status_code, 200)
                self.assertContains(
                    response,
                    "Please enter a correct username and password",
                )
                self.assertNotIn("_auth_user_id", self.client.session)


class RegistrationTests(TestCase):
    password = "NoCommonPhrase!8472"

    def registration_data(self, **overrides):
        data = {
            "username": "newstudent",
            "email": "newstudent@example.com",
            "password1": self.password,
            "password2": self.password,
        }
        data.update(overrides)
        return data

    def test_registration_requires_valid_email(self):
        for email in ("", "not-an-email"):
            with self.subTest(email=email):
                form = CustomUserCreationForm(data=self.registration_data(email=email))
                self.assertFalse(form.is_valid())
                self.assertIn("email", form.errors)

    def test_registration_rejects_case_insensitive_duplicate_email(self):
        User.objects.create_user(
            username="existing",
            email="Existing@example.com",
            password=self.password,
        )

        form = CustomUserCreationForm(
            data=self.registration_data(email="existing@EXAMPLE.com")
        )

        self.assertFalse(form.is_valid())
        self.assertIn("email", form.errors)

    def test_email_uniqueness_is_enforced_by_database(self):
        User.objects.create_user(
            username="existing",
            email="existing@example.com",
            password=self.password,
        )

        with self.assertRaises(IntegrityError):
            with transaction.atomic():
                User.objects.create_user(
                    username="duplicate",
                    email="EXISTING@example.com",
                    password=self.password,
                )

    def test_registration_assigns_student_and_hashes_password(self):
        response = self.client.post(
            reverse("signup"),
            self.registration_data(role=User.Role.ADMIN),
            follow=True,
        )

        user = User.objects.get(username="newstudent")
        self.assertEqual(user.role, User.Role.STUDENT)
        self.assertNotEqual(user.password, self.password)
        self.assertTrue(user.check_password(self.password))
        self.assertContains(response, "Account created successfully")

    def test_registration_form_does_not_expose_role(self):
        self.assertNotIn("role", CustomUserCreationForm.base_fields)

    def test_profile_requires_authentication_and_updates_current_user(self):
        user = User.objects.create_user(
            username="profile-owner",
            email="owner@example.com",
            password=self.password,
        )
        other_user = User.objects.create_user(
            username="other-user",
            email="other@example.com",
            password=self.password,
        )

        response = self.client.get(reverse("profile"))
        self.assertEqual(response.status_code, 302)

        self.client.force_login(user)
        response = self.client.post(
            reverse("profile"),
            {
                "username": "profile-owner",
                "email": "owner@example.com",
                "first_name": "Updated",
                "last_name": "",
                "specialization": "Pediatrics",
            },
        )

        self.assertEqual(response.status_code, 302)
        user.refresh_from_db()
        other_user.refresh_from_db()
        self.assertEqual(user.first_name, "Updated")
        self.assertEqual(other_user.first_name, "")


class ProfileUpdateRegressionTests(TestCase):
    password = "NoCommonPhrase!8472"

    def setUp(self):
        self.user = User.objects.create_user(
            username="profile-owner",
            email="owner@example.com",
            password=self.password,
            last_name="Existing",
            specialization="Critical Care",
        )
        self.client.force_login(self.user)

    def profile_data(self, **overrides):
        data = {
            "username": self.user.username,
            "email": self.user.email,
            "first_name": "Updated",
        }
        data.update(overrides)
        return data

    def test_updating_other_profile_fields_preserves_omitted_last_name(self):
        response = self.client.post(
            reverse("profile"),
            self.profile_data(specialization="Critical Care"),
        )

        self.assertRedirects(response, reverse("profile"))
        self.user.refresh_from_db()
        self.assertEqual(self.user.first_name, "Updated")
        self.assertEqual(self.user.last_name, "Existing")

    def test_profile_can_explicitly_change_last_name(self):
        response = self.client.post(
            reverse("profile"),
            self.profile_data(last_name="Changed", specialization="Critical Care"),
        )

        self.assertRedirects(response, reverse("profile"))
        self.user.refresh_from_db()
        self.assertEqual(self.user.last_name, "Changed")

    def test_omitted_specialization_preserves_existing_value(self):
        response = self.client.post(reverse("profile"), self.profile_data())

        self.assertRedirects(response, reverse("profile"))
        self.user.refresh_from_db()
        self.assertEqual(self.user.specialization, "Critical Care")

    def test_blank_specialization_stays_blank_without_pediatrics_fallback(self):
        self.user.specialization = ""
        self.user.save(update_fields=["specialization"])

        response = self.client.get(reverse("profile"))

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.context["form"]["specialization"].value(), "")
        self.assertRegex(
            response.content.decode(),
            r'<input type="text" name="specialization" id="id_specialization"\s+value=""',
        )

        response = self.client.post(
            reverse("profile"),
            self.profile_data(specialization=""),
        )

        self.assertRedirects(response, reverse("profile"))
        self.user.refresh_from_db()
        self.assertEqual(self.user.specialization, "")

    def test_new_user_keeps_model_specialization_default(self):
        new_user = User.objects.create_user(
            username="new-profile",
            email="new-profile@example.com",
            password=self.password,
        )

        self.assertEqual(new_user.specialization, "General Nursing")
        self.client.force_login(new_user)
        response = self.client.get(reverse("profile"))
        self.assertEqual(
            response.context["form"]["specialization"].value(),
            "General Nursing",
        )

    def test_profile_field_errors_are_available_and_displayed(self):
        invalid_values = {
            "first_name": "F" * 151,
            "last_name": "L" * 151,
            "specialization": "S" * 101,
        }
        for field, invalid_value in invalid_values.items():
            with self.subTest(field=field):
                response = self.client.post(
                    reverse("profile"),
                    self.profile_data(**{field: invalid_value}),
                )
                self.assertEqual(response.status_code, 200)
                form = response.context["form"]
                html = response.content.decode()
                self.assertIn(field, form.errors)
                self.assertIn(str(form.errors[field][0]), html)
                self.assertEqual(html.count(str(form.errors[field][0])), 1)

    def test_profile_non_field_errors_are_displayed_once(self):
        form = ProfileUpdateForm(
            data=self.profile_data(last_name="Existing", specialization="Critical Care"),
            instance=self.user,
        )
        self.assertTrue(form.is_valid())
        form.add_error(None, "Please review your profile details.")

        html = render_to_string(
            "accounts/profile.html",
            {"form": form, "user": self.user},
        )

        self.assertEqual(html.count("Please review your profile details."), 1)


class AdminStudentManagementTests(TestCase):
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
        self.client.force_login(self.admin)

    def test_admin_can_update_student_credentials_and_role(self):
        response = self.client.post(
            reverse("admin_student_edit", args=[self.student.pk]),
            {
                "username": "updated-student",
                "email": "updated@example.com",
                "first_name": "Updated",
                "last_name": "Student",
                "specialization": "Pediatrics",
                "role": User.Role.ADMIN,
            },
        )

        self.assertRedirects(response, reverse("dashboard:admin_panel"))
        self.student.refresh_from_db()
        self.assertEqual(self.student.username, "updated-student")
        self.assertEqual(self.student.email, "updated@example.com")
        self.assertEqual(self.student.role, User.Role.ADMIN)

    def test_admin_can_delete_student(self):
        response = self.client.post(
            reverse("admin_student_delete", args=[self.student.pk]),
            follow=True,
        )

        # Check the messages directly in the context
        messages = [str(m) for m in response.context['messages']]
        self.assertTrue(any("was deleted successfully" in m for m in messages))
        
        self.assertFalse(User.objects.filter(pk=self.student.pk).exists())
        self.assertTrue(User.objects.filter(pk=self.admin.pk).exists())

    def test_non_admin_cannot_manage_students(self):
        self.client.force_login(self.student)
        response = self.client.get(
            reverse("admin_student_edit", args=[self.student.pk])
        )
        self.assertEqual(response.status_code, 302)

    def test_admin_management_cannot_target_another_admin(self):
        other_admin = User.objects.create_user(
            username="other-admin",
            email="other-admin@example.com",
            password=self.password,
            role=User.Role.ADMIN,
        )

        edit_response = self.client.get(
            reverse("admin_student_edit", args=[other_admin.pk])
        )
        delete_response = self.client.get(
            reverse("admin_student_delete", args=[other_admin.pk])
        )

        self.assertEqual(edit_response.status_code, 404) 
        self.assertEqual(delete_response.status_code, 404)

    def test_demoted_admin_loses_superuser_access(self):
        other = User.objects.create_user(username="x", email="x@example.com",
                                         password=self.password, role=User.Role.ADMIN)
        self.client.post(reverse("admin_user_toggle_role", args=[other.pk]))
        other.refresh_from_db()
        self.assertEqual(other.role, User.Role.STUDENT)
        self.assertFalse(other.is_superuser)
        self.assertFalse(other.is_staff)

    def test_admin_cannot_set_another_admins_password(self):
        other = User.objects.create_user(username="y", email="y@example.com",
                                         password=self.password, role=User.Role.ADMIN)
        response = self.client.post(reverse("admin_user_password", args=[other.pk]),
            {"new_password": "BrandNewPass!9274", "confirm_password": "BrandNewPass!9274"})
        self.assertEqual(response.status_code, 404)

    def test_admin_password_form_rejects_weak_password(self):
        response = self.client.post(reverse("admin_user_password", args=[self.student.pk]),
            {"new_password": "12345678", "confirm_password": "12345678"})
        self.assertEqual(response.status_code, 200)
        self.student.refresh_from_db()
        self.assertTrue(self.student.check_password(self.password))

    def test_get_request_does_not_delete_student(self):
        self.client.get(reverse("admin_student_delete", args=[self.student.pk]))
        self.assertTrue(User.objects.filter(pk=self.student.pk).exists())


class AdminDeletionProtectionTests(TestCase):
    password = "NoCommonPhrase!8472"

    def setUp(self):
        self.admin = User.objects.create_user(
            username="administrator",
            email="admin@example.com",
            password=self.password,
            role=User.Role.ADMIN,
        )
        self.client.force_login(self.admin)

    def create_admin(self, username):
        return User.objects.create_user(
            username=username,
            email=f"{username}@example.com",
            password=self.password,
            role=User.Role.ADMIN,
        )

    def create_student(self, username):
        return User.objects.create_user(
            username=username,
            email=f"{username}@example.com",
            password=self.password,
            role=User.Role.STUDENT,
        )

    def delete_admin_url(self, user):
        return reverse("admin:accounts_customuser_delete", args=[user.pk])

    def post_bulk_delete(self, *users):
        return self.client.post(
            reverse("admin:accounts_customuser_changelist"),
            {
                "_selected_action": [str(user.pk) for user in users],
                "action": "delete_selected",
                "index": "0",
                "post": "yes",
            },
            follow=True,
        )

    def test_admin_can_be_deleted_when_another_admin_remains(self):
        other_admin = self.create_admin("other-admin")

        response = self.client.post(
            self.delete_admin_url(other_admin),
            {"post": "yes"},
            follow=True,
        )

        self.assertFalse(User.objects.filter(pk=other_admin.pk).exists())
        self.assertTrue(User.objects.filter(pk=self.admin.pk).exists())
        self.assertEqual(response.status_code, 200)

    def test_last_admin_cannot_be_deleted_individually_in_admin(self):
        response = self.client.post(
            self.delete_admin_url(self.admin),
            {"post": "yes"},
            follow=True,
        )

        self.assertTrue(User.objects.filter(pk=self.admin.pk).exists())
        self.assertContains(response, "At least one administrator account must remain.")

    def test_bulk_delete_cannot_remove_all_admins_with_students_selected(self):
        other_admin = self.create_admin("other-admin")
        student = self.create_student("student")

        response = self.post_bulk_delete(self.admin, other_admin, student)

        self.assertTrue(User.objects.filter(pk=self.admin.pk).exists())
        self.assertTrue(User.objects.filter(pk=other_admin.pk).exists())
        self.assertTrue(User.objects.filter(pk=student.pk).exists())
        self.assertContains(response, "The selected users were not deleted.")

    def test_bulk_delete_is_allowed_when_an_admin_will_remain(self):
        other_admin = self.create_admin("other-admin")
        student = self.create_student("student")

        response = self.post_bulk_delete(other_admin, student)

        self.assertEqual(response.status_code, 200)
        self.assertTrue(User.objects.filter(pk=self.admin.pk).exists())
        self.assertFalse(User.objects.filter(pk=other_admin.pk).exists())
        self.assertFalse(User.objects.filter(pk=student.pk).exists())

    def test_ordinary_user_can_still_be_deleted_in_admin(self):
        student = self.create_student("student")

        response = self.client.post(
            self.delete_admin_url(student),
            {"post": "yes"},
            follow=True,
        )

        self.assertEqual(response.status_code, 200)
        self.assertFalse(User.objects.filter(pk=student.pk).exists())
        self.assertTrue(User.objects.filter(pk=self.admin.pk).exists())
