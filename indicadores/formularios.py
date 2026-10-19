from django import forms
from django.forms import BaseFormSet, formset_factory
from organizacion.models import Cargo
from .models import Periodo


class SeleccionPauta(forms.Form):
    cargo = forms.ModelChoiceField(queryset=Cargo.objects.filter(activo=True))
    periodo = forms.ModelChoiceField(queryset=Periodo.objects.filter(abierto=True))


class FilaMeta(forms.Form):
    meta = forms.IntegerField(required=False, min_value=1, widget=forms.HiddenInput)
    nombre = forms.CharField(max_length=60)
    objetivo = forms.IntegerField(min_value=1, max_value=2147483647)
    peso = forms.IntegerField(min_value=1, max_value=100)

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        if self.initial.get('meta') or (self.is_bound and self.data.get(self.add_prefix('meta'))):
            # readonly conserva el valor en POST; el servicio valida su identidad.
            self.fields['nombre'].widget.attrs['readonly'] = True


class GrupoMetas(BaseFormSet):
    def clean(self):
        if any(self.errors):
            return
        filas = [f.cleaned_data for f in self.forms if f.cleaned_data]
        nombres = [f['nombre'].casefold() for f in filas]
        if len(nombres) != len(set(nombres)):
            raise forms.ValidationError('Los nombres deben ser únicos sin distinguir mayúsculas.')
        if sum(f['peso'] for f in filas) != 100:
            raise forms.ValidationError('Los pesos deben sumar exactamente 100.')


FilasMetas = formset_factory(FilaMeta, formset=GrupoMetas, extra=1, max_num=100, validate_max=True)


class PeriodoFormulario(forms.ModelForm):
    class Meta:
        model = Periodo
        fields = ['nombre', 'fecha_inicio', 'fecha_fin', 'abierto']
        widgets = {campo: forms.DateInput(attrs={'type': 'date'})
                   for campo in ('fecha_inicio', 'fecha_fin')}
