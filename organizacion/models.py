import hashlib
import os
import uuid

from django.conf import settings
from django.core.exceptions import ValidationError
from django.db import models
from PIL import Image

from cuentas.validadores import normalizar_nombre

EXTENSIONES_RESPALDO = ('.pdf', '.jpg', '.jpeg', '.png')
FIRMAS_RESPALDO = {
    '.pdf': b'%PDF-',
    '.jpg': b'\xff\xd8\xff',
    '.jpeg': b'\xff\xd8\xff',
    '.png': b'\x89PNG\r\n\x1a\n',
}
MAX_BYTES_RESPALDO = 5 * 1024 * 1024  # 5 MB, misma convención que las evidencias de actividades.


def validar_archivo_respaldo(archivo):
    """Respaldo formal privado: PDF, JPG o PNG hasta 5 MB, verificado por su contenido."""
    extension = os.path.splitext(getattr(archivo, 'name', '') or '')[1].lower()
    if extension not in EXTENSIONES_RESPALDO:
        raise ValidationError('Formato no permitido. Use PDF, JPG o PNG.')
    tamano = archivo.size or 0
    if tamano > MAX_BYTES_RESPALDO:
        raise ValidationError('El archivo supera los 5 MB.')
    if tamano <= 0:
        raise ValidationError('El archivo está vacío.')
    firma = FIRMAS_RESPALDO[extension]
    archivo.seek(0)
    cabecera = archivo.read(len(firma))
    archivo.seek(0)
    if cabecera != firma:
        raise ValidationError('El archivo no corresponde al formato declarado.')
    if extension != '.pdf':
        try:
            Image.open(archivo).verify()
        except Exception:
            raise ValidationError('La imagen no es válida.') from None
        finally:
            archivo.seek(0)


def _ruta_respaldo(instance, filename):
    """Ruta sin datos personales: carpeta, identificador y extensión validada."""
    return f"felicitaciones/{instance.pk or uuid.uuid4().hex}{os.path.splitext(filename)[1].lower()}"


class ReglaAlerta(models.Model):
    class Tipo(models.TextChoices):
        POR_VENCER = 'por_vencer', 'Por vencer'
        VENCIDA = 'vencida', 'Vencida'

    class Prioridad(models.TextChoices):
        ADVERTENCIA = 'advertencia', 'Advertencia'
        CRITICA = 'critica', 'Crítica'

    nombre = models.CharField(max_length=150)
    tipo = models.CharField(max_length=10, choices=Tipo.choices, unique=True)
    dias_anticipacion = models.PositiveIntegerField(default=0)
    prioridad = models.CharField(max_length=11, choices=Prioridad.choices)
    activa = models.BooleanField(default=True)
    actualizado_por = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True,
                                        on_delete=models.PROTECT, related_name='reglas_alerta_actualizadas')
    actualizado_en = models.DateTimeField(auto_now=True)

    class Meta:
        constraints = [
            models.CheckConstraint(condition=models.Q(tipo__in=['por_vencer', 'vencida']), name='regla_alerta_tipo_valido'),
            models.CheckConstraint(condition=models.Q(prioridad__in=['advertencia', 'critica']), name='regla_alerta_prioridad_valida'),
            models.CheckConstraint(condition=models.Q(dias_anticipacion__gte=0), name='regla_alerta_dias_no_negativos'),
            models.CheckConstraint(condition=~models.Q(tipo='vencida') | models.Q(dias_anticipacion=0), name='regla_alerta_vencida_dias_cero'),
        ]

    def save(self, *args, **kwargs):
        self.full_clean()
        return super().save(*args, **kwargs)

    def __str__(self):
        return self.nombre


class CatalogoIdentidad(models.Model):
    """Nombre mínimo compartido, sin política de unicidad inventada."""

    nombre = models.CharField("nombre", max_length=150)

    class Meta:
        abstract = True

    def clean_fields(self, exclude=None):
        self.nombre = normalizar_nombre(self.nombre)
        super().clean_fields(exclude=exclude)

    def clean(self):
        self.nombre = normalizar_nombre(self.nombre)
        super().clean()

    def save(self, *, force_insert=False, force_update=False, using=None, update_fields=None):
        if update_fields is not None:
            update_fields = frozenset(update_fields)
            if not update_fields:
                return
        self.full_clean()
        return super().save(
            force_insert=force_insert, force_update=force_update,
            using=using, update_fields=update_fields,
        )

    def __str__(self):
        return self.nombre


class Delegacion(CatalogoIdentidad):
    activa = models.BooleanField(default=True)

    def desactivar(self):
        self.activa = False
        self.save(update_fields=['activa'])

    def activar(self):
        self.activa = True
        self.save(update_fields=['activa'])

    class Meta:
        verbose_name = "delegación"
        verbose_name_plural = "delegaciones"


class CategoriaOrganizacion(CatalogoIdentidad):
    clave_nombre = models.CharField(max_length=64, unique=True, editable=False)
    descripcion = models.TextField('descripción', blank=True)
    activa = models.BooleanField(default=True)

    class Meta:
        verbose_name = 'categoría de organización'
        verbose_name_plural = 'categorías de organización'
        ordering = ('nombre',)

    def clean_fields(self, exclude=None):
        self.nombre = normalizar_nombre(self.nombre)
        self.clave_nombre = hashlib.sha256(' '.join(self.nombre.split()).casefold().encode('utf-8')).hexdigest()
        super().clean_fields(exclude=exclude)

    def desactivar(self):
        self.activa = False
        self.save(update_fields=['activa'])

    def activar(self):
        self.activa = True
        self.save(update_fields=['activa'])


class OrganizacionComunitaria(models.Model):
    nombre = models.CharField('nombre', max_length=150)
    clave_nombre = models.CharField(max_length=64, unique=True, editable=False)
    delegacion = models.ForeignKey(Delegacion, on_delete=models.PROTECT, related_name='organizaciones_comunitarias')
    activa = models.BooleanField(default=True)
    categoria = models.ForeignKey(CategoriaOrganizacion, on_delete=models.PROTECT, null=True, blank=True,
                                  related_name='organizaciones', verbose_name='categoría')
    domicilio_legal = models.CharField('domicilio legal', max_length=255, blank=True)
    socios_activos = models.PositiveIntegerField('socios activos', null=True, blank=True)
    socios_detalle = models.CharField(max_length=100, blank=True)
    fecha_constitucion = models.DateField('fecha constit.', null=True, blank=True)
    numero_registro_pj = models.CharField('Nº REG. P.J.', max_length=100, blank=True)
    fecha_inscripcion = models.DateField('fecha inscripc en reg.', null=True, blank=True)
    registro_directorio = models.CharField('REG. DIR. Nº', max_length=100, blank=True)

    class Meta:
        verbose_name = 'organización comunitaria'
        verbose_name_plural = 'organizaciones comunitarias'
        ordering = ('nombre', 'pk')

    def clean_fields(self, exclude=None):
        self.nombre = normalizar_nombre(self.nombre)
        self.clave_nombre = hashlib.sha256(' '.join(self.nombre.split()).casefold().encode('utf-8')).hexdigest()
        super().clean_fields(exclude=exclude)

    def save(self, *, force_insert=False, force_update=False, using=None, update_fields=None):
        if update_fields is not None:
            update_fields = set(update_fields)
            if not update_fields:
                return
            if 'nombre' in update_fields:
                update_fields.add('clave_nombre')
        self.full_clean()
        return super().save(force_insert=force_insert, force_update=force_update, using=using, update_fields=update_fields)

    def __str__(self):
        return self.nombre


class PersonaDirectiva(models.Model):
    """Persona de la directiva de una organización comunitaria (S5, S7)."""

    class Cargo(models.TextChoices):
        PRESIDENTE = 'presidente', 'Presidente'
        VICEPRESIDENTE = 'vicepresidente', 'Vicepresidente'
        SECRETARIO = 'secretario', 'Secretario'
        TESORERO = 'tesorero', 'Tesorero'
        DIRECTOR = 'director', 'Director'

    organizacion = models.ForeignKey(OrganizacionComunitaria, on_delete=models.CASCADE,
                                     related_name='directiva')
    cargo = models.CharField('cargo', max_length=20, choices=Cargo.choices)
    nombre = models.CharField('nombre', max_length=150)
    telefono = models.CharField('teléfono', max_length=30, blank=True)
    email = models.EmailField('email', blank=True)

    class Meta:
        verbose_name = 'persona de la directiva'
        verbose_name_plural = 'personas de la directiva'
        ordering = ('cargo', 'nombre')
        constraints = [models.UniqueConstraint(fields=['organizacion', 'cargo'],
                                               name='directiva_cargo_unico')]

    def clean(self):
        super().clean()
        if not (self.telefono or '').strip() and not (self.email or '').strip():
            raise ValidationError({'telefono': 'Indique al menos un contacto: teléfono o email.'})

    def save(self, *args, **kwargs):
        self.full_clean()
        return super().save(*args, **kwargs)

    def __str__(self):
        return f'{self.get_cargo_display()}: {self.nombre}'


class FelicitacionReclamo(models.Model):
    class Tipo(models.TextChoices):
        FELICITACION = 'felicitacion', 'Felicitación'
        RECLAMO = 'reclamo', 'Reclamo'

    tipo = models.CharField(max_length=12, choices=Tipo.choices)
    fecha = models.DateField()
    asunto = models.CharField(max_length=150)
    descripcion = models.TextField(max_length=5000)
    procedencia = models.CharField(max_length=255)
    # Asignación explícita del Delegado; nulo solo en los registros históricos conservados.
    funcionario = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.PROTECT,
                                    related_name='felicitaciones_reclamos_asignadas', verbose_name='funcionario')
    # Respaldo formal privado de la felicitación; se sirve solo por su vista autorizada.
    respaldo = models.FileField(upload_to=_ruta_respaldo, blank=True, validators=[validar_archivo_respaldo],
                                verbose_name='respaldo formal',
                                help_text='PDF, JPG o PNG hasta 5 MB. Obligatorio en felicitaciones.')
    delegacion = models.ForeignKey(Delegacion, on_delete=models.PROTECT, related_name='felicitaciones_reclamos')
    creado_por = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name='felicitaciones_reclamos_creados')
    creado_en = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ('-fecha', '-pk')
        constraints = [models.CheckConstraint(condition=models.Q(tipo__in=['felicitacion', 'reclamo']), name='felicitacion_reclamo_tipo_valido')]

    def clean_fields(self, exclude=None):
        for campo in ('asunto', 'descripcion', 'procedencia'):
            valor = getattr(self, campo)
            if isinstance(valor, str):
                setattr(self, campo, valor.strip())
        super().clean_fields(exclude=exclude)

    def clean(self):
        super().clean()
        # El respaldo formal respalda felicitaciones; un reclamo registra mala atención.
        if self.tipo == self.Tipo.RECLAMO and self.respaldo:
            raise ValidationError({'respaldo': 'El respaldo formal solo aplica a felicitaciones.'})

    def save(self, *args, **kwargs):
        self.full_clean()
        return super().save(*args, **kwargs)

    def __str__(self):
        return self.asunto


class MetaFelicitacionReclamo(models.Model):
    """Meta trimestral de referencia por funcionario: cantidades, no puntaje (S7)."""

    class Trimestre(models.IntegerChoices):
        PRIMERO = 1, 'Primer trimestre'
        SEGUNDO = 2, 'Segundo trimestre'
        TERCERO = 3, 'Tercer trimestre'
        CUARTO = 4, 'Cuarto trimestre'

    funcionario = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT,
                                    related_name='metas_felicitaciones_reclamos', verbose_name='funcionario')
    anio = models.PositiveIntegerField('año')
    trimestre = models.PositiveSmallIntegerField('trimestre', choices=Trimestre.choices)
    meta_felicitaciones = models.IntegerField('meta de felicitaciones', default=0)
    maximo_reclamos = models.IntegerField('máximo de reclamos deseados', default=0)
    actualizado_por = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.PROTECT,
                                        related_name='metas_felicitaciones_reclamos_actualizadas')
    actualizado_en = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = 'meta trimestral de felicitaciones y reclamos'
        verbose_name_plural = 'metas trimestrales de felicitaciones y reclamos'
        ordering = ('-anio', '-trimestre', 'funcionario__pk')
        constraints = [
            models.UniqueConstraint(fields=['funcionario', 'anio', 'trimestre'],
                                    name='meta_felicitacion_reclamo_unica'),
            models.CheckConstraint(condition=models.Q(trimestre__gte=1, trimestre__lte=4),
                                   name='meta_felicitacion_reclamo_trimestre_valido'),
            models.CheckConstraint(condition=models.Q(meta_felicitaciones__gte=0),
                                   name='meta_felicitacion_reclamo_felicitaciones_no_negativa'),
            models.CheckConstraint(condition=models.Q(maximo_reclamos__gte=0),
                                   name='meta_felicitacion_reclamo_reclamos_no_negativo'),
        ]

    def clean(self):
        super().clean()
        errores = {}
        if self.meta_felicitaciones is not None and self.meta_felicitaciones < 0:
            errores['meta_felicitaciones'] = 'La meta de felicitaciones no puede ser negativa.'
        if self.maximo_reclamos is not None and self.maximo_reclamos < 0:
            errores['maximo_reclamos'] = 'El máximo de reclamos no puede ser negativo.'
        if errores:
            raise ValidationError(errores)

    def save(self, *args, **kwargs):
        self.full_clean()
        return super().save(*args, **kwargs)

    def __str__(self):
        return f'{self.funcionario} {self.anio}-T{self.trimestre}'


class Cargo(CatalogoIdentidad):
    descripcion = models.TextField(blank=True)
    activo = models.BooleanField(default=True)

    def desactivar(self):
        self.activo = False
        self.save(update_fields=['activo'])

    def activar(self):
        self.activo = True
        self.save(update_fields=['activo'])

    class Meta:
        verbose_name = "cargo"
        verbose_name_plural = "cargos"
