from django.test import TestCase, Client
from django.urls import reverse, resolve
from django.core.files.uploadedfile import SimpleUploadedFile
from django.core.exceptions import PermissionDenied
from django.contrib.auth import get_user_model
from .forms import UserRegistrationForm, UserLoginForm, UserProfileForm
from .decorators import role_required, student_required
from .views import RegisterView, LoginView, LogoutView, ProfileView, ProfileEditView, PasswordChangeView

User = get_user_model()

class TestUserModel(TestCase):
    def test_create_user_with_role_and_fields(self):
        user = User.objects.create_user(username='john', password='pass12345', email='john@example.com', role=User.Role.STUDENT, phone_number='+1123')
        self.assertEqual(user.username, 'john')
        self.assertEqual(user.email, 'john@example.com')
        self.assertTrue(user.is_student())
        self.assertFalse(user.is_restaurant_owner())

    def test_get_full_name(self):
        u1 = User.objects.create_user(username='u1', password='x')
        self.assertEqual(u1.get_full_name(), 'u1')
        u1.first_name, u1.last_name = 'Jane', 'Doe'
        u1.save()
        self.assertEqual(u1.get_full_name(), 'Jane Doe')

class TestUserForms(TestCase):
    def test_registration_form_valid(self):
        form = UserRegistrationForm(data={
            'username':'alice','email':'alice@example.com','first_name':'Alice','last_name':'A','phone_number':'12345','role':User.Role.STUDENT,
            'password1':'S3cretpass!!','password2':'S3cretpass!!'
        })
        self.assertTrue(form.is_valid(), form.errors)

    def test_registration_duplicate_email(self):
        User.objects.create_user(username='x', email='dup@example.com', password='zzzzzzzz')
        form = UserRegistrationForm(data={
            'username':'y','email':'dup@example.com','password1':'S3cretpass!!','password2':'S3cretpass!!','role':User.Role.STUDENT
        })
        self.assertFalse(form.is_valid())
        self.assertIn('email', form.errors)

    def test_profile_form_image_validation(self):
        pic = SimpleUploadedFile('test.txt', b'not an image', content_type='text/plain')
        form = UserProfileForm(data={'email':'a@b.com'}, files={'profile_picture': pic})
        self.assertFalse(form.is_valid())
        self.assertIn('profile_picture', form.errors)

class TestAuthenticationViews(TestCase):
    def setUp(self):
        self.client = Client()
        self.user = User.objects.create_user(username='bob', email='bob@example.com', password='S3cretpass!!')

    def test_register_view_get(self):
        url = reverse('accounts:register')
        res = self.client.get(url)
        self.assertEqual(res.status_code, 200)
        self.assertContains(res, 'Create Your Account')

    def test_register_view_post(self):
        url = reverse('accounts:register')
        data = {
            'username':'newuser','email':'new@ex.com','first_name':'N','last_name':'U','phone_number':'','role':User.Role.STUDENT,
            'password1':'S3cretpass!!','password2':'S3cretpass!!'
        }
        res = self.client.post(url, data, follow=True)
        self.assertEqual(res.status_code, 200)
        self.assertTrue(User.objects.filter(username='newuser').exists())

    def test_login_logout_flow(self):
        login_url = reverse('accounts:login')
        res = self.client.post(login_url, {'username':'bob','password':'S3cretpass!!'}, follow=True)
        self.assertEqual(res.status_code, 200)
        profile_url = reverse('accounts:profile')
        res = self.client.get(profile_url)
        self.assertEqual(res.status_code, 200)
        logout_url = reverse('accounts:logout')
        res = self.client.get(logout_url, follow=True)
        self.assertEqual(res.status_code, 200)

    def test_profile_requires_login(self):
        url = reverse('accounts:profile')
        res = self.client.get(url)
        self.assertEqual(res.status_code, 302)

class TestRoleDecorators(TestCase):
    def setUp(self):
        self.client = Client()
        self.student = User.objects.create_user(username='stu', password='pass12345', role=User.Role.STUDENT)
        self.owner = User.objects.create_user(username='own', password='pass12345', role=User.Role.RESTAURANT_OWNER)

    def test_role_required_allows_matching(self):
        @role_required([User.Role.STUDENT])
        def view(request):
            return None
        class Dummy: pass
        req = type('R', (), {'user': self.student, 'get_full_path': lambda s: '/x'})()
        self.assertIsNone(view(req))

    def test_role_required_denies_non_matching(self):
        @role_required([User.Role.RESTAURANT_OWNER])
        def view(request):
            return None
        req = type('R', (), {'user': self.student, 'get_full_path': lambda s: '/x'})()
        with self.assertRaises(PermissionDenied):
            view(req)

class TestAccountsURLs(TestCase):
    def test_urls_resolve(self):
        self.assertEqual(resolve(reverse('accounts:register')).func.view_class, RegisterView)
        self.assertEqual(resolve(reverse('accounts:login')).func.view_class, LoginView)
        self.assertEqual(resolve(reverse('accounts:logout')).func.view_class, LogoutView)
        self.assertEqual(resolve(reverse('accounts:profile')).func.view_class, ProfileView)
        self.assertEqual(resolve(reverse('accounts:edit_profile')).func.view_class, ProfileEditView)
        self.assertEqual(resolve(reverse('accounts:change_password')).func.view_class, PasswordChangeView)
