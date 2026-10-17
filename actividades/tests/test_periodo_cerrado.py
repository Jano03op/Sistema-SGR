"""RN-013 y CA-10: un período cerrado no admite nuevas decisiones de validación."""

from django.core.exceptions import ValidationError

from actividades.models import Actividad, Evidencia
from indicadores.models import Periodo

from .test_vistas import BaseVistas, url


class PeriodoCerrado(BaseVistas):
    def cerrar_periodo(self):
        Periodo.objects.filter(pk=self.periodo.pk).update(abierto=False)

    def abrir_periodo(self):
        Periodo.objects.filter(pk=self.periodo.pk).update(abierto=True)

    def test_no_se_aprueba_en_un_periodo_cerrado(self):
        evidencia = self.crear_evidencia()
        self.cerrar_periodo()
        with self.assertRaises(ValidationError):
            evidencia.aprobar(self.delegado)
        evidencia.refresh_from_db()
        self.assertEqual(evidencia.estado, Evidencia.Estado.PENDIENTE)
        self.assertEqual(evidencia.validaciones.count(), 0)

    def test_no_se_rechaza_en_un_periodo_cerrado(self):
        evidencia = self.crear_evidencia()
        self.cerrar_periodo()
        with self.assertRaises(ValidationError):
            evidencia.rechazar(self.delegado, "Foto borrosa")
        evidencia.refresh_from_db()
        self.assertEqual(evidencia.estado, Evidencia.Estado.PENDIENTE)
        self.assertEqual(evidencia.validaciones.count(), 0)

    def test_al_reabrir_el_periodo_se_puede_resolver(self):
        evidencia = self.crear_evidencia()
        self.cerrar_periodo()
        self.abrir_periodo()
        evidencia.aprobar(self.delegado)
        evidencia.refresh_from_db()
        self.assertEqual(evidencia.estado, Evidencia.Estado.APROBADA)

    def test_lo_aprobado_antes_del_cierre_sigue_contando(self):
        evidencia = self.crear_evidencia()
        evidencia.aprobar(self.delegado)
        self.cerrar_periodo()
        aprobadas = Actividad.aprobadas_de(
            self.funcionario, self.item, Periodo.objects.get(pk=self.periodo.pk))
        self.assertEqual(aprobadas.count(), 1)

    def test_la_vista_responde_409_y_no_cambia_nada(self):
        evidencia = self.crear_evidencia()
        self.cerrar_periodo()
        self.entrar(self.delegado)
        for accion, datos in (
                ("aprobar", {"accion": "aprobar"}),
                ("rechazar", {"accion": "rechazar", "observacion": "Foto borrosa"})):
            with self.subTest(accion=accion):
                respuesta = self.client.post(url("validar", evidencia.pk), datos)
                self.assertEqual(respuesta.status_code, 409)
                evidencia.refresh_from_db()
                self.assertEqual(evidencia.estado, Evidencia.Estado.PENDIENTE)
                self.assertEqual(evidencia.validaciones.count(), 0)
