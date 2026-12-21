#!/bin/bash
echo "Inazima mifumo ya zamani..."
sudo fuser -k 8000/tcp 2>/dev/null
pkill -f simulate_sensors 2>/dev/null
pkill -f celery 2>/dev/null
sleep 2

echo "Inaanzisha Redis..."
sudo systemctl start redis

echo "Inaanzisha Django..."
cd /home/stain/mining_safety
source venv/bin/activate
daphne -p 8000 mining_safety.asgi:application &

echo "Inaanzisha Simulator..."
sleep 3
python manage.py simulate_sensors &

echo "Mfumo unaendelea! Nenda: http://127.0.0.1:8000"
wait
