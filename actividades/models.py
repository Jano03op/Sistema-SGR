"""Actividades registradas por los funcionarios."""

import os

from django.conf import settings
from django.core.exceptions import PermissionDenied, ValidationError
from django.db import models, transaction
from django.utils.text import slugify

from cuentas.validadores import Rol
from indicadores.models import Periodo

from .validadores import validar_archivo_evidencia, validar_telefono


class Actividad(models.Model):
    funcionario = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="actividades")
    item = models.ForeignKey(
        "indicadores.Item", on_delete=models.PROTECT, related_name="actividades")
    fecha = models.DateField()
    descripcion = models.TextField()
    accion = models.TextField(blank=True)
    contacto = models.CharField(max_length=150, blank=True)
    telefono = models.CharField(max_length=20, blank=True, validators=[validar_telefono])
    ingresa_agenda = models.BooleanField(default=False)
    TIPO_CHOICES = [("", "Sin declarar"), ("ejecucion", "Ejecución"), ("preparacion", "Preparación")]
    BENEFICIARIO_CHOICES = [("", "Sin declarar"), ("otro", "Otra persona"), ("delegado", "Delegado")]
    tipo_declarado = models.CharField("Tipo de gestión", max_length=12, choices=TIPO_CHOICES, blank=True, default="")
    beneficiario_declarado = models.CharField("Beneficiario", max_length=8, choices=BENEFICIARIO_CHOICES, blank=True, default="")
    tipo_confirmado = models.CharField(max_length=12, choices=TIPO_CHOICES, blank=True, default="")
    beneficiario_confirmado = models.CharField(max_length=8, choices=BENEFICIARIO_CHOICES, blank=True, default="")
    puntuar = models.BooleanField(null=True, blank=True, default=None)
    revision_puntaje = models.PositiveIntegerField(default=1)
    codigo = models.CharField(max_length=20, unique=True, editable=False, blank=True)
    creada_en = models.DateTimeField(auto_now_add=True)
    asignada_por = models.ForeignKey(
        settings.AUTH_USER_MODEL, null=True, blank=True, editable=False,
        on_delete=models.PROTECT, related_name="actividades_asignadas")

    class Meta:
        verbose_name = "actividad"
        verbose_name_plural = "actividades"

    def __str__(self):
        return self.codigo or "Actividad sin código"

    def clean(self):
        errores = {}
        if not (self.descripcion or "").strip():
            errores["descripcion"] = "La descripción es obligatoria."

        if self.funcionario_id:
            funcionario = self.funcionario
            if funcionario.rol != Rol.FUNCIONARIO:
                errores["funcionario"] = "Solo un Funcionario registra actividades."
            elif self.item_id:
                if not self.item.activo:
                    errores["item"] = "El ítem está inactivo."
                elif (self.item.cargo_id != funcionario.cargo_id
                      or self.item.delegacion_id != funcionario.delegacion_id):
                    errores["item"] = "El ítem no corresponde al cargo y delegación del funcionario."

        if self.fecha and not Periodo.objects.filter(
                abierto=True, fecha_inicio__lte=self.fecha, fecha_fin__gte=self.fecha).exists():
            errores["fecha"] = "La fecha debe caer dentro de un período abierto."

        if errores:
            raise ValidationError(errores)

    def save(self, *args, **kwargs):
        self.full_clean()
        with transaction.atomic():
            if self.pk:
                # El código se fijó al crear: cualquier cambio posterior se rechaza.
                if Actividad.objects.filter(pk=self.pk).exclude(codigo=self.codigo).exists():
                    raise ValidationError({"codigo": "El código no se puede modificar."})
                return super().save(*args, **kwargs)
            super().save(*args, **kwargs)
            # El código usa el id, que solo existe después de la primera escritura.
            self.codigo = f"ACT-{self.fecha.year}-{self.pk:06d}"
            super().save(update_fields=["codigo"])

    def puede_editar(self, usuario):
        """True si el usuario es el dueño y no hay evidencia bloqueante (pendiente o aprobada)."""
        if usuario.pk != self.funcionario_id:
            return False
        try:
            evidencia = self.evidencia
        except Evidencia.DoesNotExist:
            return True
        return evidencia.estado == Evidencia.Estado.RECHAZADA

    @classmethod
    def puntuables(cls, queryset):
        """Filtro común: decisión, exclusiones, evidencia y meta del período de la fecha."""
        from django.db.models import Exists, OuterRef
        from django.db.models.functions import Trim
        from indicadores.models import MetaItem

        metas = MetaItem.objects.filter(item_id=OuterRef('item_id'),
            periodo__fecha_inicio__lte=OuterRef('fecha'), periodo__fecha_fin__gte=OuterRef('fecha'))
        return (queryset.annotate(_tiene_meta=Exists(metas), _nombre_limpio=Trim('contacto'),
                                  _telefono_limpio=Trim('telefono'))
                .filter(_tiene_meta=True, evidencia__estado=Evidencia.Estado.APROBADA,
                        puntuar=True, tipo_confirmado='ejecucion', beneficiario_confirmado='otro')
                .exclude(_nombre_limpio='').exclude(_telefono_limpio=''))

    @classmethod
    def aprobadas_de(cls, funcionario, item, periodo):
        return cls.puntuables(cls.objects.filter(
            funcionario=funcionario, item=item, fecha__gte=periodo.fecha_inicio,
            fecha__lte=periodo.fecha_fin))

    @transaction.atomic
    def revisar_puntaje(self, usuario, *, revision, tipo, beneficiario, puntuar):
        from .gestion_solicitudes import identidad
        from .senales import registrar
        from .historial import CambioActividad

        actor = identidad(usuario)
        actual = Actividad.objects.select_related('funcionario').get(pk=self.pk)
        if actor.rol != Rol.DELEGADO or actor.delegacion_id != actual.funcionario.delegacion_id:
            raise PermissionDenied('Solo el Delegado activo de la delegación puede revisar.')
        periodo = Periodo.objects.select_for_update().filter(
            abierto=True, fecha_inicio__lte=actual.fecha, fecha_fin__gte=actual.fecha).first()
        if not periodo:
            raise ValidationError('El período de esta actividad está cerrado.')
        if not Evidencia.objects.filter(actividad=actual, estado=Evidencia.Estado.APROBADA).exists():
            raise ValidationError('La evidencia debe estar aprobada.')
        if tipo not in ('ejecucion', 'preparacion') or beneficiario not in ('otro', 'delegado') or not isinstance(puntuar, bool):
            raise ValidationError('Confirme el tipo, beneficiario y decisión de puntaje.')
        if puntuar and (tipo != 'ejecucion' or beneficiario != 'otro' or
                        not actual.contacto.strip() or not actual.telefono.strip()):
            raise ValidationError('Esta gestión está excluida del puntaje.')
        if not Actividad.objects.filter(pk=self.pk, revision_puntaje=revision).update(
                tipo_confirmado=tipo, beneficiario_confirmado=beneficiario,
                puntuar=puntuar, revision_puntaje=models.F('revision_puntaje') + 1):
            raise ValidationError('La decisión cambió. Recargue antes de reintentar.')
        registrar(actual, CambioActividad.Accion.PUNTAJE, actor,
                  {'tipo': tipo, 'beneficiario': beneficiario, 'puntuar': puntuar})
        self.refresh_from_db()


def _ruta_evidencia(instance, filename):
    nombre_base = slugify(os.path.splitext(os.path.basename(filename))[0])
    ext = os.path.splitext(filename)[1].lower()
    return f"evidencias/{instance.actividad_id}_{nombre_base}{ext}"


class Evidencia(models.Model):
    class Estado(models.TextChoices):
        PENDIENTE = "pendiente", "Pendiente"
        APROBADA = "aprobada", "Aprobada"
        RECHAZADA = "rechazada", "Rechazada"

    actividad = models.OneToOneField(
        Actividad, on_delete=models.PROTECT, related_name="evidencia")
    archivo = models.ImageField(
        upload_to=_ruta_evidencia,
        validators=[validar_archivo_evidencia],
    )
    estado = models.CharField(
        max_length=10, choices=Estado.choices, default=Estado.PENDIENTE)
    observacion = models.TextField(blank=True)
    validador = models.ForeignKey(
        settings.AUTH_USER_MODEL, null=True, blank=True,
        on_delete=models.PROTECT, related_name="evidencias_validadas")
    validada_en = models.DateTimeField(null=True, blank=True)
    subida_en = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = "evidencia"
        verbose_name_plural = "evidencias"

    def __str__(self):
        return f"Evidencia de {self.actividad}"

    def save(self, *args, **kwargs):
        # Ejecutar validadores (incluyendo validar_archivo_evidencia) al crear.
        if self._state.adding:
            self.full_clean()
        super().save(*args, **kwargs)

    def _verificar_delegado(self, usuario):
        """Re-lee el usuario desde la BD; exige Delegado activo de la misma delegación."""
        from django.contrib.auth.models import AnonymousUser
        from cuentas.models import Usuario as UsuarioModel

        if isinstance(usuario, AnonymousUser) or not getattr(usuario, "pk", None):
            raise PermissionDenied("Solo el Delegado activo de la delegación puede validar.")

        fresco = UsuarioModel.objects.get(pk=usuario.pk)
        delegacion_actividad = self.actividad.funcionario.delegacion_id

        if (not fresco.is_active
                or fresco.rol != Rol.DELEGADO
                or fresco.pk == self.actividad.funcionario_id
                or fresco.delegacion_id != delegacion_actividad):
            raise PermissionDenied("Solo el Delegado activo de la delegación puede validar.")

    def _resolver(self, usuario, estado, observacion):
        from django.utils import timezone

        self._verificar_delegado(usuario)
        if not Evidencia.objects.filter(pk=self.pk, estado=self.Estado.PENDIENTE).exists():
            raise ValidationError("Esta evidencia ya fue resuelta.")
        self._verificar_periodo_abierto()
        if estado == self.Estado.RECHAZADA and not (observacion or "").strip():
            raise ValidationError("El motivo del rechazo es obligatorio.")

        cambios = {
            "estado": estado,
            "validador_id": usuario.pk,
            "validada_en": timezone.now(),
            "observacion": observacion,
        }
        with transaction.atomic():
            # La condición se evalúa al escribir: una instancia vieja no decide dos veces.
            actualizadas = Evidencia.objects.filter(
                pk=self.pk, estado=self.Estado.PENDIENTE,
            ).update(**cambios)
            if not actualizadas:
                raise ValidationError("Esta evidencia ya fue resuelta.")
            Validacion.objects.create(
                evidencia=self, verificador_id=usuario.pk,
                resultado=estado, observacion=observacion)

        for campo, valor in cambios.items():
            setattr(self, campo, valor)

    def _verificar_periodo_abierto(self):
        """Un período cerrado no admite nuevas decisiones (RN-013, CA-10)."""
        fecha = self.actividad.fecha
        if not Periodo.objects.filter(
                abierto=True, fecha_inicio__lte=fecha, fecha_fin__gte=fecha).exists():
            raise ValidationError("El período de esta actividad está cerrado.")

    def aprobar(self, usuario):
        self._resolver(usuario, self.Estado.APROBADA, "")

    def rechazar(self, usuario, motivo):
        self._resolver(usuario, self.Estado.RECHAZADA, motivo)

    def corregir(self, usuario, nuevo_archivo):
        """El dueño reenvía la evidencia cuando fue rechazada."""
        if self.estado != self.Estado.RECHAZADA:
            raise ValidationError("Solo se puede corregir una evidencia rechazada.")
        if usuario.pk != self.actividad.funcionario_id:
            raise PermissionDenied("Solo el dueño de la actividad puede corregir la evidencia.")
        self.archivo = nuevo_archivo
        self.estado = self.Estado.PENDIENTE
        self.validador_id = None
        self.validada_en = None
        self.observacion = ""
        self.full_clean()
        with transaction.atomic():
            # Reclamar el estado persistido antes de escribir la foto, también en SQLite.
            actualizadas = Evidencia.objects.filter(
                pk=self.pk, estado=self.Estado.RECHAZADA,
            ).update(estado=self.Estado.PENDIENTE)
            if not actualizadas:
                raise ValidationError("Solo se puede corregir una evidencia rechazada.")
            self.save(update_fields=[
                "archivo", "estado", "validador_id", "validada_en", "observacion",
            ])


class Validacion(models.Model):
    """Registro inmutable de cada decisión sobre una evidencia."""

    evidencia = models.ForeignKey(
        Evidencia, on_delete=models.PROTECT, related_name="validaciones")
    verificador = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.PROTECT,
        related_name="validaciones_emitidas")
    resultado = models.CharField(max_length=10)  # "aprobada" | "rechazada"
    observacion = models.TextField(blank=True)
    registrada_en = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = "validación"
        verbose_name_plural = "validaciones"

    def __str__(self):
        return f"{self.resultado} por {self.verificador} ({self.registrada_en})"

    def save(self, *args, **kwargs):
        if not self._state.adding:
            raise ValidationError("Los registros de validación no se pueden editar.")
        super().save(*args, **kwargs)

    def delete(self, *args, **kwargs):
        raise ValidationError("Los registros de validación no se pueden eliminar.")


from .cupos import CupoDiario  # noqa: E402,F401
from .historial import CambioActividad  # noqa: E402,F401  (historial de cambios, RF-036)
from .solicitudes import Solicitud, MovimientoSolicitud  # noqa: E402,F401
