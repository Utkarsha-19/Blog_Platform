# InkSpace — Blog Platform

A ready-to-run Flask + SQLite full-stack blogging application.

## Features
- Register/login/logout with securely hashed passwords
- Create, edit and delete your own blog posts
- Browse and search posts
- Read posts and add comments (signed-in users)
- Responsive professional interface
- SQLite database created automatically
- JSON REST API: `GET/POST /api/posts`, `GET/POST /api/posts/<id>/comments`

## Run in VS Code (Windows PowerShell)
1. Extract the ZIP and open the `BlogPlatform` folder in VS Code.
2. Open Terminal → New Terminal.
3. Create a virtual environment:
   ```powershell
   py -m venv venv
   ```
4. Activate it:
   ```powershell
   Set-ExecutionPolicy -Scope Process -ExecutionPolicy RemoteSigned
   .\venv\Scripts\Activate.ps1
   ```
5. Install Flask:
   ```powershell
   pip install -r requirements.txt
   ```
6. Start the app:
   ```powershell
   python app.py
   ```
7. Open `http://127.0.0.1:5000` in your browser.

The `blog.db` database is created automatically on first run. Register an account, publish a post, and add comments.

## API quick test
- `GET http://127.0.0.1:5000/api/posts`
- `GET http://127.0.0.1:5000/api/posts/1/comments`
- Authenticated `POST /api/posts` JSON: `{"title":"Hello","content":"My first post","category":"Tech"}`
- Authenticated `POST /api/posts/1/comments` JSON: `{"content":"Great post!"}`

For production, set a strong `SECRET_KEY`, disable debug mode, and use HTTPS.
