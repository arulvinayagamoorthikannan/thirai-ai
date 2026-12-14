import os
import tempfile
import unittest
from io import BytesIO
from unittest.mock import patch

from app import create_app, rating_frame, user_based_predictions
from seed import initialize_database


class ThiraiApiTests(unittest.TestCase):
    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.database = os.path.join(self.temp_dir.name, "test.db")
        self.app = create_app({"TESTING": True, "DATABASE": self.database, "SECRET_KEY": "test-key"})
        self.client = self.app.test_client()

    def tearDown(self):
        self.temp_dir.cleanup()

    def login_demo(self):
        response = self.client.post("/api/auth/login", json={
            "email": "cinephile01@demo.thirai.app",
            "password": "thirai-demo",
        })
        self.assertEqual(response.status_code, 200)

    def test_registration_persists_secure_account_and_login(self):
        response = self.client.post("/api/auth/register", json={
            "username": "New viewer", "email": "viewer@example.com", "password": "long-password",
        })
        self.assertEqual(response.status_code, 201)
        self.assertTrue(response.json["onboarding"])
        self.assertEqual(self.client.get("/api/auth/me").json["user"]["email"], "viewer@example.com")
        duplicate = self.client.post("/api/auth/register", json={
            "username": "Another", "email": "viewer@example.com", "password": "long-password",
        })
        self.assertEqual(duplicate.status_code, 409)

    def test_search_filters_and_movie_details(self):
        response = self.client.get("/api/movies?search=Inception&genre=Sci-Fi")
        self.assertEqual(response.status_code, 200)
        self.assertEqual([movie["title"] for movie in response.json["items"]], ["Inception"])
        self.assertEqual(self.client.get("/api/movies/1").json["title"], "Inception")

    def test_tmdb_catalog_is_optional_and_imports_when_configured(self):
        body = b'{"results":[{"id":777,"title":"Remote Film","overview":"A test story.","genre_ids":[28],"release_date":"2025-01-01","poster_path":"/poster.jpg","backdrop_path":"/backdrop.jpg","original_language":"en","vote_average":7.5,"popularity":1000}]}'
        with patch.dict(os.environ, {"TMDB_API_KEY": "test-key"}):
            with patch("app.urlopen", return_value=BytesIO(body)):
                response = self.client.get("/api/movies?search=Remote")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json["items"][0]["title"], "Remote Film")
        self.assertEqual(response.json["items"][0]["genres"], ["Action"])

    def test_existing_database_is_extended_without_overwriting_user_ratings(self):
        import sqlite3
        connection = sqlite3.connect(self.database)
        connection.execute("PRAGMA foreign_keys = ON")
        connection.execute("UPDATE ratings SET rating=2 WHERE user_id=1 AND movie_id=1")
        connection.execute("DELETE FROM movies WHERE movie_id>=31")
        connection.commit()
        connection.close()

        initialize_database(self.database)

        connection = sqlite3.connect(self.database)
        self.assertEqual(connection.execute("SELECT COUNT(*) FROM movies").fetchone()[0], 52)
        self.assertEqual(connection.execute("SELECT rating FROM ratings WHERE user_id=1 AND movie_id=1").fetchone()[0], 2)
        self.assertIsNotNone(connection.execute("SELECT rating FROM ratings WHERE user_id=1 AND movie_id=31").fetchone())
        connection.close()

    def test_indian_movies_search_rate_and_join_cross_language_recommendations(self):
        tamil = self.client.get("/api/movies?search=Jai%20Bhim&language=ta")
        self.assertEqual(tamil.status_code, 200)
        self.assertEqual(tamil.json["items"][0]["language"], "ta")
        self.login_demo()
        saved = self.client.post("/api/ratings", json={"movie_id": 31, "rating": 5})
        self.assertEqual(saved.status_code, 200)
        recommendations = self.client.get("/api/recommendations").json
        languages = {movie["language"] for movie in recommendations["items"]}
        self.assertIn("en", languages)
        self.assertTrue(languages.intersection({"ta", "te", "ml", "hi", "kn", "mr", "bn"}))

    def test_rating_updates_watchlist_and_refreshes_cf_recommendations(self):
        self.login_demo()
        first = self.client.post("/api/ratings", json={"movie_id": 4, "rating": 3})
        self.assertEqual(first.status_code, 200)
        self.assertEqual(first.json["recommendations"]["mode"], "collaborative_filtering")
        update = self.client.post("/api/ratings", json={"movie_id": 4, "rating": 5})
        self.assertEqual(update.status_code, 200)
        history = self.client.get("/api/ratings").json["items"]
        self.assertEqual(next(movie["rating"] for movie in history if movie["movie_id"] == 4), 5)

        add = self.client.post("/api/watchlist", json={"movie_id": 4})
        self.assertEqual(add.status_code, 200)
        self.assertIn(4, [movie["movie_id"] for movie in add.json["items"]])
        self.assertEqual(self.client.delete("/api/watchlist/4").status_code, 200)
        self.assertNotIn(4, [movie["movie_id"] for movie in self.client.get("/api/watchlist").json["items"]])

    def test_cold_start_uses_explicit_popularity_fallback(self):
        response = self.client.post("/api/auth/register", json={
            "username": "New viewer", "email": "cold@example.com", "password": "long-password",
        })
        self.assertEqual(response.status_code, 201)
        recommendations = self.client.get("/api/recommendations").json
        self.assertEqual(recommendations["mode"], "popularity")
        self.assertTrue(recommendations["items"])
        self.assertIn("cold-start", recommendations["items"][0]["reason"])

    def test_user_similarity_recommends_only_unrated_items(self):
        with self.app.app_context():
            from flask import g
            g.db = __import__("sqlite3").connect(self.database)
            g.db.row_factory = __import__("sqlite3").Row
            matrix = rating_frame(g.db)
            predictions, peers = user_based_predictions(g.db, 1, matrix)
            rated = set(matrix.loc[1].dropna().index.astype(int))
            self.assertGreater(peers, 0)
            self.assertTrue(predictions)
            self.assertFalse(rated.intersection(item["movie_id"] for item in predictions))
            self.assertTrue(all(1 <= item["predicted_rating"] <= 5 for item in predictions))
            g.db.close()

    def test_evaluation_returns_measured_holdout_values(self):
        result = self.client.get("/api/evaluation").json
        self.assertGreater(result["test_ratings"], 0)
        self.assertIsInstance(result["rmse"], float)
        self.assertIsInstance(result["mae"], float)
        self.assertIsInstance(result["precision_at_5"], float)


if __name__ == "__main__":
    unittest.main()
