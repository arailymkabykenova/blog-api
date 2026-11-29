# Blog API

A blog backend built with Django and Django REST Framework.
Homeworks 1–4 for the course *Backend Framework. Django* (KBTU, Fall 2026).

- **HW1** — project structure, environment-based settings, custom user model, blog models.
- **HW2** — `seed` command and the admin panel (Django Unfold).
- **HW3** — ORM queries and the `queries` command.
- **HW4** — REST API: users and JWT, blog endpoints, Redis cache, Celery emails.

## Tech stack

- Python 3.13
- Django 6.1
- Django REST Framework + Simple JWT — the API and the tokens
- Redis — the cache and the queue for Celery
- Celery — background tasks (emails)
- python-decouple — environment variables
- SQLite (local) / PostgreSQL (production)
- ruff — linter

## Database schema (ERD)

![ERD](docs/erd.png)

## Project structure

```
blog-api/
├── apps/
│   ├── abstracts/          # shared API code: decorators and mixins
│   ├── auths/              # custom user model, register / login / me
│   └── blog/               # categories, tags, posts, comments
│       ├── constants.py    # page size, cache keys and cache time
│       ├── pagination.py   # 10 posts per page
│       ├── permissions.py  # who may change or delete a post
│       ├── serializer.py
│       ├── tasks.py        # Celery: email about a new comment
│       ├── urls.py
│       ├── utils.py        # unique slug for posts
│       └── views.py
├── settings/
│   ├── .env.example        # template for environment variables
│   ├── conf.py             # reads .env, DRF / JWT / cache / Celery settings
│   ├── base.py             # shared settings
│   ├── celery.py           # the Celery app
│   ├── env/
│   │   ├── local.py        # DEBUG=True, SQLite, emails in the terminal, SQL logging
│   │   └── prod.py         # DEBUG=False, PostgreSQL
│   ├── urls.py
│   ├── wsgi.py
│   └── asgi.py
├── requirements/
│   ├── base.txt            # shared dependencies
│   ├── dev.txt             # development only
│   └── prod.txt            # production only
├── docs/
│   ├── erd.png
│   ├── screenshots/
│   └── blog-api.postman_collection.json
├── logs/
└── manage.py
```

## Getting started

1. Clone the repository and create a virtual environment:
```bash
   git clone https://github.com/arailymkabykenova/blog-api.git
   cd blog-api
   python3 -m venv venv
   source venv/bin/activate
```

2. Install dependencies:
```bash
   pip install -r requirements/dev.txt
```

3. Create `settings/.env` from the template and set your own secret key:
```bash
   cp settings/.env.example settings/.env
```

4. Start Redis (see [Redis and Celery](#redis-and-celery)).

5. Apply migrations, fill the database and run the server:
```bash
   python manage.py migrate
   python manage.py seed
   python manage.py runserver
```

6. In a second terminal, start the Celery worker:
```bash
   celery -A settings worker --loglevel=info
```

Admin panel: http://127.0.0.1:8000/admin/ (create an admin with `python manage.py createsuperuser`).

## Environment variables

All variables use the `BLOG_` prefix.

| Variable | Description |
|---|---|
| `BLOG_SECRET_KEY` | Django secret key |
| `BLOG_ENV_ID` | `local` or `prod` — selects `settings/env/<value>.py` |
| `BLOG_REDIS_URL` | Redis address for the cache and Celery, e.g. `redis://localhost:6379/0` |

## Models

### `auths`
- **User** — logs in with email instead of username.
  The manager validates required fields, normalizes the email to lowercase
  and stores the password as a hash.

### `blog`
- **Category** — unique name and slug.
- **Tag** — unique name and slug.
- **Post** — author, title, unique slug, body, category, tags,
  status (`draft` / `published`), `created_at`, `updated_at`.
  - deleting the author deletes their posts (`CASCADE`);
  - deleting a category keeps the post and clears its category (`SET_NULL`);
  - a post can have many tags, a tag can belong to many posts (`ManyToMany`).
- **Comment** — belongs to a post and an author; deleted together with its post (`CASCADE`).

## Seeding

Fill the database with fake data:

    python manage.py seed

| Argument     | Default | Description                         |
|--------------|---------|-------------------------------------|
| `--users`    | 20      | Number of users to create           |
| `--posts`    | 100     | Number of posts to create           |
| `--comments` | 500     | Number of comments to create        |
| `--clear`    | off     | Delete existing data before seeding (superusers are kept) |

Example:

    python manage.py seed --clear --users 50 --posts 300 --comments 1500
      All data cleared
      Users 50 created.
      Tags 20 created.
      Categories 8 created.
      Posts 300 created.
      Comments 1500 created.
      Done in 0.47 seconds

All seeded users have the password `12345`.
Post slugs are made from the title and are unique: `my-post`, `my-post-2`, …
The API uses the same rule (`apps/blog/utils.py`).

## Admin

The admin uses Django Unfold.

### Post list with filters
![Post list](docs/screenshots/post-filters.png)

### Post edit page
![Post edit](docs/screenshots/post-edit.png)

### User list
![User list](docs/screenshots/user-list.png)

## Queries

The `queries` command runs the ORM queries from `apps/blog/queries.py`.
For each query it prints the number, the function name, how many SQL queries it made,
and the result (first 5 rows and the total number of rows).

```
python manage.py queries                    # run all queries
python manage.py queries --number 1         # run only query 1
python manage.py queries --number 1 --sql   # also print the SQL
```

Example:

```
#1 categories_by_name - 1 SQL query
SELECT "blog_category"."id", "blog_category"."name", "blog_category"."slug" FROM "blog_category" ORDER BY "blog_category"."name" ASC
 Career
 Databases
 DevOps
 Django
 Frontend
 (8 rows)
```

## API

All URLs have no `/` at the end. Endpoints that need a login expect the header
`Authorization: Bearer <access token>`.

| Method | URL | Who | What it does |
|---|---|---|---|
| `POST` | `/api/auths/v1/users/register` | everyone | Create a user |
| `POST` | `/api/auths/v1/users/login` | everyone | Email + password → user data, tokens in the headers |
| `POST` | `/api/auths/v1/token/refresh` | everyone | Refresh token in the body → new access token in the header |
| `GET` | `/api/auths/v1/users/me` | logged in | Your profile |
| `PATCH` | `/api/auths/v1/users/me` | logged in | Change `first_name` and `last_name` |
| `GET` | `/api/blog/v1/categories` | everyone | All categories, A → Z (cached) |
| `GET` | `/api/blog/v1/tags` | everyone | All tags, A → Z (cached) |
| `GET` | `/api/blog/v1/posts` | everyone | Published posts, newest first, 10 per page. `?page=2`, `?category=<slug>` |
| `POST` | `/api/blog/v1/posts` | logged in | Create a post. The author is the current user |
| `GET` | `/api/blog/v1/posts/<id>` | everyone | One post. A draft: only for its author |
| `PATCH` | `/api/blog/v1/posts/<id>` | the author | Change the post |
| `DELETE` | `/api/blog/v1/posts/<id>` | the author or staff | Delete the post |
| `GET` | `/api/blog/v1/posts/<id>/comments` | everyone | Comments of a published post, oldest first |
| `POST` | `/api/blog/v1/posts/<id>/comments` | logged in | Add a comment to a published post |

Status codes: `200` read or changed, `201` created, `204` deleted, `400` wrong data,
`401` no token or a bad token, `403` logged in but not allowed,
`404` not found (also another user's draft).

### How to get a token

1. `POST /api/auths/v1/users/login` with `{"email": "...", "password": "..."}`.
   Seeded users have the password `12345`.
2. The tokens are in the **response headers**: `X-Access-Token` and `X-Refresh-Token`.
   The body has only the user's data.
3. Send the access token in every request: `Authorization: Bearer <access token>`.
4. The access token lives 15 minutes, the refresh token 1 day.
   Get a new access token from `POST /api/auths/v1/token/refresh`
   with `{"refresh": "<refresh token>"}`: it comes in the `X-Access-Token` header.

### Postman

The collection with all endpoints is in `docs/blog-api.postman_collection.json`
(Postman → **Import**).

- **Login** saves the tokens from the response headers into the variables `accessToken` and `refreshToken`.
- The other requests send `Bearer {{accessToken}}`.
- **Post: create** saves the id of the new post into `postId`.

## Redis and Celery

**Redis** is the cache for categories and tags and the queue (broker) for Celery.
**Celery** sends an email to the author of a post when someone comments on it
(not for a comment on your own post).
Emails are only printed to the terminal of the worker (the console email backend in `local.py`).

1. Start Redis:
```bash
   docker run -d --name blog-redis -p 6379:6379 redis:7     # Docker (first time)
   docker start blog-redis                                  # Docker (next times)
   brew install redis && brew services start redis          # macOS without Docker
```
   Check: `redis-cli ping` → `PONG` (Docker: `docker exec -it blog-redis redis-cli ping`).

2. Add `BLOG_REDIS_URL=redis://localhost:6379/0` to `settings/.env`.

3. Start the server and, in a second terminal, the worker:
```bash
   python manage.py runserver
   celery -A settings worker --loglevel=info                # Windows: add --pool=solo
```
   At the start the worker shows the task `apps.blog.tasks.send_new_comment_email` in the `[tasks]` list.
   After a change in `tasks.py`, restart the worker.

### Check the cache

- The first `GET /api/blog/v1/categories` makes 1 SQL query, the next one makes 0 (see the SQL log in the `runserver` terminal).
- `redis-cli KEYS "*"` → `:1:categories`, `:1:tags`.
- `redis-cli TTL ":1:categories"` → seconds left (the cache lives 10 minutes).
- A new category from the admin appears in the API after 10 minutes.
  To see it at once, delete the key: `redis-cli DEL ":1:categories"`.

## AI usage

- **HW1–HW3:** AI (Claude) explained Django and ORM theory and reviewed my code.
  I wrote the code myself.
- **HW4:** AI (Claude) explained DRF, JWT, Redis and Celery, gave a step-by-step plan
  with example code, helped me debug (for example, a typo in `has_object_permission`)
  and checked the endpoints. I write a code and tested every part myself in Postmon.