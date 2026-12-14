import json
import os
import sqlite3
from functools import wraps
from urllib.error import URLError
from urllib.parse import urlencode
from urllib.request import Request, urlopen

import numpy as np
import pandas as pd
from flask import Flask, g, jsonify, request, session
from flask_cors import CORS
from sklearn.metrics.pairwise import cosine_similarity
from werkzeug.security import check_password_hash, generate_password_hash

from seed import DB_PATH, initialize_database


def rating_frame(db, exclude_rating=None):
    query = "SELECT user_id, movie_id, rating FROM ratings"
    params = ()
    if exclude_rating:
        query += " WHERE NOT (user_id = ? AND movie_id = ?)"
        params = exclude_rating
    records = db.execute(query, params).fetchall()
    if not records:
        return pd.DataFrame()
    frame = pd.DataFrame([dict(row) for row in records])
    return frame.pivot(index="user_id", columns="movie_id", values="rating")


def user_based_predictions(db, user_id, matrix=None):
    """Predict unseen ratings from cosine similarity on co-rated movies only."""
    matrix = matrix if matrix is not None else rating_frame(db)
    if matrix.empty or user_id not in matrix.index:
        return [], 0
    target = matrix.loc[user_id]
    rated = target.dropna()
    if len(rated) < 3:
        return [], 0
    peers = []
    for peer_id in matrix.index:
        if peer_id == user_id:
            continue
        peer = matrix.loc[peer_id]
        common = target.notna() & peer.notna()
        if int(common.sum()) < 2:
            continue
        left = target[common].to_numpy(dtype=float).reshape(1, -1)
        right = peer[common].to_numpy(dtype=float).reshape(1, -1)
        similarity = float(cosine_similarity(left, right)[0, 0])
        if similarity > 0:
            peers.append((peer_id, similarity, peer))
    peers.sort(key=lambda item: (-item[1], item[0]))
    if not peers:
        return [], 0

    predictions = []
    for movie_id in matrix.columns:
        if pd.notna(target.get(movie_id, np.nan)):
            continue
        contributions = [(sim, float(peer[movie_id]), float(peer.dropna().mean()))
                         for _, sim, peer in peers if pd.notna(peer.get(movie_id, np.nan))]
        if not contributions:
            continue
        denominator = sum(sim for sim, _, _ in contributions)
        if denominator <= 0:
            continue
        score = float(rated.mean()) + sum(sim * (rating - peer_mean)
                                           for sim, rating, peer_mean in contributions) / denominator
        predictions.append({
            "movie_id": int(movie_id),
            "predicted_rating": round(min(5.0, max(1.0, score)), 2),
            "similarity": round(max(sim for sim, _, _ in contributions), 3),
            "similar_users": len(contributions),
            "reason": "Viewers with taste similar to yours rated this highly.",
        })
    predictions.sort(key=lambda item: (-item["predicted_rating"], -item["similarity"], item["movie_id"]))
    return predictions, len(peers)


def create_app(test_config=None):
    app = Flask(__name__)
    app.config.update(
        SECRET_KEY=os.environ.get("THIRAI_SECRET_KEY", "local-dev-key-change-me"),
        DATABASE=str(DB_PATH),
        SESSION_COOKIE_HTTPONLY=True,
        SESSION_COOKIE_SAMESITE="Lax",
    )
    if test_config:
        app.config.update(test_config)
    CORS(app, supports_credentials=True, origins=app.config.get("CORS_ORIGINS", ["http://localhost:5173"]))
    initialize_database(app.config["DATABASE"])
    tmdb_sync_attempted = [False]

    def get_db():
        if "db" not in g:
            g.db = sqlite3.connect(app.config["DATABASE"])
            g.db.row_factory = sqlite3.Row
            g.db.execute("PRAGMA foreign_keys = ON")
        return g.db

    @app.teardown_appcontext
    def close_db(_error=None):
        db = g.pop("db", None)
        if db is not None:
            db.close()

    def movie_dict(row):
        result = dict(row)
        result["genres"] = result.pop("genre").split(",")
        return result

    def require_auth(fn):
        @wraps(fn)
        def wrapped(*args, **kwargs):
            if not session.get("user_id"):
                return jsonify({"error": "Please sign in to continue."}), 401
            return fn(*args, **kwargs)
        return wrapped

    def sync_tmdb_catalog(db):
        api_key = os.environ.get("TMDB_API_KEY")
        bearer_token = os.environ.get("TMDB_READ_ACCESS_TOKEN")
        if tmdb_sync_attempted[0] or not (api_key or bearer_token):
            return
        tmdb_sync_attempted[0] = True
        query = urlencode({"api_key": api_key, "language": "en-US"}) if api_key else "language=en-US"
        headers = {"Accept": "application/json"}
        if bearer_token:
            headers["Authorization"] = "Bearer {}".format(bearer_token)
        url = "https://api.themoviedb.org/3/movie/popular?{}&page=1".format(query)
        try:
            with urlopen(Request(url, headers=headers), timeout=5) as response:
                payload = json.loads(response.read().decode("utf-8"))
        except (URLError, TimeoutError, json.JSONDecodeError) as error:
            app.logger.warning("TMDB catalog sync failed; retaining the local catalog: %s", error)
            return
        genre_names = {
            12: "Adventure", 14: "Fantasy", 16: "Animation", 18: "Drama", 27: "Horror",
            28: "Action", 35: "Comedy", 36: "History", 53: "Thriller", 80: "Crime",
            878: "Sci-Fi", 9648: "Mystery", 10749: "Romance",
            10751: "Family", 10752: "War", 10770: "TV Movie", 10402: "Music", 37: "Western",
        }
        for movie in payload.get("results", []):
            try:
                movie_id = int(movie["id"]) + 2_000_000_000
            except (KeyError, TypeError, ValueError):
                continue
            genres = ",".join(genre_names[genre_id] for genre_id in movie.get("genre_ids", [])
                              if genre_id in genre_names) or "Drama"
            db.execute(
                """INSERT INTO movies
                   (movie_id,title,description,genre,release_date,poster_path,backdrop_path,language,vote_average,popularity)
                   VALUES (?,?,?,?,?,?,?,?,?,?)
                   ON CONFLICT(movie_id) DO UPDATE SET title=excluded.title,description=excluded.description,
                     genre=excluded.genre,release_date=excluded.release_date,poster_path=excluded.poster_path,
                     backdrop_path=excluded.backdrop_path,language=excluded.language,
                     vote_average=excluded.vote_average,popularity=excluded.popularity""",
                (movie_id, movie.get("title") or movie.get("original_title") or "Untitled",
                 movie.get("overview") or "No synopsis provided.", genres,
                 movie.get("release_date") or "Unknown", movie.get("poster_path") or "",
                 movie.get("backdrop_path") or "", movie.get("original_language") or "en",
                 float(movie.get("vote_average") or 0), float(movie.get("popularity") or 0)),
            )
        db.commit()

    def popularity_recommendations(db, user_id, limit=12):
        rows = db.execute(
            """SELECT m.*, COALESCE(AVG(r.rating), m.vote_average / 2.0) AS community_score,
                      COUNT(r.rating) AS rating_count
               FROM movies m LEFT JOIN ratings r ON r.movie_id=m.movie_id
               WHERE m.movie_id NOT IN (SELECT movie_id FROM ratings WHERE user_id=?)
               GROUP BY m.movie_id
               ORDER BY m.popularity DESC, community_score DESC, m.movie_id LIMIT ?""",
            (user_id, limit),
        ).fetchall()
        return [dict(movie_dict(row), predicted_rating=round(float(row["community_score"]), 2),
                     reason="Popularity-based cold-start pick — rate a few more films for personalized matches.",
                     rating_count=row["rating_count"]) for row in rows]

    def make_recommendations(db, user_id, limit=12):
        predictions, peer_count = user_based_predictions(db, user_id)
        if not predictions:
            results = popularity_recommendations(db, user_id, limit)
            return {"items": results, "mode": "popularity", "similar_users": 0,
                    "message": "Popularity fallback · rate at least 3 movies to unlock taste-matched recommendations."}
        placeholders = ",".join("?" for _ in predictions[:limit])
        ids = [entry["movie_id"] for entry in predictions[:limit]]
        rows = db.execute("SELECT * FROM movies WHERE movie_id IN ({})".format(placeholders), ids).fetchall()
        by_id = {int(row["movie_id"]): movie_dict(row) for row in rows}
        items = [dict(by_id[entry["movie_id"]], **entry) for entry in predictions[:limit]]
        return {"items": items, "mode": "collaborative_filtering", "similar_users": peer_count,
                "message": "User-based collaborative filtering · {} similar viewers considered.".format(peer_count)}

    @app.get("/api/health")
    def health():
        return jsonify({"status": "ok", "name": "THIRAI"})

    @app.post("/api/auth/register")
    def register():
        data = request.get_json(silent=True) or {}
        username = str(data.get("username", "")).strip()
        email = str(data.get("email", "")).strip().lower()
        password = str(data.get("password", ""))
        if len(username) < 2 or "@" not in email or len(password) < 8:
            return jsonify({"error": "Enter a name, valid email, and password with at least 8 characters."}), 400
        db = get_db()
        try:
            cursor = db.execute("INSERT INTO users (username,email,password_hash) VALUES (?,?,?)",
                                (username, email, generate_password_hash(password)))
            user_id = cursor.lastrowid
            db.execute("INSERT INTO user_preferences (user_id,preferred_genres) VALUES (?,?)", (user_id, "[]"))
            db.commit()
        except sqlite3.IntegrityError:
            return jsonify({"error": "An account with that email already exists."}), 409
        session["user_id"] = user_id
        return jsonify({"user": {"user_id": user_id, "username": username, "email": email}, "onboarding": True}), 201

    @app.post("/api/auth/login")
    def login():
        data = request.get_json(silent=True) or {}
        db = get_db()
        user = db.execute("SELECT * FROM users WHERE email=? COLLATE NOCASE", (str(data.get("email", "")).strip(),)).fetchone()
        if not user or not check_password_hash(user["password_hash"], str(data.get("password", ""))):
            return jsonify({"error": "Email or password is incorrect."}), 401
        session["user_id"] = user["user_id"]
        return jsonify({"user": {"user_id": user["user_id"], "username": user["username"], "email": user["email"]}})

    @app.post("/api/auth/logout")
    def logout():
        session.clear()
        return jsonify({"ok": True})

    @app.get("/api/auth/me")
    def me():
        user_id = session.get("user_id")
        if not user_id:
            return jsonify({"user": None})
        db = get_db()
        user = db.execute("SELECT user_id,username,email,created_at FROM users WHERE user_id=?", (user_id,)).fetchone()
        return jsonify({"user": dict(user) if user else None})

    @app.get("/api/movies")
    def movies():
        db = get_db()
        sync_tmdb_catalog(db)
        search = request.args.get("search", "").strip()
        genre = request.args.get("genre", "").strip()
        language = request.args.get("language", "").strip()
        year = request.args.get("year", "").strip()
        minimum = request.args.get("min_rating", "").strip()
        sort = request.args.get("sort", "popular")
        clauses, params = [], []
        if search:
            clauses.append("title LIKE ? COLLATE NOCASE")
            params.append("%{}%".format(search))
        if genre:
            clauses.append("(',' || genre || ',') LIKE ?")
            params.append("%,{},%".format(genre))
        if language:
            clauses.append("language=?")
            params.append(language)
        if year.isdigit():
            clauses.append("substr(release_date,1,4)=?")
            params.append(year)
        if minimum:
            try:
                clauses.append("vote_average>=?")
                params.append(float(minimum))
            except ValueError:
                return jsonify({"error": "Minimum rating must be a number."}), 400
        order = {"popular": "popularity DESC", "newest": "release_date DESC",
                 "rating": "vote_average DESC"}.get(sort, "popularity DESC")
        where = "WHERE " + " AND ".join(clauses) if clauses else ""
        try:
            page = max(1, int(request.args.get("page", 1)))
            per_page = min(50, max(1, int(request.args.get("limit", 24))))
        except ValueError:
            return jsonify({"error": "Page and limit must be whole numbers."}), 400
        total = db.execute("SELECT COUNT(*) FROM movies {}".format(where), params).fetchone()[0]
        rows = db.execute("SELECT * FROM movies {} ORDER BY {} LIMIT ? OFFSET ?".format(where, order),
                          params + [per_page, (page - 1) * per_page]).fetchall()
        return jsonify({"items": [movie_dict(row) for row in rows], "page": page, "total": total})

    @app.get("/api/movies/<int:movie_id>")
    def movie_detail(movie_id):
        db = get_db()
        sync_tmdb_catalog(db)
        row = db.execute("SELECT * FROM movies WHERE movie_id=?", (movie_id,)).fetchone()
        if not row:
            return jsonify({"error": "Movie not found."}), 404
        result = movie_dict(row)
        result["community_rating_count"] = db.execute("SELECT COUNT(*) FROM ratings WHERE movie_id=?", (movie_id,)).fetchone()[0]
        if session.get("user_id"):
            user_id = session["user_id"]
            rating = db.execute("SELECT rating FROM ratings WHERE user_id=? AND movie_id=?", (user_id, movie_id)).fetchone()
            result["user_rating"] = rating["rating"] if rating else None
            db.execute("INSERT INTO recently_viewed (user_id,movie_id) VALUES (?,?) ON CONFLICT(user_id,movie_id) DO UPDATE SET viewed_at=CURRENT_TIMESTAMP",
                       (user_id, movie_id))
            db.commit()
        return jsonify(result)

    @app.get("/api/recommendations")
    @require_auth
    def recommendations():
        return jsonify(make_recommendations(get_db(), session["user_id"], min(30, request.args.get("limit", default=12, type=int))))

    @app.post("/api/ratings")
    @require_auth
    def rate_movie():
        data = request.get_json(silent=True) or {}
        try:
            movie_id, rating = int(data.get("movie_id")), float(data.get("rating"))
        except (TypeError, ValueError):
            return jsonify({"error": "A movie and a rating from 1 to 5 are required."}), 400
        if not 1 <= rating <= 5 or not db_movie_exists(get_db(), movie_id):
            return jsonify({"error": "Choose a catalog movie and a rating from 1 to 5."}), 400
        db = get_db()
        db.execute("""INSERT INTO ratings (user_id,movie_id,rating) VALUES (?,?,?)
                      ON CONFLICT(user_id,movie_id) DO UPDATE SET rating=excluded.rating,created_at=CURRENT_TIMESTAMP""",
                   (session["user_id"], movie_id, rating))
        db.commit()
        result = make_recommendations(db, session["user_id"])
        return jsonify({"ok": True, "recommendations": result})

    def db_movie_exists(db, movie_id):
        return db.execute("SELECT 1 FROM movies WHERE movie_id=?", (movie_id,)).fetchone() is not None

    @app.get("/api/ratings")
    @require_auth
    def rating_history():
        rows = get_db().execute(
            """SELECT m.*,r.rating,r.created_at AS rated_at FROM ratings r JOIN movies m USING(movie_id)
               WHERE r.user_id=? ORDER BY r.created_at DESC""", (session["user_id"],)
        ).fetchall()
        result = []
        for row in rows:
            item = movie_dict(row)
            item["rated_at"] = row["rated_at"]
            result.append(item)
        return jsonify({"items": result})

    @app.route("/api/watchlist", methods=["GET", "POST"])
    @require_auth
    def watchlist():
        db, user_id = get_db(), session["user_id"]
        if request.method == "POST":
            data = request.get_json(silent=True) or {}
            try:
                movie_id = int(data.get("movie_id"))
            except (TypeError, ValueError):
                return jsonify({"error": "A valid movie is required."}), 400
            if not db_movie_exists(db, movie_id):
                return jsonify({"error": "Movie not found."}), 404
            db.execute("INSERT OR IGNORE INTO watchlist (user_id,movie_id) VALUES (?,?)", (user_id, movie_id))
            db.commit()
        rows = db.execute("SELECT m.* FROM watchlist w JOIN movies m USING(movie_id) WHERE w.user_id=? ORDER BY w.created_at DESC", (user_id,)).fetchall()
        return jsonify({"items": [movie_dict(row) for row in rows]})

    @app.delete("/api/watchlist/<int:movie_id>")
    @require_auth
    def remove_watchlist(movie_id):
        db = get_db()
        db.execute("DELETE FROM watchlist WHERE user_id=? AND movie_id=?", (session["user_id"], movie_id))
        db.commit()
        return jsonify({"ok": True})

    @app.get("/api/profile")
    @require_auth
    def profile():
        db, user_id = get_db(), session["user_id"]
        user = db.execute("SELECT user_id,username,email,created_at FROM users WHERE user_id=?", (user_id,)).fetchone()
        prefs = db.execute("SELECT preferred_genres FROM user_preferences WHERE user_id=?", (user_id,)).fetchone()
        history = db.execute(
            """SELECT m.*,r.rating,r.created_at AS rated_at FROM ratings r JOIN movies m USING(movie_id)
               WHERE r.user_id=? ORDER BY r.created_at DESC""", (user_id,)
        ).fetchall()
        viewed = db.execute(
            """SELECT m.* FROM recently_viewed v JOIN movies m USING(movie_id)
               WHERE v.user_id=? ORDER BY v.viewed_at DESC LIMIT 8""", (user_id,)
        ).fetchall()
        return jsonify({"user": dict(user), "genres": json.loads(prefs["preferred_genres"]) if prefs else [],
                        "ratings": [dict(movie_dict(r), rating=r["rating"], rated_at=r["rated_at"]) for r in history],
                        "recently_viewed": [movie_dict(r) for r in viewed]})

    @app.put("/api/profile/preferences")
    @require_auth
    def save_preferences():
        data = request.get_json(silent=True) or {}
        genres = data.get("genres", [])
        allowed = {"Action", "Comedy", "Romance", "Thriller", "Horror", "Sci-Fi", "Drama",
                   "Animation", "Adventure", "Mystery", "Family", "Crime", "Fantasy", "Music"}
        if not isinstance(genres, list) or any(genre not in allowed for genre in genres):
            return jsonify({"error": "Choose genres from the available list."}), 400
        db = get_db()
        db.execute("INSERT INTO user_preferences (user_id,preferred_genres) VALUES (?,?) ON CONFLICT(user_id) DO UPDATE SET preferred_genres=excluded.preferred_genres",
                   (session["user_id"], json.dumps(genres)))
        db.commit()
        return jsonify({"genres": genres})

    @app.get("/api/evaluation")
    def evaluation():
        """Deterministic per-user holdout evaluation using observed ratings only."""
        db = get_db()
        full = rating_frame(db)
        if full.empty:
            return jsonify({"users_evaluated": 0, "test_ratings": 0, "rmse": None, "mae": None, "precision_at_5": None})
        held_out = []
        for user_id in full.index:
            observed = full.loc[user_id].dropna()
            candidates = [int(movie_id) for movie_id in observed.index if int(movie_id) % 5 == 0]
            if candidates and len(observed) > 3:
                movie_id = candidates[(int(user_id) - 1) % len(candidates)]
                held_out.append((int(user_id), movie_id, float(full.loc[user_id, movie_id])))
        if not held_out:
            return jsonify({"users_evaluated": 0, "test_ratings": 0, "rmse": None, "mae": None, "precision_at_5": None})
        training = full.copy()
        for user_id, movie_id, _ in held_out:
            training.loc[user_id, movie_id] = np.nan
        errors, relevant_hits, evaluated_users = [], 0, 0
        for user_id, movie_id, actual in held_out:
            preds, _ = user_based_predictions(db, user_id, training)
            match = next((p for p in preds if p["movie_id"] == movie_id), None)
            if match:
                errors.append((match["predicted_rating"], actual))
                top_ids = {item["movie_id"] for item in preds[:5]}
                if actual >= 4 and movie_id in top_ids:
                    relevant_hits += 1
                evaluated_users += 1
        if not errors:
            return jsonify({"users_evaluated": 0, "test_ratings": len(held_out), "rmse": None, "mae": None, "precision_at_5": None,
                            "note": "The holdout could not be predicted from remaining user overlaps."})
        differences = np.array([predicted - actual for predicted, actual in errors])
        return jsonify({"users_evaluated": evaluated_users, "test_ratings": len(errors),
                        "rmse": round(float(np.sqrt(np.mean(differences ** 2))), 3),
                        "mae": round(float(np.mean(np.abs(differences))), 3),
                        "precision_at_5": round(relevant_hits / max(1, evaluated_users * 5), 3),
                        "note": "Deterministic one-rating-per-viewer holdout (eligible movie IDs divisible by 5, distributed across each viewer's eligible films); only held-out ratings the model can predict are scored."})

    @app.get("/api/genres")
    def genres():
        return jsonify({"items": ["Action", "Adventure", "Animation", "Comedy", "Crime", "Drama",
                                  "Family", "Fantasy", "History", "Horror", "Mystery", "Music",
                                  "Romance", "Sci-Fi", "Sport", "Thriller"]})

    return app


app = create_app()

if __name__ == "__main__":
    app.run(host="127.0.0.1", port=int(os.environ.get("PORT", "5000")), debug=os.environ.get("FLASK_DEBUG") == "1")
