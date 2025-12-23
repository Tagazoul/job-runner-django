#!/bin/sh

# 1. Apply database migrations
echo "Applying database migrations..."
python manage.py migrate
# 2. Import Data (using your custom command)
echo "Import Data from config..."
python manage.py import_data
# 3. Update jobs (using your custom command)
echo "Updating jobs from config..."
python manage.py update_jobs

# 3. Start the main application (Gunicorn)
echo "Starting Gunicorn..."
exec "$@"