from django.test import TestCase, Client
from django.urls import reverse
from .models import User, OTPVerification
from django.core import mail

class RegistrationTestCase(TestCase):
    def setUp(self):
        self.client = Client()

    def test_invalid_email_registration(self):
        response = self.client.post(reverse('accounts:register'), {
            'name': 'Test User',
            'college_email': 'test@gmail.com',
            'phone': '1234567890',
            'college_name': 'Test College',
            'password': 'password123',
            'confirm_password': 'password123',
        })
        self.assertContains(response, 'Registration is restricted to valid college email addresses.')
        self.assertEqual(len(mail.outbox), 0)

    def test_valid_email_registration_and_otp(self):
        email = 'student@heritageit.edu.in'
        response = self.client.post(reverse('accounts:register'), {
            'name': 'Test User',
            'college_email': email,
            'phone': '1234567890',
            'college_name': 'Heritage IT',
            'password': 'password123',
            'confirm_password': 'password123',
        }, follow=True)
        
        # It should redirect to OTP verification page (when followed, status code is 200)
        self.assertEqual(response.status_code, 200)
        
        # Check an email was sent
        self.assertEqual(len(mail.outbox), 1)
        self.assertIn('Your verification code is:', mail.outbox[0].body)
        
        # Check OTP verification record created
        otp_record = OTPVerification.objects.get(email=email)
        
        # Now submit OTP using session that client holds
        verify_response = self.client.post(reverse('accounts:verify_otp'), {
            'otp': otp_record.otp
        }, follow=True)
        
        self.assertEqual(verify_response.status_code, 200)
        
        # User should be created
        self.assertTrue(User.objects.filter(college_email=email).exists())
