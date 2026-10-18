from django.db import models
from organizacion.validadores import validar_catalogos_activos
from organizacion.models import Cargo, Delegacion
from django.core.exceptions import ValidationError
from django.core.validators import MinValueValidator
# Create your models here.
class Periodo(models.Model):
    nombre =models.CharField(max_length=60)
    fecha_inicio=models.DateField()
    fecha_fin=models.DateField()
    abierto=models.BooleanField(default=False)

    def __str__(self):
        return self.nombre

    @property
    def dias(self):
        # Cantidad de días del período, contando inicio y fin.
        return (self.fecha_fin - self.fecha_inicio).days + 1

    def abrir(self):
        self.abierto = True
        self.full_clean()   # valida que no haya otro abierto
        self.save()

    def cerrar(self):
        self.abierto = False
        self.save()

    def clean(self):
        """
        Se ejecuta SOLO al pulsar Guardar (en el admin o en un formulario).
        Si lanza un ValidationError, el período NO se guarda y se muestra el aviso.

        Reglas:
          1. El inicio debe ser anterior al fin.
          2. Este período no puede compartir días con otro.
          3. Solo puede haber un período abierto.
        """

        # «Si falta alguna de las dos fechas, no reviso nada:
        #  el formulario ya avisa que son obligatorias.»
        if self.fecha_inicio is None or self.fecha_fin is None:
            return

        # REGLA 1
        # «Si la fecha de inicio es posterior a la de fin...»
        if self.fecha_inicio > self.fecha_fin:
            # «...avisa con este mensaje y no guardes.»
            raise ValidationError("La fecha de inicio debe ser anterior a la de fin.")

        # «Por cada período que hay guardado en la base de datos...»
        for otro in Periodo.objects.all():

            # «...si no soy yo mismo (al editar, yo también estoy en la lista)...»
            if otro.pk != self.pk:

                # «...anoto las cuatro fechas para compararlas fácil:»
                mi_inicio = self.fecha_inicio      # cuándo empieza este período
                mi_fin = self.fecha_fin            # cuándo termina este período
                su_inicio = otro.fecha_inicio      # cuándo empieza el otro
                su_fin = otro.fecha_fin            # cuándo termina el otro

                # REGLA 2
                # «Si yo empiezo antes de que él termine, Y él empieza antes de que
                #  yo termine, entonces compartimos algún día...»
                if mi_inicio <= su_fin and su_inicio <= mi_fin:
                    # «...avisa cuál es el otro período y no guardes.»
                    raise ValidationError(f"Las fechas se solapan con el período {otro.nombre}.")

                # REGLA 3
                # «Si yo estoy abierto Y el otro también está abierto...»
                if self.abierto and otro.abierto:
                    # «...avisa cuál es y no guardes.»
                    raise ValidationError(f"Ya hay un período abierto: {otro.nombre}.")


class Item(models.Model):
    nombre=models.CharField(max_length=60)
    cargo= models.ForeignKey(Cargo, on_delete=models.PROTECT, limit_choices_to={'activo': True})
    delegacion= models.ForeignKey(Delegacion, on_delete=models.PROTECT, limit_choices_to={'activa': True})
    activo=models.BooleanField(default=True)

    def clean(self):
        super().clean()
        validar_catalogos_activos(self)

    def save(self, *args, **kwargs):
        campos = kwargs.get('update_fields')
        if campos is not None:
            campos = frozenset(campos)
            kwargs['update_fields'] = campos
        # Solo esta regla: no ampliar la validación histórica de otros campos.
        validar_catalogos_activos(self, using=kwargs.get('using'), update_fields=campos)
        return super().save(*args, **kwargs)

    def __str__(self):
        return self.nombre

    def desactivar(self):
        self.activo = False
        self.save()

    def activar(self):
        self.activo = True
        self.save()


class MetaItem(models.Model):
    item=models.ForeignKey(Item, on_delete=models.PROTECT, limit_choices_to={'activo': True})
    periodo=models.ForeignKey(Periodo, on_delete=models.PROTECT)
    objetivo=models.PositiveIntegerField(validators=[MinValueValidator(1)])
    peso=models.PositiveIntegerField( validators=[MinValueValidator(1)] )


    def __str__(self):
        return f"{self.item} - {self.periodo}"

    def clean(self):
        """
        Valida la meta ANTES de guardarla (se ejecuta al pulsar Guardar en el admin
        o en un formulario). Si algo está mal, lanza un ValidationError y NO se guarda.

        Reglas:
          1. El peso debe estar entre 1 y 100.
          2. Un ítem tiene UNA sola meta por período.
          3. La suma de los pesos de todas las metas del mismo cargo, en la misma
             delegación y el mismo período, no puede pasar de 100.
        """

        # Si falta algún dato, no se puede revisar nada todavía.
        # El formulario ya avisa solo que ese campo es obligatorio.
        if self.peso is None or self.item_id is None or self.periodo_id is None:
            return

        # Regla 1: un solo peso debe estar entre 1 y 100.
        if self.peso < 1 or self.peso > 100:
            raise ValidationError("El peso debe estar entre 1 y 100.")

        # Regla 2: un ítem tiene una sola meta por período.
        metas_del_item = MetaItem.objects.filter(item=self.item, periodo=self.periodo)

        for meta_del_item in metas_del_item:
            # Si encuentra una meta de este ítem y período que NO es esta misma,
            # es un duplicado.
            if meta_del_item.pk != self.pk:
                raise ValidationError("Este ítem ya tiene una meta en este período.")

        # Regla 3: busca TODAS las metas del mismo grupo que esta:
        #   - del mismo período,
        #   - cuyo ítem es del mismo cargo,
        #   - y cuyo ítem es de la misma delegación.
        # (El cargo y la delegación no están en la meta: están en su ítem,
        #  por eso se escribe item__cargo e item__delegacion.)
        metas_del_grupo = MetaItem.objects.filter(
            periodo=self.periodo,
            item__cargo=self.item.cargo,
            item__delegacion=self.item.delegacion,
        )

        # Empieza el total con el peso de la meta que se está guardando.
        peso_total = self.peso

        # Le suma el peso de cada meta del grupo...
        for meta_del_grupo in metas_del_grupo:
            # ...menos el de esta misma meta (si ya existe en la base, al editar),
            # para no contarla dos veces. Se compara por pk, el número único de cada fila.
            if meta_del_grupo.pk != self.pk:
                peso_total = peso_total + meta_del_grupo.peso

        # La suma no puede pasar de 100.
        if peso_total > 100:
            raise ValidationError(
                f"Los pesos suman {peso_total} y no pueden pasar de 100."
            )
