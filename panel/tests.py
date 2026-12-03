from django.conf import settings
from django.contrib.auth.hashers import make_password
from django.test import Client, TestCase
from django.urls import reverse
from django.utils import timezone

from panel.models import Usuario


class SesionTimeoutTestCase(TestCase):
    """Pruebas de expiración de sesión por inactividad (30 minutos)."""

    def setUp(self):
        self.usuario = Usuario.objects.create(
            username='admin_sesion',
            email='admin_sesion@test.local',
            password=make_password('clave1234'),
            role='admin',
            is_active=True,
        )
        self.client = Client()

    def _iniciar_sesion(self):
        return self.client.post(
            reverse('panel:login'),
            {'email': self.usuario.email, 'password': 'clave1234'},
        )

    def test_login_configura_last_activity_y_expiracion_30_min(self):
        resp = self._iniciar_sesion()
        self.assertRedirects(resp, reverse('panel:dashboard'))
        session = self.client.session
        self.assertEqual(session.get('user_id'), self.usuario.id)
        self.assertIsNotNone(session.get('last_activity'))
        self.assertEqual(session.get_expiry_age(), settings.SESSION_COOKIE_AGE)
        self.assertEqual(settings.SESSION_COOKIE_AGE, 1800)

    def test_actividad_dentro_de_30_min_renueva_sesion(self):
        self._iniciar_sesion()

        # Simular que pasaron 10 minutos desde el último clic
        hace_10_min = int(timezone.now().timestamp()) - 600
        session = self.client.session
        session['last_activity'] = hace_10_min
        session.save()

        resp = self.client.get(reverse('panel:dashboard'))
        self.assertEqual(resp.status_code, 200)

        # last_activity debe haberse renovado
        self.assertGreater(self.client.session.get('last_activity'), hace_10_min)

    def test_inactividad_mayor_a_30_min_expira_sesion_y_redirige_a_login(self):
        self._iniciar_sesion()

        # Simular 31 minutos de inactividad
        hace_31_min = int(timezone.now().timestamp()) - (settings.SESSION_COOKIE_AGE + 60)
        session = self.client.session
        session['last_activity'] = hace_31_min
        session.save()

        resp = self.client.get(reverse('panel:dashboard'), follow=True)
        self.assertRedirects(resp, reverse('panel:login'))
        self.assertIsNone(self.client.session.get('user_id'))
        html = resp.content.decode('utf-8')
        self.assertIn('expiró por inactividad', html)

    def test_usuario_desactivado_con_sesion_abierta_es_expulsado(self):
        self._iniciar_sesion()

        self.usuario.is_active = False
        self.usuario.save(update_fields=['is_active'])

        resp = self.client.get(reverse('panel:dashboard'))
        self.assertRedirects(resp, reverse('panel:login'))
        self.assertIsNone(self.client.session.get('user_id'))
