#!/usr/bin/env bash
set -o errexit
pip install -r requirements.txt
python manage.py collectstatic --noinput
# FIRST DEPLOY ONLY: migrations are not pre-generated in this package. Generate them locally, commit them,
# then set AUTO_MAKEMIGRATIONS=false. (See docs/DEPLOY_RENDER.md.)
if [ "${AUTO_MAKEMIGRATIONS:-true}" = "true" ]; then
  python manage.py makemigrations --noinput
fi
python manage.py migrate --noinput
python manage.py apply_rls
python manage.py seed_owner
