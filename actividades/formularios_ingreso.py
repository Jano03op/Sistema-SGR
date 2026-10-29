"""Un solo ingreso; cada destino conserva su formulario y validación canónicos."""
from datetime import timedelta

from django import forms
from django.utils import timezone

from .formularios import FormularioActividad
from .formularios_solicitudes import FormularioSolicitud


class FormularioIngreso(forms.Form):
    def __init__(self, *args, funcionario, **kwargs):
        super().__init__(*args, **kwargs)
        self.funcionario = funcionario
        self.hoy = timezone.localdate()
        actividad = FormularioActividad(funcionario=funcionario)
        solicitud = FormularioSolicitud(usuario=funcionario)
        self.fields = actividad.fields
        self.fields["foto"].required = False
        self.fields["fecha"].initial = self.hoy
        self.fields["fecha"].widget.format = "%Y-%m-%d"
        self.fields["fecha"].widget.attrs["min"] = (self.hoy - timedelta(days=7)).isoformat()
        self.fields["junta_vecinos"] = solicitud.fields["junta_vecinos"]
        self.fields["dependencia"] = solicitud.fields["dependencia"]
        self.fields["accion"].label = "Acción / avance"
        self.fields["ingresa_agenda"].label = "Mostrar la actividad realizada en agenda"
        self.fields["foto"].help_text = "Opcional. JPG, PNG o WEBP, hasta 5 MB. Requiere revisión del delegado."
        self.fields["fecha"].help_text = "Hoy y hasta 7 días atrás: actividad realizada. Una fecha posterior: solicitud en el Tubo."
        self.fields["contacto"].help_text = "Obligatorio para una solicitud futura."
        self.fields["junta_vecinos"].help_text = "Solo para solicitudes futuras, si corresponde."
        self.fields["dependencia"].help_text = "Solo para solicitudes futuras; indique qué falta."
        self.order_fields(["fecha", "descripcion", "accion", "contacto", "telefono",
                           "item", "ingresa_agenda", "junta_vecinos", "dependencia", "foto"])

    def grupos(self):
        for titulo, nombres in (
            ("Fecha y actividad", ("fecha", "descripcion", "accion")),
            ("Contacto", ("contacto", "telefono")),
            ("Ítem y agenda", ("item", "junta_vecinos", "dependencia")),
            ("Evidencia", ("foto",)),
        ):
            yield titulo, [self[nombre] for nombre in nombres]

    def clean(self):
        datos = super().clean()
        fecha = datos.get("fecha")
        if not fecha:
            return datos
        if fecha < self.hoy - timedelta(days=7):
            self.add_error("fecha", "Solo puede registrar actividades desde hoy hasta 7 días atrás inclusive.")
            return datos
        self.es_futura = fecha > self.hoy
        canonicos = self.data.copy()
        accion_guardado = self.data.get("accion_guardado")
        if accion_guardado is not None:
            if accion_guardado not in ("guardar", "tubo"):
                self.add_error(None, "Acción de guardado desconocida.")
            if datos.get("ingresa_agenda"):
                self.add_error(None, "No combine la opción antigua de agenda con los botones de guardado.")
            # Las solicitudes futuras siempre conservan su único flujo canónico.
            canonicos["ingresa_agenda"] = "on" if accion_guardado == "tubo" and not self.es_futura else ""
        if self.es_futura:
            if datos.get("ingresa_agenda"):
                self.add_error("ingresa_agenda", "Desmarque esta opción: las fechas futuras se ingresan automáticamente en el Tubo.")
            canonicos["fecha_limite"] = fecha.isoformat()
            # Solicitud conserva avances en dependencia; nunca se pierde la acción.
            canonicos["dependencia"] = "\n".join(
                valor for valor in (datos.get("accion"), datos.get("dependencia")) if valor)
            self.destino = FormularioSolicitud(canonicos, usuario=self.funcionario)
        else:
            for campo in ("junta_vecinos", "dependencia"):
                if datos.get(campo):
                    self.add_error(campo, "Este dato requiere una fecha futura para conservarse en el Tubo.")
            self.destino = FormularioActividad(canonicos, self.files, funcionario=self.funcionario)
            self.destino.fields["foto"].required = False
        if not self.destino.is_valid():
            for campo, errores in self.destino.errors.items():
                self.add_error(campo if campo in self.fields else None, errores)
        return datos
