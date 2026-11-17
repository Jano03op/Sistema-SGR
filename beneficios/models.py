"""Cupos, catálogos e inscripciones de beneficios para infancias por festividad.

T1 dejó la festividad con su ventana y su cupo opcional, el cupo por delegación
y los catálogos que reemplazan el texto libre del formulario original
(REQ-01, REQ-02, REQ-03, RN-04, RN-11 y RN-13). T2 agrega la inscripción del
menor sobre el maestro compartido de personas (S1-S3, S5, S10) y T3a la
asignación al Funcionario de la delegación (S6, RN-18). T3b agrega los estados
de la inscripción y la entrega con marca, fecha y responsable (S7, S9, RN-08,
RN-12, RN-23) y T3c deja la delegación activa y los catálogos vigentes como
exigencia solo del alta. T4a agrega la confirmación del punto por el Delegado y
la actividad derivada (S4, S7, RN-14, RN-20, RN-22). T6a agrega la constancia
del intento de alta rechazado por RUT ya inscrito en la festividad (RN-01); los
reportes agregados viven en :mod:`beneficios.reportes`.
"""

from django.conf import settings
from django.core.exceptions import NON_FIELD_ERRORS, ValidationError
from django.db import models, transaction
from django.utils import timezone

from cuentas.validadores import Rol, normalizar_nombre
from organizacion.models import Delegacion, OrganizacionComunitaria, Persona

from .cupos import verificar_cupo
from .validadores import validar_telefono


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


class Inscripcion(models.Model):
    """Inscripción de un menor a una festividad (S1-S3, S5, S10).

    El menor se vincula a ``organizacion.Persona`` por su RUT normalizado: la
    inscripción no guarda un RUT propio ni un maestro paralelo (S10, RN-24).
    La unicidad por festividad se resuelve en base de datos, de modo que dos
    delegaciones no pueden inscribir dos veces al mismo menor (S3, RN-01).
    La asignación al Funcionario de la delegación la hace el Delegado (T3a,
    RN-18) y queda con quién asignó y cuándo. La entrega se registra con la
    marca de entregado, la fecha y el responsable, sin archivos adjuntos
    (T3b, S9, RN-23). La confirmación del punto por el Delegado deriva una
    ``actividades.Actividad`` marcada y deja quién la confirmó y cuándo (T4a,
    S4, S7, RN-14, RN-22): el vínculo ``actividad_derivada`` es la constancia
    de que esa inscripción ya aportó y no puede volver a aportar (RN-20).

    El estado avanza en un solo sentido (``inscrita`` → ``validada`` →
    ``entregada``) y ``anulada`` se alcanza desde ``inscrita`` o ``validada``.
    Nunca se sale de ``entregada`` y no hay retrocesos; las transiciones las
    aplica :mod:`beneficios.entregas`, que también las audita.

    La delegación activa, el rango de edad, el tramo RSH y la agrupación se
    exigen al crear; al editar o cambiar de estado solo se valida lo que la
    edición cambia (T3c), porque el catálogo puede retirarse o la delegación
    desactivarse después del evento sin invalidar el registro histórico.
    """

    class Genero(models.TextChoices):
        MASCULINO = 'masculino', 'Masculino'
        FEMENINO = 'femenino', 'Femenino'

    class Estado(models.TextChoices):
        INSCRITA = 'inscrita', 'Inscrita'
        VALIDADA = 'validada', 'Validada'
        ENTREGADA = 'entregada', 'Entregada'
        ANULADA = 'anulada', 'Anulada'

    festividad = models.ForeignKey(
        Festividad, on_delete=models.PROTECT, related_name='inscripciones',
        verbose_name='festividad')
    delegacion = models.ForeignKey(
        Delegacion, on_delete=models.PROTECT, related_name='inscripciones_beneficios',
        verbose_name='delegación')
    persona = models.ForeignKey(
        Persona, on_delete=models.PROTECT, related_name='inscripciones_beneficios',
        verbose_name='persona')
    rango_edad = models.ForeignKey(
        RangoEdad, on_delete=models.PROTECT, related_name='inscripciones',
        verbose_name='rango de edad')
    genero = models.CharField('género', max_length=9, choices=Genero.choices)
    folio_rsh = models.CharField('folio RSH', max_length=30)
    tramo_rsh = models.ForeignKey(
        TramoRSH, on_delete=models.PROTECT, related_name='inscripciones',
        verbose_name='tramo RSH')
    agrupacion = models.ForeignKey(
        OrganizacionComunitaria, on_delete=models.PROTECT,
        related_name='inscripciones_beneficios', verbose_name='agrupación')
    telefono = models.CharField(
        'teléfono', max_length=9, validators=[validar_telefono],
        error_messages={
            'max_length': 'Ingrese un teléfono de nueve dígitos que comience con 9.',
        })
    correo = models.EmailField('correo de quien registra')
    codigo = models.CharField('código', max_length=20, unique=True, editable=False,
                              blank=True)
    creado_por = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.PROTECT,
        related_name='inscripciones_beneficios_creadas', verbose_name='registrada por')
    creado_en = models.DateTimeField('fecha y hora', auto_now_add=True)
    funcionario_asignado = models.ForeignKey(
        settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.PROTECT,
        related_name='inscripciones_beneficios_asignadas',
        verbose_name='funcionario asignado')
    asignado_por = models.ForeignKey(
        settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.PROTECT,
        related_name='inscripciones_beneficios_asignadas_por',
        verbose_name='asignada por')
    asignado_en = models.DateTimeField(
        'fecha y hora de la asignación', null=True, blank=True)
    estado = models.CharField('estado', max_length=9, choices=Estado.choices,
                              default=Estado.INSCRITA)
    entregado_en = models.DateTimeField(
        'fecha y hora de la entrega', null=True, blank=True)
    entregado_por = models.ForeignKey(
        settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.PROTECT,
        related_name='inscripciones_beneficios_entregadas',
        verbose_name='entregada por')
    actividad_derivada = models.OneToOneField(
        'actividades.Actividad', null=True, blank=True, on_delete=models.PROTECT,
        related_name='inscripcion_beneficio', editable=False,
        verbose_name='actividad derivada')
    punto_confirmado_por = models.ForeignKey(
        settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.PROTECT,
        related_name='inscripciones_beneficios_confirmadas',
        verbose_name='punto confirmado por')
    punto_confirmado_en = models.DateTimeField(
        'fecha y hora de la confirmación del punto', null=True, blank=True)

    class Meta:
        verbose_name = 'inscripción'
        verbose_name_plural = 'inscripciones'
        ordering = ('-creado_en', '-pk')
        constraints = [
            models.UniqueConstraint(
                fields=['festividad', 'persona'],
                name='inscripcion_unica_por_festividad',
                violation_error_message='RUT ya ingresado.',
            ),
            models.CheckConstraint(
                condition=models.Q(genero__in=['masculino', 'femenino']),
                name='inscripcion_genero_valido',
            ),
            models.CheckConstraint(
                condition=models.Q(estado__in=['inscrita', 'validada', 'entregada',
                                                'anulada']),
                name='inscripcion_estado_valido',
            ),
            # La entrega y sus datos son un solo hecho: o están los tres, o no
            # hay ninguno. La base lo exige aunque la escritura no pase por aquí.
            models.CheckConstraint(
                condition=(
                    models.Q(estado='entregada',
                             entregado_en__isnull=False,
                             entregado_por__isnull=False)
                    | models.Q(estado__in=['inscrita', 'validada', 'anulada'],
                               entregado_en__isnull=True,
                               entregado_por__isnull=True)),
                name='inscripcion_entrega_coherente',
            ),
            # La confirmación del punto y su actividad derivada son un solo hecho:
            # si hay actividad hay confirmación, y sin actividad no queda rastro de
            # una confirmación que después pudiera repetirse (T4a, RN-20).
            models.CheckConstraint(
                condition=(
                    models.Q(actividad_derivada__isnull=False,
                             punto_confirmado_por__isnull=False,
                             punto_confirmado_en__isnull=False)
                    | models.Q(actividad_derivada__isnull=True,
                               punto_confirmado_por__isnull=True,
                               punto_confirmado_en__isnull=True)),
                name='inscripcion_confirmacion_coherente',
            ),
        ]

    def clean_fields(self, exclude=None):
        # Normalizar antes de que los campos y sus validadores se ejecuten.
        self.folio_rsh = (self.folio_rsh or '').strip()
        self.correo = (self.correo or '').strip().lower()
        self.telefono = (self.telefono or '').strip()
        super().clean_fields(exclude=exclude)

    def clean(self):
        super().clean()
        errores = {}
        # T3c: al editar o cambiar de estado solo se valida lo que la edición
        # cambia. Un catálogo retirado o una delegación desactivada después del
        # alta no pueden bloquear el registro histórico; al crear se exige todo.
        guardado = self._valores_guardados()
        delegacion_cambiada = self._cambia(guardado, 'delegacion')
        if (self.delegacion_id and delegacion_cambiada
                and not self.delegacion.activa):
            errores['delegacion'] = 'No se puede inscribir en una delegación inactiva.'
        if self.festividad_id and self._state.adding:
            # RN-08: la ventana y la vigencia de la festividad condicionan solo la
            # creación. Asignar, validar y entregar ocurren cerca o después del
            # evento, así que una inscripción existente se edita y avanza de
            # estado aunque la ventana ya esté cerrada.
            if not self.festividad.activa:
                errores['festividad'] = 'La festividad no está activa.'
            else:
                hoy = timezone.localdate()
                if not (self.festividad.apertura_inscripcion <= hoy
                        <= self.festividad.cierre_inscripcion):
                    errores['festividad'] = (
                        'La inscripción está fuera de la ventana de la festividad.')
        if (self.rango_edad_id and self._cambia(guardado, 'rango_edad')
                and not self.rango_edad.activo):
            errores['rango_edad'] = 'El rango de edad no está activo.'
        if (self.tramo_rsh_id and self._cambia(guardado, 'tramo_rsh')
                and not self.tramo_rsh.activo):
            errores['tramo_rsh'] = 'El tramo RSH no está activo.'
        if (self.agrupacion_id and self.delegacion_id
                and (delegacion_cambiada or self._cambia(guardado, 'agrupacion'))
                and self.agrupacion.delegacion_id != self.delegacion_id):
            errores['agrupacion'] = 'La agrupación pertenece a otra delegación.'
        if (self.festividad_id and self.persona_id
                and type(self)._base_manager.filter(
                    festividad_id=self.festividad_id, persona_id=self.persona_id)
                .exclude(pk=self.pk).exists()):
            errores[NON_FIELD_ERRORS] = 'RUT ya ingresado.'
        if (self.funcionario_asignado_id
                and self._cambia(guardado, 'funcionario_asignado')):
            # Solo se valida una asignación nueva: si el Funcionario se desactiva
            # después, la inscripción histórica se conserva y se puede editar.
            funcionario = self.funcionario_asignado
            if (not funcionario.is_active or funcionario.rol != Rol.FUNCIONARIO
                    or funcionario.delegacion_id != self.delegacion_id):
                errores['funcionario_asignado'] = (
                    'Debe asignarse a un Funcionario activo de la misma delegación.')
        errores.update(self._errores_de_entrega())
        if errores:
            raise ValidationError(errores)

    def _valores_guardados(self):
        """Valores guardados de los campos que solo se revalidan si cambian (T3c).

        En un alta no hay nada guardado y se valida todo. Al editar, cambiar de
        estado o asignar se compara cada campo con su valor en la base: lo que
        la edición no cambia no se vuelve a validar, porque el catálogo o la
        delegación pueden haberse retirado después del alta.
        """
        if self._state.adding or self.pk is None:
            return None
        return (type(self)._base_manager.filter(pk=self.pk)
                .values('delegacion_id', 'rango_edad_id', 'tramo_rsh_id',
                        'agrupacion_id', 'funcionario_asignado_id').first())

    def _cambia(self, guardado, campo):
        """True si el campo difiere del guardado; en un alta, siempre."""
        return (guardado is None
                or guardado[f'{campo}_id'] != getattr(self, f'{campo}_id'))

    def _errores_de_entrega(self):
        """La marca de entregado, su fecha y su responsable van juntos (RN-23)."""
        if self.estado == self.Estado.ENTREGADA:
            if self.entregado_en and self.entregado_por_id:
                return {}
            return {'estado': 'La entrega requiere fecha y responsable.'}
        if self.entregado_en or self.entregado_por_id:
            return {'estado': 'Solo una inscripción entregada registra fecha y responsable.'}
        return {}

    def tiene_entrega(self):
        """Entrega registrada: marca de entregado con fecha y responsable (S9)."""
        return self.estado == self.Estado.ENTREGADA

    def tiene_punto_confirmado(self):
        """El Delegado ya asignó el ítem y confirmó el punto (T4a, RN-14).

        La actividad derivada es la única constancia de la confirmación: si
        existe, el punto ya se contabilizó y no se confirma otra vez (RN-20).
        """
        return self.actividad_derivada_id is not None

    def permite_asignar(self):
        """La asignación se cambia mientras la inscripción siga vigente (RN-18).

        Una entrega registrada la cierra, y una inscripción anulada ya no
        admite cambios.
        """
        return self.estado in (self.Estado.INSCRITA, self.Estado.VALIDADA)

    def estado_visible(self):
        """Etiqueta del estado para el detalle."""
        return self.get_estado_display()

    def save(self, *args, **kwargs):
        with transaction.atomic():
            if self.pk:
                anterior = (type(self)._base_manager.filter(pk=self.pk)
                            .values_list('codigo', flat=True).first())
                if anterior and self.codigo and self.codigo != anterior:
                    raise ValidationError({'codigo': 'El código no se puede modificar.'})
                self.full_clean()
                return super().save(*args, **kwargs)
            self.full_clean()
            # El cupo se cuenta bajo el bloqueo de la festividad y dentro de esta
            # misma transacción: rechazar deshace también el alta de la persona.
            verificar_cupo(self)
            super().save(*args, **kwargs)
            # El código usa el id, que solo existe después de la primera escritura.
            self.codigo = f'INS-{self.festividad.anio}-{self.pk:06d}'
            super().save(update_fields=['codigo'])
            return None

    def __str__(self):
        return f'{self.codigo} · {self.persona}'


class IntentoDuplicado(models.Model):
    """Alta rechazada porque el RUT ya está inscrito en la festividad (RN-01).

    El alta rechazada no crea inscripción ni persona: deja esta constancia con la
    festividad, la delegación del intento, la fecha, el actor y el RUT
    **enmascarado**, para detectar doble postulación sin repartir datos del menor
    entre delegaciones (REQ-15, sección 3). Solo lo escribe
    :mod:`beneficios.duplicados`; el registro se lee en el reporte como conteo por
    delegación y no se edita ni se borra desde la aplicación.
    """

    festividad = models.ForeignKey(
        Festividad, on_delete=models.PROTECT, related_name='intentos_duplicados',
        verbose_name='festividad')
    delegacion = models.ForeignKey(
        Delegacion, on_delete=models.PROTECT,
        related_name='intentos_duplicados_beneficios', verbose_name='delegación')
    rut_enmascarado = models.CharField('RUT enmascarado', max_length=20)
    registrado_por = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.PROTECT,
        related_name='intentos_duplicados_beneficios',
        verbose_name='registrado por')
    registrado_en = models.DateTimeField('fecha y hora', auto_now_add=True)

    class Meta:
        verbose_name = 'intento de duplicado'
        verbose_name_plural = 'intentos de duplicado'
        ordering = ('-registrado_en', '-pk')

    def clean(self):
        super().clean()
        if not (self.rut_enmascarado or '').strip():
            raise ValidationError(
                {'rut_enmascarado': 'El RUT enmascarado es obligatorio.'})

    def save(self, *args, **kwargs):
        self.full_clean()
        return super().save(*args, **kwargs)

    def __str__(self):
        # Sin RUT: el registro se muestra en pantallas y bitácoras.
        return f'{self.festividad} · {self.delegacion}'
