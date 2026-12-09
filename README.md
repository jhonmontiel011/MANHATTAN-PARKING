# MANHATTAN PARKING — sistema de parqueadero (Django + MySQL)

Aplicación Django para administrar clientes, vehículos, espacios, tarifas y reservas. Incluye un área privada para clientes y un panel de gestión para el propietario.

## Requisitos

- Python 3.11 o superior.
- MySQL 8 / MariaDB compatible (XAMPP sirve para desarrollo local).
- Las dependencias de `requirements.txt`.

## Instalación en Windows con XAMPP

1. Inicia MySQL desde el panel de XAMPP.
2. En phpMyAdmin crea una base de datos llamada `parqueadero_db` con cotejamiento `utf8mb4_unicode_ci`.
3. Copia `.env.example` y nombra la copia `.env`.
4. Edita `.env` con el nombre de usuario y contraseña de MySQL creados para el proyecto. No subas `.env` a GitHub.
5. Abre una terminal en la carpeta que contiene `manage.py` y crea el entorno virtual:

   ```powershell
   python -m venv venv
   venv\Scripts\Activate.ps1
   ```

6. Instala dependencias:

   ```powershell
   python -m pip install --upgrade pip
   pip install -r requirements.txt
   ```

7. Revisa la configuración y crea las tablas:

   ```powershell
   python manage.py check
   python manage.py makemigrations parqueadero
   python manage.py migrate
   ```

8. Carga espacios y tarifas iniciales y crea una cuenta de propietario:

   ```powershell
   python manage.py seed
   ```

   Si la cuenta de propietario todavía no existe, el comando genera una contraseña temporal aleatoria y la muestra una sola vez en la terminal. Guárdala y cámbiala después del primer ingreso. El propietario es usuario `is_staff`, no superusuario.

9. Ejecuta el servidor:

   ```powershell
   python manage.py runserver
   ```

10. Abre `http://127.0.0.1:8000/`.

## Roles

- **Propietario:** usuario marcado como `is_staff`; puede entrar a `/dashboard/` y administrar clientes, vehículos, reservas, espacios y tarifas.
- **Cliente:** cuenta creada desde el formulario público; puede administrar sus propios vehículos y reservas.
- **Superusuario técnico:** se crea por separado con `python manage.py createsuperuser` si se necesita utilizar el sitio interno `/admin/`. No compartas esta cuenta con el propietario del negocio.

## Funciones del panel del propietario

- Resumen con clientes, vehículos, reservas, espacios, ocupación e ingresos de pagos confirmados hoy.
- Búsqueda de clientes y vehículos.
- Consulta y cambio de estado de reservas, con confirmación de pago y fecha de registro.
- Creación y actualización de espacios y sus estados.
- Creación y actualización de tarifas.

## Seguridad y publicación

- Mantén `DEBUG=False` en producción y configura `SECRET_KEY`, `ALLOWED_HOSTS` y `CSRF_TRUSTED_ORIGINS` en variables de entorno.
- Publica el sitio detrás de HTTPS. Las cookies seguras y la redirección HTTPS se activan cuando `DEBUG=False`.
- No expongas el puerto MySQL a internet. La aplicación Django debe ser el único componente web que accede a la base de datos.
- Usa un usuario MySQL exclusivo para esta aplicación, con permisos solo sobre `parqueadero_db`; no uses `root` en producción.
- Configura copias de seguridad automáticas y prueba la restauración.
- Cambia las contraseñas temporales y no guardes credenciales en el repositorio.

## Publicar en Render

El archivo `render.yaml` define el servicio web y las variables de entorno; el `Dockerfile` instala las dependencias de MySQL, recopila los archivos estáticos y ejecuta Gunicorn. Conecta el repositorio de GitHub a Render como Blueprint y selecciona este archivo.

Completa en Render las variables solicitadas:

- `ALLOWED_HOSTS`: el dominio asignado por Render, sin `https://`.
- `CSRF_TRUSTED_ORIGINS`: el dominio completo, por ejemplo `https://mi-servicio.onrender.com`.
- `DB_NAME`, `DB_USER`, `DB_PASSWORD`, `DB_HOST` y `DB_PORT`: los datos de tu proveedor externo de MySQL.

Render no se conecta al MySQL de XAMPP en tu computador. La base de datos debe aceptar conexiones desde el servicio de Render. La aplicación aplica las migraciones al iniciar; asegúrate de configurar primero las variables `DB_*`. Si vas a trasladar registros desde tu base local, exporta e importa esos datos por separado: desplegar el sitio no copia la base de datos. Para una base vacía, ejecuta `python manage.py seed` una sola vez desde una consola conectada a esa base; crea los espacios, tarifas y la cuenta inicial del propietario, y muestra su contraseña temporal.

El archivo `.dockerignore` excluye `.env`, `venv` y otros archivos locales de la imagen. Nunca subas secretos ni credenciales al repositorio.

## Nota sobre disponibilidad

El estado de los espacios (disponible, ocupado, reservado o fuera de servicio) es administrado por el propietario. La creación de una reserva valida que no exista otra reserva que se cruce en el mismo espacio y horario. La operación de reserva se ejecuta dentro de una transacción.
