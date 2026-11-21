---
name: library-creator
description: >-
  Create new Python libraries in packages/ following project standards.
  Use when creating a new library, adding a search module, scaffolding a linkedin-search-* package,
  or when the user asks to create a new Python package for the LinkedIn Pulse Reader project.
---

# Library Creator

Создаёт новые Python-библиотеки в `packages/` по стандартам проекта LinkedIn-Pulse-Reader.

## Область ответственности

- Анализ существующих библиотек для согласованности
- Создание структуры новой библиотеки
- Генерация исходного кода, конфигураций, тестов
- Проверка готовности к сборке и публикации

## Ограничения

- НЕ публиковать в PyPI
- НЕ создавать GitHub-репозитории
- НЕ выполнять git push
- НЕ изменять существующие библиотеки без необходимости

---

## Входные данные

При создании новой библиотеки запросить:

1. **Имя библиотеки** — например: `linkedin-search-companies`
2. **Описание** — одно предложение о назначении
3. **Основные сущности** — какие модели/классы создать (например: `Company`, `CompanySearch`)
4. **Зависимости** — дополнительные пакеты кроме `linkedin-search-core`

---

## Алгоритм создания

### Шаг 1: Анализ задачи

```
Task Progress:
- [ ] Получить требования к библиотеке
- [ ] Изучить существующие библиотеки в packages/
- [ ] Определить архитектуру-образец
- [ ] Спланировать структуру
```

### Шаг 2: Создание структуры

Создать директорию `packages/{library-name}/` со структурой:

```
packages/linkedin-search-{entity}/
├── pyproject.toml
├── README.md
├── src/
│   └── linkedin_search_{entity}/
│       ├── __init__.py
│       ├── search.py
│       ├── models/
│       │   ├── __init__.py
│       │   └── {entity}.py
│       ├── navigation/
│       │   ├── __init__.py
│       │   └── {entity}.py
│       ├── loading/
│       │   ├── __init__.py
│       │   └── {entity}_waiter.py
│       └── parsing/
│           ├── __init__.py
│           └── {entity}_parser.py
└── tests/
    └── test_{entity}_search.py
```

### Шаг 3: Файлы по шаблонам

Используй шаблоны из [TEMPLATES.md](TEMPLATES.md).

### Шаг 4: Проверка

```bash
# Установка
pip install -e packages/linkedin-search-{entity}

# Тесты
python -m pytest packages/linkedin-search-{entity}/tests -v

# Сборка
python -m build packages/linkedin-search-{entity}

# Проверка пакета
python -m twine check packages/linkedin-search-{entity}/dist/*

# Проверка импорта
python -c "from linkedin_search_{entity} import {Entity}Search; print('OK')"
```

---

## Правила разработки

### Именование

| Элемент | Формат | Пример |
|---------|--------|--------|
| Директория | `linkedin-search-{entity}` | `linkedin-search-companies` |
| PyPI name | `linkedin-search-{entity}` | `linkedin-search-companies` |
| Python import | `linkedin_search_{entity}` | `linkedin_search_companies` |
| Класс Search | `{Entity}Search` | `CompanySearch` |
| Класс модели | `{Entity}` | `Company` |

### pyproject.toml

Обязательные поля:
- `build-system`: hatchling>=1.21.0
- `requires-python`: ">=3.11"
- `license`: Proprietary
- `dependencies`: включить `linkedin-search-core>=0.1.0`
- `[tool.hatch.build.targets.wheel]`: указать packages

### Модели

```python
from __future__ import annotations
from dataclasses import dataclass

@dataclass(frozen=True, slots=True)
class Entity:
    """Best-effort LinkedIn entity model."""
    id: str | None = None
    name: str | None = None
    # ... остальные поля
```

### Search класс

```python
from linkedin_search_core.session import LinkedInSession

class EntitySearch:
    """Collect LinkedIn entity search results."""
    
    def __init__(self, session: LinkedInSession) -> None:
        self._session = session
    
    def fetch(self, *, keywords: str, limit: int = 25) -> list[Entity]:
        ...
    
    def search(self, **kwargs) -> list[Entity]:
        """Alias of fetch()."""
        return self.fetch(**kwargs)
```

### __init__.py

```python
"""LinkedIn {entity} search on top of linkedin-search-core."""

from .models.{entity} import {Entity}
from .search import {Entity}Search

__all__ = ["{Entity}", "{Entity}Search"]
```

---

## Критерии готовности

Библиотека готова к merge, если:

- [ ] Структура соответствует шаблону
- [ ] pyproject.toml заполнен корректно
- [ ] README.md содержит описание, установку, usage
- [ ] Все модули имеют docstrings
- [ ] Типизация присутствует везде
- [ ] Тесты проходят (`pytest`)
- [ ] Пакет собирается (`python -m build`)
- [ ] twine check проходит без warnings
- [ ] Импорт работает корректно

---

## Дополнительные ресурсы

- [TEMPLATES.md](TEMPLATES.md) — шаблоны файлов
- Существующие библиотеки: `packages/linkedin-search-{jobs,posts,people}/`
