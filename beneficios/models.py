"""Cupos y catálogos de beneficios para infancias por festividad.

Solo la capa de datos de T1: la festividad con su ventana y su cupo opcional,
el cupo por delegación y los catálogos que reemplazan el texto libre del
formulario original (REQ-01, REQ-02, REQ-03, RN-04, RN-11 y RN-13).
Las inscripciones, entregas y puntajes no viven en esta app todavía.
"""

from django.core.exceptions import ValidationError
from django.db import models

from cuentas.validadores import normalizar_nombre
from organizacion.models import Delegacion


class Festividad(models.Model):
    """Evento que agrupa las inscripciones (NAVIDAD, DÍA DEL NIÑO, ANIVERSARIO...).

    ``fecha_evento`` no puede quedar antes de ``apertura_inscripcion``: el
    evento no ocurre antes de que exista la ventana para inscribirse. Puede
    quedar después de ``cierre_inscripcion``, porque lo habitual es cerrar las
    inscripciones unos días antes de la entrega.
    """

    nombre = models.CharField('nombre', max_length=150)
    anio = models.PositiveSmallIntegerField('año')
    fecha_evento = models.DateField('fecha del evento')
    apertura_inscripcion = models.DateField('apertura de inscripción')
    cierre_inscripcion = models.DateField('cierre de inscripción')
    cupo = models.PositiveIntegerField('cupo', null=True, blank=True)
    activa = models.BooleanField('activa', default=True)

    class Meta:
        verbose_name = 'festividad'
        verbose_name_plural = 'festividades'
        constraints = [
            models.CheckConstraint(
                condition=models.Q(apertura_inscripcion__lte=models.F('cierre_inscripcion')),
                name='festividad_apertura_no_posterior_al_cierre',
            ),
            models.CheckConstraint(
                condition=models.Q(fecha_evento__gte=models.F('apertura_inscripcion')),
                name='festividad_evento_no_anterior_a_apertura',
            ),
            models.CheckConstraint(
                condition=models.Q(cupo__isnull=True) | models.Q(cupo__gt=0),
                name='festividad_cupo_positivo',
            ),
            models.UniqueConstraint(
                fields=['nombre', 'anio'],
                name='festividad_nombre_anio_unico',
            ),
        ]

    def clean(self):
        self.nombre = normalizar_nombre(self.nombre)
        super().clean()

    def save(self, *args, **kwargs):
        self.full_clean()
        return super().save(*args, **kwargs)

    def __str__(self):
        return f'{self.nombre} {self.anio}'


class CupoDelegacion(models.Model):
    """Límite de inscripciones de una festividad para una delegación (RN-11).

    Convive con el cupo global de la festividad y solo admite delegaciones
    activas al crear o cambiar la delegación (RN-13); un cupo histórico cuya
    delegación se desactiva después se conserva.
    """

    festividad = models.ForeignKey(
        Festividad, on_delete=models.PROTECT, related_name='cupos_por_delegacion')
    delegacion = models.ForeignKey(
        Delegacion, on_delete=models.PROTECT, related_name='cupos_de_beneficios')
    limite = models.PositiveIntegerField('límite')

    class Meta:
        verbose_name = 'cupo por delegación'
        verbose_name_plural = 'cupos por delegación'
        constraints = [
            models.UniqueConstraint(
                fields=['festividad', 'delegacion'],
                name='cupo_delegacion_unico_por_festividad',
            ),
            models.CheckConstraint(
                condition=models.Q(limite__gt=0),
                name='cupo_delegacion_limite_positivo',
            ),
        ]

    def clean(self):
        super().clean()
        if self.delegacion_id is None:
            return
        if not self._state.adding:
            anterior = (type(self)._base_manager.filter(pk=self.pk)
                        .values_list('delegacion_id', flat=True).first())
            if anterior == self.delegacion_id:
                return
        if not self.delegacion.activa:
            raise ValidationError(
                {'delegacion': 'No se puede asignar una delegación inactiva.'})

    def save(self, *args, **kwargs):
        self.full_clean()
        return super().save(*args, **kwargs)

    def __str__(self):
        return f'{self.festividad} / {self.delegacion} ({self.limite})'


class CatalogoBeneficio(models.Model):
    """Catálogo cerrado de valores administrables, sin texto libre (REQ-03).

    ``valor`` es el número que ordena y compara el catálogo; ``activo``
    permite retirar un valor sin borrar los registros que ya lo usan.
    """

    nombre = models.CharField('nombre', max_length=50)
    valor = models.PositiveSmallIntegerField('valor')
    activo = models.BooleanField('activo', default=True)

    class Meta:
        abstract = True
        ordering = ('valor', 'nombre')

    def clean(self):
        self.nombre = normalizar_nombre(self.nombre)
        super().clean()

    def save(self, *args, **kwargs):
        self.full_clean()
        return super().save(*args, **kwargs)

    def __str__(self):
        return self.nombre


class RangoEdad(CatalogoBeneficio):
    """Tramo de edad del menor; ``valor`` es la edad mínima del tramo."""

    class Meta:
        verbose_name = 'rango de edad'
        verbose_name_plural = 'rangos de edad'
        ordering = ('valor', 'nombre')


class TramoRSH(CatalogoBeneficio):
    """Tramo del Registro Social de Hogares; ``valor`` es el porcentaje (RN-04)."""

    valor = models.PositiveSmallIntegerField('porcentaje')

    class Meta:
        verbose_name = 'tramo RSH'
        verbose_name_plural = 'tramos RSH'
        ordering = ('valor', 'nombre')
