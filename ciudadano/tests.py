import os
import shutil
import tempfile
from datetime import date, time, timedelta

from django.contrib.auth.hashers import make_password
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import Client, TestCase, override_settings
from django.urls import reverse

from ciudadano.models import AudienciaArchivo, AudienciaPublica
from panel.models import Usuario


class AudienciaArchivosTestCase(TestCase):
    """Pruebas de subida (máx. 6), normalización, reemplazo, borrado físico y vista pública."""

    def setUp(self):
        self.temp_media = tempfile.mkdtemp(prefix='test_media_audiencias_')
        self.media_override = override_settings(MEDIA_ROOT=self.temp_media)
        self.media_override.enable()

        self.admin = Usuario.objects.create(
            username='admin_test',
            email='admin@test.local',
            password=make_password('clave1234'),
            role='admin',
            is_active=True,
        )
        self.client = Client()
        session = self.client.session
        session['user_id'] = self.admin.id
        session['user_role'] = self.admin.role
        session['user_name'] = self.admin.username
        session.save()

        self.fecha_futura = (date.today() + timedelta(days=5)).strftime('%Y-%m-%d')

    def tearDown(self):
        self.media_override.disable()
        shutil.rmtree(self.temp_media, ignore_errors=True)

    def _crear_archivo_prueba(self, nombre, contenido=b'%PDF-1.4 contenido de prueba'):
        return SimpleUploadedFile(nombre, contenido, content_type='application/pdf')

    def test_crear_audiencia_con_6_archivos_normalizados_y_ver_en_detalle_publico(self):
        data = {
            'titulo': 'Audiencia Presupuesto 2027',
            'descripcion': 'Descripción de prueba de audiencia pública.',
            'fecha': self.fecha_futura,
            'hora': '10:30',
            'lugar': 'Sala de Sesiones',
            'normativa_antecedentes': 'Ordenanza 123',
            'formulario_inscripcion': 'Inscripción abierta',
            'link_formulario': '',
            'estado': AudienciaPublica.ESTADO_PUBLICADA,
            'archivos-TOTAL_FORMS': '6',
            'archivos-INITIAL_FORMS': '0',
            'archivos-MIN_NUM_FORMS': '0',
            'archivos-MAX_NUM_FORMS': '6',
        }

        nombres_sucios = [
            'Resolución Nº 1 (Año 2026).pdf',
            'Anexo Técnico — Presupuesto.pdf',
            'Plano Zonificación Ñ.pdf',
            'Cronograma de Audiencia.pdf',
            'Acta Comisión #5.pdf',
            'Informe Final (Versión 2).pdf',
        ]
        nombres_esperados = [
            'resolucion_no_1_ano_2026.pdf',
            'anexo_tecnico_presupuesto.pdf',
            'plano_zonificacion_n.pdf',
            'cronograma_de_audiencia.pdf',
            'acta_comision_5.pdf',
            'informe_final_version_2.pdf',
        ]

        for i, nombre in enumerate(nombres_sucios):
            data[f'archivos-{i}-titulo'] = f'Documento Oficial {i + 1}' if i < 3 else ''
            data[f'archivos-{i}-archivo'] = self._crear_archivo_prueba(nombre)

        resp = self.client.post(reverse('panel:audiencia_crear'), data)
        self.assertEqual(resp.status_code, 302)

        audiencia = AudienciaPublica.objects.get(titulo='Audiencia Presupuesto 2027')
        adjuntos = list(audiencia.archivos.all())
        self.assertEqual(len(adjuntos), 6)

        # Verificar normalización y existencia física en media/audiencias/{id}/
        for adj, esperado in zip(adjuntos, nombres_esperados):
            self.assertEqual(adj.nombre_archivo, esperado)
            self.assertTrue(os.path.isfile(adj.archivo.path))
            self.assertIn(os.path.join('audiencias', str(audiencia.pk)), adj.archivo.path)

        # Verificar vista pública de detalle y listado
        resp_detalle = self.client.get(reverse('ciudadano:detalle_audiencia', args=[audiencia.pk]))
        self.assertEqual(resp_detalle.status_code, 200)
        html = resp_detalle.content.decode('utf-8')
        for i in range(3):
            self.assertIn(f'Documento Oficial {i + 1}', html)
        for esperado in nombres_esperados[3:]:
            self.assertIn(esperado, html)
        for adj in adjuntos:
            self.assertIn(adj.archivo.url, html)

        resp_lista_pub = self.client.get(reverse('ciudadano:audiencias'))
        self.assertEqual(resp_lista_pub.status_code, 200)

    def test_rechaza_mas_de_6_archivos(self):
        data = {
            'titulo': 'Audiencia con 7 archivos',
            'descripcion': 'No debería permitir 7 adjuntos.',
            'fecha': self.fecha_futura,
            'hora': '11:00',
            'lugar': 'HCD',
            'estado': AudienciaPublica.ESTADO_BORRADOR,
            'archivos-TOTAL_FORMS': '7',
            'archivos-INITIAL_FORMS': '0',
            'archivos-MIN_NUM_FORMS': '0',
            'archivos-MAX_NUM_FORMS': '6',
        }
        for i in range(7):
            data[f'archivos-{i}-titulo'] = f'Doc {i + 1}'
            data[f'archivos-{i}-archivo'] = self._crear_archivo_prueba(f'doc_{i + 1}.pdf')

        resp = self.client.post(reverse('panel:audiencia_crear'), data)
        # No debe redirigir, debe volver al form con error
        self.assertEqual(resp.status_code, 200)
        self.assertEqual(AudienciaPublica.objects.count(), 0)

    def test_reemplazar_y_eliminar_archivos_borra_fisicamente_del_disco(self):
        audiencia = AudienciaPublica.objects.create(
            titulo='Audiencia Editable',
            descripcion='Prueba de edición y borrado físico.',
            fecha=date.today() + timedelta(days=10),
            hora=time(9, 0),
            lugar='Sala HCD',
            estado=AudienciaPublica.ESTADO_PUBLICADA,
            creado_por=self.admin,
        )
        adj1 = AudienciaArchivo.objects.create(
            audiencia=audiencia,
            titulo='Archivo Uno',
            archivo=self._crear_archivo_prueba('Viejo Documento 1.pdf', b'contenido viejo 1'),
            orden=1,
        )
        adj2 = AudienciaArchivo.objects.create(
            audiencia=audiencia,
            titulo='Archivo Dos',
            archivo=self._crear_archivo_prueba('Para Eliminar 2.pdf', b'contenido viejo 2'),
            orden=2,
        )

        ruta_vieja_1 = adj1.archivo.path
        ruta_vieja_2 = adj2.archivo.path
        self.assertTrue(os.path.isfile(ruta_vieja_1))
        self.assertTrue(os.path.isfile(ruta_vieja_2))

        # Editar: reemplazar adj1, eliminar adj2 y agregar un nuevo adj3
        data = {
            'titulo': 'Audiencia Editable',
            'descripcion': 'Prueba de edición y borrado físico.',
            'fecha': audiencia.fecha.strftime('%Y-%m-%d'),
            'hora': '09:00',
            'lugar': 'Sala HCD',
            'normativa_antecedentes': '',
            'formulario_inscripcion': '',
            'link_formulario': '',
            'estado': AudienciaPublica.ESTADO_PUBLICADA,
            'archivos-TOTAL_FORMS': '3',
            'archivos-INITIAL_FORMS': '2',
            'archivos-MIN_NUM_FORMS': '0',
            'archivos-MAX_NUM_FORMS': '6',
            # Form 0: reemplazar archivo de adj1
            'archivos-0-id': str(adj1.pk),
            'archivos-0-titulo': 'Archivo Uno Actualizado',
            'archivos-0-archivo': self._crear_archivo_prueba('Nuevo Reemplazo Á.pdf', b'contenido nuevo 1'),
            # Form 1: eliminar adj2
            'archivos-1-id': str(adj2.pk),
            'archivos-1-titulo': 'Archivo Dos',
            'archivos-1-DELETE': 'on',
            # Form 2: agregar adj3 nuevo
            'archivos-2-id': '',
            'archivos-2-titulo': 'Archivo Tres Nuevo',
            'archivos-2-archivo': self._crear_archivo_prueba('Tercer Adjunto Ñ.pdf', b'contenido nuevo 3'),
        }

        resp = self.client.post(reverse('panel:audiencia_editar', args=[audiencia.pk]), data)
        self.assertEqual(resp.status_code, 302)

        # adj2 debe haber desaparecido de la BD y del disco
        self.assertFalse(AudienciaArchivo.objects.filter(pk=adj2.pk).exists())
        self.assertFalse(os.path.exists(ruta_vieja_2))

        # adj1 debe tener el archivo nuevo normalizado y el archivo viejo debe haberse borrado
        adj1.refresh_from_db()
        self.assertEqual(adj1.titulo, 'Archivo Uno Actualizado')
        self.assertEqual(adj1.nombre_archivo, 'nuevo_reemplazo_a.pdf')
        self.assertFalse(os.path.exists(ruta_vieja_1))
        self.assertTrue(os.path.isfile(adj1.archivo.path))

        # adj3 debe existir en BD y en disco normalizado
        self.assertEqual(audiencia.archivos.count(), 2)
        adj3 = audiencia.archivos.exclude(pk=adj1.pk).first()
        self.assertEqual(adj3.nombre_archivo, 'tercer_adjunto_n.pdf')
        self.assertTrue(os.path.isfile(adj3.archivo.path))

        # Eliminar la audiencia completa debe borrar toda la carpeta
        carpeta = audiencia.get_ruta_carpeta_completa()
        self.assertTrue(os.path.isdir(carpeta))
        resp_del = self.client.post(reverse('panel:audiencia_eliminar', args=[audiencia.pk]))
        self.assertEqual(resp_del.status_code, 302)
        self.assertFalse(os.path.exists(carpeta))

    def test_reemplazar_archivo_con_mismo_nombre_no_deja_duplicados(self):
        audiencia = AudienciaPublica.objects.create(
            titulo='Audiencia Mismo Nombre',
            descripcion='Prueba de reemplazo con idéntico nombre normalizado.',
            fecha=date.today() + timedelta(days=7),
            hora=time(10, 0),
            lugar='Sala HCD',
            estado=AudienciaPublica.ESTADO_PUBLICADA,
            creado_por=self.admin,
        )
        adj = AudienciaArchivo.objects.create(
            audiencia=audiencia,
            titulo='Acta',
            archivo=self._crear_archivo_prueba('Acta Final.pdf', b'version 1'),
            orden=1,
        )
        ruta_inicial = adj.archivo.path
        self.assertTrue(os.path.isfile(ruta_inicial))

        data = {
            'titulo': audiencia.titulo,
            'descripcion': audiencia.descripcion,
            'fecha': audiencia.fecha.strftime('%Y-%m-%d'),
            'hora': '10:00',
            'lugar': audiencia.lugar,
            'estado': AudienciaPublica.ESTADO_PUBLICADA,
            'archivos-TOTAL_FORMS': '1',
            'archivos-INITIAL_FORMS': '1',
            'archivos-MIN_NUM_FORMS': '0',
            'archivos-MAX_NUM_FORMS': '6',
            'archivos-0-id': str(adj.pk),
            'archivos-0-titulo': 'Acta v2',
            'archivos-0-archivo': self._crear_archivo_prueba('Acta Final.pdf', b'version 2 actualizada'),
        }

        resp = self.client.post(reverse('panel:audiencia_editar', args=[audiencia.pk]), data)
        self.assertEqual(resp.status_code, 302)

        adj.refresh_from_db()
        self.assertEqual(adj.nombre_archivo, 'acta_final.pdf')
        self.assertTrue(os.path.isfile(adj.archivo.path))
        with open(adj.archivo.path, 'rb') as f:
            self.assertEqual(f.read(), b'version 2 actualizada')

        # Confirmar que solo hay 1 archivo físico en la carpeta (sin sufijos huérfanos)
        archivos_en_disco = os.listdir(audiencia.get_ruta_carpeta_completa())
        self.assertEqual(archivos_en_disco, ['acta_final.pdf'])

    def test_permite_cargar_audiencia_con_fecha_pasada(self):
        fecha_pasada = (date.today() - timedelta(days=30)).strftime('%Y-%m-%d')
        data = {
            'titulo': 'Audiencia Histórica 2025',
            'descripcion': 'Registro histórico de audiencia ya realizada.',
            'fecha': fecha_pasada,
            'hora': '09:30',
            'lugar': 'Sala de Sesiones',
            'estado': AudienciaPublica.ESTADO_PUBLICADA,
            'archivos-TOTAL_FORMS': '1',
            'archivos-INITIAL_FORMS': '0',
            'archivos-MIN_NUM_FORMS': '0',
            'archivos-MAX_NUM_FORMS': '6',
            'archivos-0-titulo': 'Acta Histórica',
            'archivos-0-archivo': self._crear_archivo_prueba('Acta Histórica.pdf'),
        }

        resp = self.client.post(reverse('panel:audiencia_crear'), data)
        self.assertEqual(resp.status_code, 302)
        self.assertTrue(AudienciaPublica.objects.filter(titulo='Audiencia Histórica 2025').exists())
