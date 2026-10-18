"""
Crea una base de demostración con usuarios de cada rol para recorrer las pantallas de la agenda.

  * 6 delegaciones, 9 cargos y el período trimestral vigente (abierto).
  * Pauta de cada cargo en cada delegación (6 ítems con ponderadores que suman 100).
  * 1 Administrador, 1 Coordinador, 1 Delegado por delegación y 6 Funcionarios
    por cargo en cada delegación (datos ficticios, correos @sgr.demo).
  * Actividades de ejemplo con evidencias aprobadas, pendientes y rechazadas.

Todas las cuentas usan la misma contraseña de demostración (se imprime al final).
No es para producción. Se niega a correr sobre la base canónica del equipo.

Uso:  python manage.py crear_usuarios_demo [--limpiar]
"""
import random
import re
import struct
import unicodedata
import zlib
from datetime import date, timedelta

from django.conf import settings
from django.contrib.auth import get_user_model
from django.contrib.auth.hashers import make_password
from django.utils import timezone
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction

from cuentas.validadores import Rol
from indicadores.models import Item, MetaItem, Periodo
from organizacion.models import Cargo, Delegacion
from actividades.models import Actividad, Evidencia, Validacion
from agenda.avisos import avisar
from agenda.models import Aviso, ConfirmacionMetas, DatosActividad

CLAVE_DEMO = "SgrDemo-2026"
DOMINIO = "sgr.demo"

DELEGACIONES = ["Avenida del Mar", "Centro", "La Antena", "Las Compañías", "La Pampa", "Rural"]
JEFES = ["Carlos Reyes", "Lucía Vega", "Diego Herrera", "Patricia Núñez", "Roberto Silva", "Sandra Castro"]

# [peso, meta individual] por ítem; el objetivo del cargo es meta × 6.
ITEMS = [
    "Atención de usuario teléfono y presencial", "Visitas a reuniones con organizaciones",
    "Conformación de directivas definitiva", "Gestión de talleres y actividades",
    "Emergencia", "Soluciones al ingreso al tubo",
]
PAUTAS = {
    "Rural": [[15, 30], [30, 14], [10, 4], [20, 8], [15, 4], [10, 8]],
    "T OC": [[30, 50], [10, 8], [5, 2], [10, 4], [5, 2], [40, 20]],
    "G. Social": [[20, 36], [15, 10], [10, 4], [35, 12], [15, 5], [5, 6]],
    "AP ADM.": [[35, 60], [5, 4], [5, 2], [10, 6], [5, 2], [40, 25]],
    "Sup Diseño": [[10, 20], [25, 12], [30, 8], [15, 6], [10, 3], [10, 8]],
    "Coor Diseño": [[10, 20], [20, 10], [35, 10], [20, 8], [5, 2], [10, 8]],
    "Proy Com": [[10, 24], [20, 10], [15, 5], [40, 10], [5, 2], [10, 6]],
    "Plan y Con": [[20, 40], [35, 14], [10, 4], [15, 6], [10, 3], [10, 10]],
    "Gestor y Seguridad": [[20, 36], [15, 10], [5, 2], [10, 6], [35, 5], [15, 10]],
}
NOMBRES = ["Mario", "Rosa", "Felipe", "Valentina", "Camila", "Matías", "Daniela", "Héctor", "Javier", "Patricio",
           "Carolina", "Andrés", "Francisca", "Sebastián", "Paula", "Rodrigo", "Marcela", "Cristián", "Ignacio", "Constanza"]
APELLIDOS = ["Soto", "Campos", "Díaz", "Muñoz", "Rojas", "Olivares", "Araya", "Pizarro", "Cortés", "Tapia", "Vera",
             "Salinas", "Godoy", "Carvajal", "Rivera", "Núñez", "Aguirre", "Pinto", "Herrera", "Flores"]
TITULOS = ["Atención en terreno", "Reunión con junta de vecinos", "Gestión de solicitud ciudadana",
           "Coordinación con unidad municipal", "Levantamiento de necesidades", "Apoyo a organización comunitaria"]


def _png_demo():
    """PNG de 16x16 (gris) construido a mano: no requiere Pillow para crearlo."""
    def trozo(tipo, datos):
        cuerpo = tipo + datos
        return struct.pack(">I", len(datos)) + cuerpo + struct.pack(">I", zlib.crc32(cuerpo) & 0xFFFFFFFF)

    filas = b"".join(b"\x00" + b"\xb0\xb4\xbb" * 16 for _ in range(16))
    return (b"\x89PNG\r\n\x1a\n" + trozo(b"IHDR", struct.pack(">IIBBBBB", 16, 16, 8, 2, 0, 0, 0))
            + trozo(b"IDAT", zlib.compress(filas)) + trozo(b"IEND", b""))


def _slug(texto):
    texto = unicodedata.normalize("NFKD", texto).encode("ascii", "ignore").decode()
    return re.sub(r"[^a-z0-9]+", ".", texto.lower()).strip(".")


class Command(BaseCommand):
    help = "Crea usuarios de demostración de cada rol, con delegaciones, cargos, pautas y actividades de ejemplo."

    def add_arguments(self, parser):
        parser.add_argument("--limpiar", action="store_true", help="Borra antes los datos de demostración.")
        parser.add_argument("--forzar", action="store_true", help="Permite correr sobre la base canónica (no recomendado).")

    def _base_protegida(self):
        nombre = str(settings.DATABASES["default"]["NAME"])
        return nombre.endswith("db_equipo_demo.sqlite3")

    def _limpiar(self):
        Aviso.objects.all().delete()
        Validacion.objects.all().delete()
        Evidencia.objects.all().delete()
        DatosActividad.objects.all().delete()
        Actividad.objects.all().delete()
        ConfirmacionMetas.objects.all().delete()
        MetaItem.objects.filter(item__delegacion__nombre__in=DELEGACIONES).delete()
        Item.objects.filter(delegacion__nombre__in=DELEGACIONES).delete()
        User = get_user_model()
        for u in User.objects.filter(email__endswith=f"@{DOMINIO}"):
            u.delete()
        self.stdout.write("Datos de demostración anteriores eliminados.")

    @transaction.atomic
    def handle(self, *args, **opciones):
        if self._base_protegida() and not opciones["forzar"]:
            raise CommandError(
                "Esta es la base canónica del equipo (db_equipo_demo.sqlite3). Use una base propia: "
                "defina DJANGO_DB_NAME con otro nombre, o repita con --forzar si sabe lo que hace."
            )
        User = get_user_model()
        if opciones["limpiar"]:
            self._limpiar()
        elif User.objects.filter(email=f"administrador@{DOMINIO}").exists():
            self.stdout.write(self.style.WARNING("Ya hay datos de demostración. Use --limpiar para reiniciarlos."))
            return

        rng = random.Random(2026)
        hoy = date.today()
        clave_hash = make_password(CLAVE_DEMO)

        # ---- catálogos
        delegaciones = {n: Delegacion.objects.get_or_create(nombre=n)[0] for n in DELEGACIONES}
        cargos = {n: Cargo.objects.get_or_create(nombre=n)[0] for n in PAUTAS}

        # ---- período abierto: el trimestre que contiene hoy
        periodo = Periodo.objects.filter(abierto=True).first()
        if periodo is None:
            trimestre = (hoy.month - 1) // 3
            inicio = date(hoy.year, trimestre * 3 + 1, 1)
            fin_mes = trimestre * 3 + 3
            fin = (date(hoy.year + 1, 1, 1) if fin_mes == 12 else date(hoy.year, fin_mes + 1, 1)) - timedelta(days=1)
            periodo = Periodo(nombre=f"Q{trimestre + 1} {hoy.year}", fecha_inicio=inicio, fecha_fin=fin, abierto=True)
            periodo.full_clean()
            periodo.save()

        def crear(email, nombre, rol, delegacion=None, cargo=None, tecnico=False):
            partes = nombre.split()
            u = User(email=email, first_name=partes[0], last_name=" ".join(partes[1:]), rol=rol,
                     delegacion=delegacion, cargo=cargo, password=clave_hash,
                     is_staff=tecnico, is_superuser=tecnico)
            u.save()
            return u

        # ---- cuentas de gestión
        credenciales = []
        admin = crear(f"administrador@{DOMINIO}", "Pedro González", Rol.ADMINISTRADOR, tecnico=True)
        coord = crear(f"coordinador@{DOMINIO}", "Ana Morales", Rol.COORDINADOR)
        credenciales += [(Rol.ADMINISTRADOR, "—", admin.email), (Rol.COORDINADOR, "—", coord.email)]
        delegados = {}
        for nombre, jefe in zip(DELEGACIONES, JEFES):
            d = crear(f"delegado.{_slug(nombre)}@{DOMINIO}", jefe, Rol.DELEGADO, delegaciones[nombre])
            delegados[nombre] = d
            credenciales.append((Rol.DELEGADO, nombre, d.email))

        # ---- pautas, ítems y funcionarios
        funcionarios, usados, n = [], set(), 0
        metas_por_cargo = {}
        for nombre_del, delegacion in delegaciones.items():
            for nombre_cargo, filas in PAUTAS.items():
                for nombre_item, (peso, meta) in zip(ITEMS, filas):
                    item = Item.objects.create(nombre=nombre_item, cargo=cargos[nombre_cargo], delegacion=delegacion)
                    MetaItem.objects.create(item=item, periodo=periodo, objetivo=meta * 6, peso=peso)
                    metas_por_cargo.setdefault((nombre_del, nombre_cargo), []).append((item, meta))
                for k in range(6):
                    n += 1
                    while True:
                        nombre = f"{NOMBRES[rng.randrange(20)]} {APELLIDOS[rng.randrange(20)]} {APELLIDOS[rng.randrange(20)]}"
                        if nombre not in usados:
                            usados.add(nombre)
                            break
                    if k == 0 and nombre_cargo == "Rural":
                        correo = f"funcionario.{_slug(nombre_del)}@{DOMINIO}"  # acceso fácil de recordar
                        credenciales.append((Rol.FUNCIONARIO, f"{nombre_del} · {nombre_cargo}", correo))
                    else:
                        correo = f"{_slug(nombre)}.{n:03d}@{DOMINIO}"
                    funcionarios.append(crear(correo, nombre, Rol.FUNCIONARIO, delegacion, cargos[nombre_cargo]))

        # ---- actividades de ejemplo (con los modelos del equipo; sin validar una por una, solo para la demo)
        destino = settings.MEDIA_ROOT / "evidencias"
        destino.mkdir(parents=True, exist_ok=True)
        (destino / "demo_evidencia.png").write_bytes(_png_demo())

        dias = max(1, (min(hoy, periodo.fecha_fin) - periodo.fecha_inicio).days)
        filas, tipos, asignadas = [], [], []
        for u in funcionarios:
            tasa = rng.choice([0.25, 0.4, 0.55, 0.7, 0.85, 0.95, 1.0])
            items = metas_por_cargo[(u.delegacion.nombre, u.cargo.nombre)]

            def nueva(tipo, item, tubo=False):
                filas.append(Actividad(
                    funcionario=u, item=item, fecha=periodo.fecha_inicio + timedelta(days=rng.randrange(dias + 1)),
                    descripcion=f"{rng.choice(TITULOS)} #{len(filas) + 1}", accion="Acción registrada en terreno",
                    contacto="Contacto demo", telefono="+56912345678", ingresa_agenda=tubo,
                    codigo=f"ACT-{periodo.fecha_inicio.year}-{len(filas) + 1:06d}",
                ))
                tipos.append(tipo)

            for item, meta in items:
                for _ in range(max(0, round(meta * tasa))):
                    nueva("aprobada", item, tubo=rng.random() < 0.3)
            for _ in range(rng.randrange(0, 3)):
                nueva("sin_evidencia", rng.choice(items)[0], tubo=rng.random() < 0.4)
            if rng.random() < 0.3:
                nueva("pendiente", rng.choice(items)[0], tubo=rng.random() < 0.4)
            if rng.random() < 0.12:
                nueva("rechazada", rng.choice(items)[0])
        Actividad.objects.bulk_create(filas, batch_size=500)
        ids = dict(Actividad.objects.values_list("codigo", "pk"))

        ahora = timezone.now()
        evidencias = []
        for a, tipo in zip(filas, tipos):
            if tipo == "sin_evidencia":
                if rng.random() < 0.35:  # «Por hacer»: la asignó el Delegado y aún no se comienza
                    asignadas.append(DatosActividad(
                        actividad_id=ids[a.codigo], creada_por=delegados[a.funcionario.delegacion.nombre], iniciada=False))
                continue
            delegado = delegados[a.funcionario.delegacion.nombre]
            evidencias.append(Evidencia(
                actividad_id=ids[a.codigo], archivo="evidencias/demo_evidencia.png",
                estado={"aprobada": "aprobada", "pendiente": "pendiente", "rechazada": "rechazada"}[tipo],
                observacion="Foto borrosa: vuelve a subirla" if tipo == "rechazada" else "",
                validador_id=None if tipo == "pendiente" else delegado.pk,
                validada_en=ahora if tipo == "aprobada" else None,
            ))
        Evidencia.objects.bulk_create(evidencias, batch_size=500)
        DatosActividad.objects.bulk_create(asignadas, batch_size=500)

        id_evidencia = {a_id: pk for a_id, pk in Evidencia.objects.values_list("actividad_id", "pk")}
        validaciones = []
        for a, tipo in zip(filas, tipos):
            if tipo in ("aprobada", "rechazada"):
                ev_pk = id_evidencia[ids[a.codigo]]
                validaciones.append(Validacion(
                    evidencia_id=ev_pk, verificador_id=delegados[a.funcionario.delegacion.nombre].pk,
                    resultado=tipo, observacion="Foto borrosa: vuelve a subirla" if tipo == "rechazada" else "",
                ))
        Validacion.objects.bulk_create(validaciones, batch_size=500)

        for nombre_del, d in delegados.items():
            pendientes = sum(
                1 for a, tipo in zip(filas, tipos) if tipo == "pendiente" and a.funcionario.delegacion.nombre == nombre_del
            )
            if pendientes:
                avisar([d], f"Hay {pendientes} evidencia(s) esperando tu validación", Aviso.Tipo.ADVERTENCIA)

        self.stdout.write(self.style.SUCCESS(
            f"Listo: {len(delegaciones)} delegaciones, {len(cargos)} cargos, {len(funcionarios)} funcionarios y "
            f"{len(filas)} actividades. Período abierto: {periodo.nombre}."
        ))
        self.stdout.write(f"\nCONTRASEÑA DE TODAS LAS CUENTAS: {CLAVE_DEMO}\n")
        self.stdout.write(f"{'Rol':<14}{'Delegación / cargo':<32}Correo")
        for rol, donde, correo in credenciales:
            self.stdout.write(f"{rol:<14}{donde:<32}{correo}")
        self.stdout.write("\nEl resto de los funcionarios usa correos <nombre>.<apellidos>.<n>@sgr.demo (ver /admin/ o Usuarios).")
