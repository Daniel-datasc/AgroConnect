#!/usr/bin/env bash
# Script de construcción para Render.
set -o errexit

pip install -r requirements.txt
python manage.py collectstatic --no-input
python manage.py migrate --no-input

if [ -n "${DEMO_PASSWORD:-}" ]; then
  python manage.py seed_demo
fi
