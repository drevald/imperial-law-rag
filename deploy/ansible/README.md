# Ansible: Ollama и Qdrant

```bash
pipx install ansible
ansible-galaxy collection install community.docker
cp inventory.example.ini inventory.ini
# поправить ansible_host
```

Проверка без изменений:

```bash
ansible-playbook -i inventory.ini qdrant.yml --check
ansible-playbook -i inventory.ini ollama.yml --check
```

Установка:

```bash
ansible-playbook -i inventory.ini qdrant.yml
ansible-playbook -i inventory.ini ollama.yml
```

Проверка:

```bash
curl -s http://127.0.0.1:6333/collections
runuser -u ollama -- ollama ps
```

Модели Ollama лежат в `/usr/share/ollama/.ollama/models`. Если нужно
использовать модели из `denis`, добавь в override:

```ini
Environment="OLLAMA_MODELS=/home/denis/.ollama/models"
```

и дай пользователю `ollama` доступ к каталогу.
