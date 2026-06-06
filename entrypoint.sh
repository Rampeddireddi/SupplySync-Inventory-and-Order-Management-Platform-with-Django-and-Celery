#!/bin/bash
set -e

echo "=== SupplySync Startup ==="
echo "Waiting for database..."

echo "Making migrations..."
python manage.py makemigrations --settings=supplysync.settings.development

echo "Running migrations..."
python manage.py migrate --settings=supplysync.settings.development

echo "Creating default admin user..."
python manage.py shell --settings=supplysync.settings.development << 'EOF'
from apps.accounts.models import User
if not User.objects.filter(email='admin@supplysync.com').exists():
    User.objects.create_superuser(
        email='admin@supplysync.com',
        username='admin',
        password='Admin@1234',
        full_name='System Admin',
        role='ADMIN'
    )
    print("Admin user created: admin@supplysync.com / Admin@1234")
else:
    print("Admin user already exists.")
EOF

echo "Starting Django development server..."
exec python manage.py runserver 0.0.0.0:8000 --settings=supplysync.settings.development
