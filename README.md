# THIRAI (திரை)

**Not Just Movies. Movies That Match You.**

THIRAI is a cinematic movie discovery and recommendation app built around explainable, user-based collaborative filtering. It finds viewers with overlapping rating histories, predicts how they may rate films you have not seen, and clearly labels its popularity fallback when there is not enough rating evidence.

## What you can do

- Browse, search, filter, and sort a local catalog of 52 Indian and international movies.
- Create an account, choose genres, and rate films during onboarding.
- Get recommendations based on cosine similarity between real user rating histories.
- See predicted ratings and an explanation for every collaborative recommendation.
- Update one rating per movie, keep a persistent watchlist, and review your rating and recently viewed history.
- Explore movie moods, discover highly rated films, and read a visual explanation of the algorithm.
- Take a three-question movie-personality quiz, compare two catalog films, and browse the hidden-gem finder.
- Inspect measured RMSE, MAE, and Precision@5 from a deterministic train/test holdout.
- Use the app without a TMDB API key. Movie details and ratings are stored locally; TMDB-hosted poster images are illustrative and can be replaced with local assets if offline image display is required.

## Technology

- React 18, Vite, Tailwind CSS 4, Framer Motion, React Router, Lucide icons
- Python 3.10+, Flask, SQLite, Pandas, NumPy, scikit-learn
- Signed Flask session cookies and Werkzeug password hashing

## Project layout

```text
backend/
  app.py              Flask API, recommendation engine, evaluation
  seed.py             SQLite schema and reproducible local catalog/demo users
  requirements.txt
  test_app.py         API, persistence, CF, and evaluation tests
src/
  App.jsx             React routes and interface
  main.jsx
  styles.css          Responsive cinematic design system
index.html
vite.config.js
package.json
```

## Run locally

Requires Python 3.10+ and Node.js 20+.

### 1. Start the API

```powershell
cd backend
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
python seed.py
python app.py
```

The API listens at `http://127.0.0.1:5000`. The first run creates `backend/thirai.db` and seeds it. Subsequent starts add any missing catalog titles and demo ratings while preserving existing user activity and ratings.

### 2. Start the frontend

From the project root, in a second terminal:

```powershell
npm install
npm run dev
```

Open the Vite URL (normally `http://127.0.0.1:5173`). Vite proxies `/api` requests to Flask. For a production frontend, run `npm run build`; serve `dist/` behind a reverse proxy that routes `/api` to Flask.

Set `THIRAI_SECRET_KEY` to a long, unique secret outside local development. Set `PORT` to change the API port. The Vite proxy defaults to port 5000.

To enrich the local catalog from TMDB, set `TMDB_API_KEY` (v3 API key) or `TMDB_READ_ACCESS_TOKEN` (v4 read token) before starting Flask. THIRAI syncs the popular list once per process and retains the seeded catalog if the request fails. No TMDB credential is needed for local/demo use.

## Demo account

The deterministic seed creates 20 demo viewers:

- Email: `cinephile01@demo.thirai.app` through `cinephile20@demo.thirai.app`
- Password: `thirai-demo`

They have different overlapping rating patterns, so the collaborative-filtering flow can be demonstrated immediately. Use a newly registered account to try the cold-start flow and onboarding.

## Recommendation method

1. Ratings are pivoted into a user-item matrix; unrated cells remain missing.
2. For each other user, cosine similarity is calculated only on the movies both viewers rated (at least two co-rated titles).
3. Similar viewers who rated an unseen movie contribute their rating, centered by that viewer's own mean rating.
4. The predicted score is the current viewer's mean plus the similarity-weighted mean of those centered ratings. Predictions are bounded to 1–5 and ranked.
5. Already-rated films are excluded. Results include the score, strongest similarity, number of contributing viewers, and a plain-language explanation.
6. If the viewer has fewer than three ratings or there are no similar viewers, THIRAI returns an explicitly labeled popularity-based fallback instead.

The catalog deliberately mixes Indian cinema in Tamil, Telugu, Malayalam, Hindi, Kannada, Marathi, and Bengali with films from other countries. Demo users have overlapping ratings across Indian and international titles, so recommendations can cross languages. Preference genres guide onboarding and mood discovery; they do not substitute for collaborative filtering in personalized recommendations.

## Evaluation

`GET /api/evaluation` hides one eligible movie-ID-divisible-by-five rating per demo user (distributed across each viewer's eligible titles), fits against the remaining matrix, and scores only hidden ratings that the user-based model can predict:

- **RMSE**: square-root mean squared star error; penalizes larger mistakes more.
- **MAE**: average absolute error in stars.
- **Precision@5**: relevant hidden ratings (4 or 5 stars) in the top five divided by five recommendation slots for each evaluated viewer.

The endpoint computes these metrics from the current database; values are never hardcoded. Its response explains the holdout and number of scored ratings. This deterministic holdout is useful for a classroom demonstration, but a larger randomized or time-based split would be more representative for research.

## SQLite data model

- `users`: unique email and Werkzeug password hash
- `movies`: local movie metadata and poster/backdrop paths
- `ratings`: one rating per user/movie, constrained to 1–5
- `watchlist`: one saved row per user/movie
- `user_preferences`: selected genres per user
- `recently_viewed`: most recent movie visits per user

Foreign keys cascade when accounts or movies are removed. A new database is seeded with 52 catalog entries and 20 demo users; demo ratings are fixed, overlapping, and reproducible.

## API overview

| Method | Route | Purpose |
|---|---|---|
| POST | `/api/auth/register`, `/api/auth/login`, `/api/auth/logout` | Account lifecycle |
| GET | `/api/auth/me` | Current session |
| GET | `/api/movies`, `/api/movies/<id>` | Search, filters, and details |
| POST / GET | `/api/ratings` | Upsert a rating / rating history |
| GET | `/api/recommendations` | Collaborative picks or labeled fallback |
| GET / POST / DELETE | `/api/watchlist`, `/api/watchlist/<id>` | Watchlist management |
| GET | `/api/profile` | Profile, preferences, ratings, recently viewed |
| PUT | `/api/profile/preferences` | Save genre preferences |
| GET | `/api/evaluation` | Live model evaluation metrics |

Authentication uses an HTTP-only signed session cookie. For deployment, use HTTPS, set a private `THIRAI_SECRET_KEY`, configure allowed origins, and place Flask behind a production WSGI server.

## Tests

```powershell
cd backend
python -m unittest -v
```

The test suite creates an isolated temporary database and verifies registration, login state, movie filtering, rating updates, recommendations, cold-start fallback, watchlist persistence, optional TMDB sync, and evaluation.

## Future work

- Expand the local catalog and collect permissioned, real user feedback.
- Add a configurable TMDB metadata importer with caching and attribution.
- Use temporal and repeated cross-validation for more robust evaluation.
- Add richer cast/crew metadata and accessibility options.
- Deploy behind HTTPS with production session and rate-limit configuration.
