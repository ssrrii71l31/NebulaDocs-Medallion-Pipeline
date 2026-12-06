#!/bin/bash

echo "Starting NebulaDocs Medallion Pipeline..."
uvicorn backend.main:app --reload --port 8000 &
BACKEND_PID=$!

sleep 2

cd frontend && npm run dev -- --host &
FRONTEND_PID=$!

sleep 2

open http://localhost:5174
echo "NebulaDocs is LIVE! Press Ctrl+C to stop both servers."

trap "kill $BACKEND_PID $FRONTEND_PID; exit" INT
wait