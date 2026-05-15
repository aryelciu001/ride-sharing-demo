.PHONY: up down logs demo simulate-driver order

up:
	docker compose up --build -d

down:
	docker compose down

logs:
	docker compose logs -f

demo:
	python3 demo.py

simulate-driver:
	python3 simulate-driver.py

order:
	python3 order.py
