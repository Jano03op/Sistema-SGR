from django import forms
from django.db.models import Q

from .models import CategoriaOrganizacion, Delegacion, OrganizacionComunitaria, PersonaDirectiva


class OrganizacionComunitariaForm(forms.ModelForm):
    class Meta:
        model = OrganizacionComunitaria
        fields = ('nombre', 'delegacion', 'categoria', 'domicilio_legal', 'socios_activos', 'socios_detalle',
                  'fecha_constitucion', 'numero_registro_pj', 'fecha_inscripcion', 'registro_directorio')
        widgets = {
            'fecha_constitucion': forms.DateInput(format='%Y-%m-%d', attrs={'type': 'date'}),
            'fecha_inscripcion': forms.DateInput(format='%Y-%m-%d', attrs={'type': 'date'}),
        }

    def __init__(self, *args, actor, **kwargs):
        super().__init__(*args, **kwargs)
        categorias = CategoriaOrganizacion.objects.filter(activa=True)
        if self.instance.pk and self.instance.categoria_id:
            categorias = CategoriaOrganizacion.objects.filter(
                Q(activa=True) | Q(pk=self.instance.categoria_id))
        self.fields['categoria'].queryset = categorias
        # Obligatoria solo para altas nuevas (S3): editar un registro antiguo sin
        # categoría debe seguir siendo posible.
        self.fields['categoria'].required = self.instance.pk is None
        if actor.rol in ('Delegado', 'Funcionario'):
            self.fields.pop('delegacion')
        else:
            self.fields['delegacion'].queryset = Delegacion.objects.filter(activa=True)

    def _post_clean(self):
        # Si el nombre ya falló (duplicado o vacío) no se revalida el modelo: la
        # instancia quedaría sin nombre y `clean_fields` agregaría un segundo
        # mensaje de "obligatorio" que confunde al usuario.
        if 'nombre' in self._errors:
            return
        super()._post_clean()

    def clean_nombre(self):
        nombre = self.cleaned_data['nombre']
        candidato = OrganizacionComunitaria(nombre=nombre)
        candidato.clean_fields(exclude=['delegacion'])
        if OrganizacionComunitaria.objects.filter(clave_nombre=candidato.clave_nombre).exclude(pk=self.instance.pk).exists():
            raise forms.ValidationError('Ya existe una organización con ese nombre.')
        return nombre


class PersonaDirectivaForm(forms.ModelForm):
    class Meta:
        model = PersonaDirectiva
        fields = ('cargo', 'nombre', 'telefono', 'email')
