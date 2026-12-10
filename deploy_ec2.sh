#!/usr/bin/env bash
# ==============================================================================
# Script de actualización y verificación para instancia Linux Amazon EC2 (AWS)
# Uso en EC2: bash deploy_ec2.sh
# ==============================================================================
set -e

echo "=== [1/6] Actualizando código fuente desde GitHub ==="
git pull origin main

echo "=== [2/6] Activando entorno virtual ==="
if [ -d "entorno" ]; then
    source entorno/bin/activate
elif [ -d "venv" ]; then
    source venv/bin/activate
else
    python3 -m venv entorno
    source entorno/bin/activate
fi

echo "=== [3/6] Instalando dependencias requeridas ==="
pip install --upgrade pip
pip install -r requirements.txt

echo "=== [4/6] Aplicando migraciones y recolectando estáticos ==="
python manage.py migrate --noinput
python manage.py collectstatic --noinput

echo "=== [5/6] Asegurando roles y usuarios de demostración ==="
python manage.py crear_roles
python manage.py crear_usuarios_demo

echo "=== [6/6] Verificando integridad de la aplicación ==="
python manage.py check

echo "Despliegue preparado con éxito."
echo "Para iniciar el servidor accesible remotamente ejecuta:"
echo "  python manage.py runserver 0.0.0.0:8000"
