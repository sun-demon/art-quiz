APP_NAME=art-quiz
CONTAINER_NAME=art-quiz
PORT=8082

build:
	docker build -t $(APP_NAME) .

run:
	docker run -d --name $(CONTAINER_NAME) -p $(PORT):5000 --restart unless-stopped $(APP_NAME)

stop:
	docker stop $(CONTAINER_NAME) || true
	docker rm $(CONTAINER_NAME) || true

restart: stop run

up:
	docker-compose up --build -d

down:
	docker-compose down

logs:
	docker logs -f $(CONTAINER_NAME)

dev:
	python app.py
