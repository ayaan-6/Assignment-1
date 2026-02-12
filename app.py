from flask import Flask, render_template, request, redirect, session, url_for
from datetime import datetime
from database import get_db
import database as db

app = Flask(__name__)
app.secret_key = "movie"

# get current user
def current_user():
    if "user_id" in session:
        return {"id": session["user_id"], "username": session["username"]}
    return None

# home page
@app.route("/")
def home():
    db = get_db()

    latest_reviews = db.execute("""
        SELECT Reviews.*, Movies.title AS movie_title, Users.username
        FROM Reviews
        JOIN Movies ON Reviews.movie_id = Movies.id
        JOIN Users ON Reviews.user_id = Users.id
        ORDER BY date DESC
        LIMIT 5
    """).fetchall()

    trending_movies = db.execute("""
        SELECT Movies.id, Movies.title, COUNT(Reviews.id) AS review_count
        FROM Movies
        LEFT JOIN Reviews ON Movies.id = Reviews.movie_id
        GROUP BY Movies.id
        ORDER BY review_count DESC
        LIMIT 5
    """).fetchall()

    username = session.get("username")

    return render_template(
        "home.html",
        latest_reviews=latest_reviews,
        trending_movies=trending_movies,
        username=username
    )

# register
@app.route("/register", methods=["GET", "POST"])
def register():
    if request.method == "POST":
        username = request.form.get("username", "").strip()
        password = request.form.get("password", "")
        confirm = request.form.get("confirm", "")

        if not username or not password or not confirm:
            return render_template("register.html", error="Fill all fields")

        if password != confirm:
            return render_template("register.html", error="Passwords do not match")

        ok = db.register_user(username, password)
        if not ok:
            return render_template("register.html", error="Username already taken")

        return redirect(url_for("login"))

    return render_template("register.html")

# login
@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        username = request.form.get("username", "").strip()
        password = request.form.get("password", "")

        if not username or not password:
            return render_template("login.html", error="Fill all fields")

        user = db.check_login(username, password)
        if not user:
            return render_template("login.html", error="Invalid login")

        session["user_id"] = user["id"]
        session["username"] = user["username"]
        return redirect(url_for("home"))

    return render_template("login.html")

# logout
@app.route("/logout")
def logout():
    session.clear()
    return redirect(url_for("home"))

# add review
@app.route("/addreview", methods=["GET", "POST"])
def addreview():
    user = current_user()
    if not user:
        return render_template("addreview.html", error="Please log in first")

    if request.method == "POST":
        title = request.form.get("movie_title", "").strip()
        rating_raw = request.form.get("rating", "").strip()
        review_text = request.form.get("review_text", "").strip()

        if not title or not rating_raw or not review_text:
            return render_template("addreview.html", error="Fill all fields", user=user)

        try:
            rating = float(rating_raw)
        except:
            return render_template("addreview.html", error="Rating must be a number", user=user)

        if rating < 0 or rating > 10:
            return render_template("addreview.html", error="Rating must be 0–10", user=user)

        date = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

        db.add_review(
            user_id=user["id"],
            movie_title=title,
            rating=rating,
            review_text=review_text,
            date=date
        )

        return redirect(url_for("home"))

    return render_template("addreview.html", user=user)

# Reviews page
@app.route("/reviews")
def reviews():
    reviews = db.get_all_reviews()
    user = current_user()
    return render_template("reviews.html", reviews=reviews, user=user)

# Profile page
@app.route("/profile")
def profile():
    user = current_user()
    if not user:
        return redirect(url_for("login"))

    user_reviews = db.get_reviews_by_user(user["id"])

    return render_template("profile.html", user=user, reviews=user_reviews)


# Change password route
@app.route("/change_username", methods=["GET", "POST"])
def change_username():
    user = current_user()
    if not user:
        return redirect(url_for("login"))

    message = None

    if request.method == "POST":
        new_username = request.form.get("new_username")

        if not new_username:
            message = "Enter a new username."
        else:
           
            existing = db.get_user_by_username(new_username)
            if existing:
                message = "Username taken!"
            else:
                db.update_username(user["id"], new_username)
                message = "Username updated!"

    return render_template("change_username.html", user=user, message=message)

# change password route
@app.route("/change_password", methods=["GET", "POST"])
def change_password():
    user = current_user()
    if not user:
        return redirect(url_for("login"))

    message = None

    if request.method == "POST":
        old_pw = request.form.get("old_password")
        new_pw = request.form.get("new_password")
        confirm_pw = request.form.get("confirm_password")

        if not old_pw or not new_pw or not confirm_pw:
            message = "Fill out all fields."
        elif not db.verify_password(user["id"], old_pw):
            message = "Old password is incorrect."
        elif new_pw != confirm_pw:
            message = "New passwords do not match."
        else:
            db.update_password(user["id"], new_pw)
            message = "Password updated successfully!"

    return render_template("change_password.html", user=user, message=message)

@app.route("/review/<int:review_id>")
def review_detail(review_id):
    db = get_db()
    review = db.execute(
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
        WHERE Reviews.id = ?
        """,
        (review_id,)
    ).fetchone()

    if not review:
        return "No reviews found!", 404

    return render_template("review_detail.html", review=review)

#movie_review 
@app.route("/movie/<int:movie_id>/reviews")
def movie_reviews(movie_id):
    db = get_db()

    movie = db.execute("SELECT * FROM Movies WHERE id = ?", (movie_id,)).fetchone()

    reviews = db.execute("""
        SELECT Reviews.*, Users.username
        FROM Reviews
        JOIN Users ON Reviews.user_id = Users.id
        WHERE movie_id = ?
        ORDER BY date DESC
    """, (movie_id,)).fetchall()

    return render_template("movie_reviews.html", movie=movie, reviews=reviews)

#view all reviews
@app.route("/add_review", methods=["GET", "POST"])
def add_review():
    if "user_id" not in session:
        return redirect("/login")

    movie_id = request.args.get("movie_id")

    if request.method == "POST":
        db = get_db()
        db.execute("""
            INSERT INTO Reviews (movie_id, user_id, rating, review_text, date)
            VALUES (?, ?, ?, ?, DATE('now'))
        """, (
            request.form["movie_id"],
            session["user_id"],
            request.form["rating"],
            request.form["review_text"]
        ))
        db.commit()
        return redirect("/")

    return render_template("addreview.html", movie_id=movie_id)

#delete review
@app.route("/delete_review/<int:review_id>", methods=["POST"])
def delete_review(review_id):
    user = current_user()
    if not user:
        return redirect("/login")

    db = get_db()
    db.execute("DELETE FROM Reviews WHERE id = ? AND user_id = ?", (review_id, user["id"]))
    db.commit()

    return redirect("/profile")




if __name__ == "__main__":
    app.run(debug=True)


