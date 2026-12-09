#!/usr/bin/env bash
set -o errexit
pip install -r requirements.txt
python manage.py collectstatic --noinput
# Migrations are committed in each app. Only generate them if you changed a model (then commit them).
if [ "${AUTO_MAKEMIGRATIONS:-false}" = "true" ]; then
  python manage.py makemigrations --noinput
fi
python manage.py migrate --noinput
python manage.py apply_rls
python manage.py seed_owner     # GM/Owner from OWNER_* env vars (forced password change at first login)
python manage.py seed_school    # the single school (name from SCHOOL_NAME); idempotent
