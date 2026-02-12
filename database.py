import sqlite3
from werkzeug.security import generate_password_hash, check_password_hash

# database path
DB_PATH = ".database/movie_reviewz.db"

# connect to database
def get_db():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn

# user functions
def register_user(username, password):
    db = get_db()
    try:
        hashed = generate_password_hash(password)
        db.execute("INSERT INTO Users (username, password) VALUES (?, ?)", (username, hashed))
        db.commit()
        return True
    except:
        return False

def check_login(username, password):
    db = get_db()
    user = db.execute("SELECT * FROM Users WHERE username=?", (username,)).fetchone()
    if user and check_password_hash(user["password"], password):
        return user
    return None

# movie functions
def get_movie_by_title(title):
    db = get_db()
    return db.execute("SELECT * FROM Movies WHERE title=?", (title,)).fetchone()


def add_movie(title, genre=None, year=None, summary=None):
    db = get_db()
    db.execute(
        "INSERT INTO Movies (title, genre, year, summary) VALUES (?, ?, ?, ?)",
        (title, genre, year, summary)
    )
    db.commit()


def ensure_movie_exists(title, genre=None, year=None, summary=None):
    movie = get_movie_by_title(title)
    if movie:
        return movie["id"]
    add_movie(title, genre, year, summary)
    movie = get_movie_by_title(title)
    return movie["id"]

# review functions
def add_review(user_id, movie_title, rating, review_text, date,
               genre=None, year=None, summary=None):

    db = get_db()
    movie_id = ensure_movie_exists(movie_title, genre, year, summary)

    db.execute(
        "INSERT INTO Reviews (user_id, movie_id, rating, review_text, date) VALUES (?, ?, ?, ?, ?)",
        (user_id, movie_id, rating, review_text, date)
    )
    db.commit()

def get_all_reviews():
    db = get_db()
    return db.execute(
        """
        SELECT Reviews.*,
               Users.username,
               Movies.title AS movie_title,
               Movies.genre,
               Movies.year,
               Movies.summary
        FROM Reviews
        JOIN Users ON Reviews.user_id = Users.id
        JOIN Movies ON Reviews.movie_id = Movies.id
        ORDER BY date DESC
        """
    ).fetchall()

def get_latest_reviews(limit):
    db = get_db()
    return db.execute(
        """
        SELECT Reviews.*,
               Users.username,
               Movies.title AS movie_title
        FROM Reviews
        JOIN Users ON Reviews.user_id = Users.id
        JOIN Movies ON Reviews.movie_id = Movies.id
        ORDER BY date DESC
        LIMIT ?
        """,
        (limit,)
    ).fetchall()

# profile page functions
def get_reviews_by_user(user_id):
    db = get_db()
    return db.execute(
        """
        SELECT Reviews.*,
               Movies.title AS movie_title
        FROM Reviews
        JOIN Movies ON Reviews.movie_id = Movies.id
        WHERE Reviews.user_id = ?
        ORDER BY date DESC
        """,
        (user_id,)
    ).fetchall()

# username and password changes
def get_user_by_username(username):
    db = get_db()
    return db.execute("SELECT * FROM Users WHERE username = ?", (username,)).fetchone()

def update_username(user_id, new_username):
    db = get_db()
    db.execute("UPDATE Users SET username = ? WHERE id = ?", (new_username, user_id))
    db.commit()

def verify_password(user_id, password):
    db = get_db()
    user = db.execute("SELECT password FROM Users WHERE id = ?", (user_id,)).fetchone()
    return user and check_password_hash(user["password"], password)

def update_password(user_id, new_password):
    db = get_db()
    new_hash = generate_password_hash(new_password)
    db.execute("UPDATE Users SET password = ? WHERE id = ?", (new_hash, user_id))
    db.commit()
