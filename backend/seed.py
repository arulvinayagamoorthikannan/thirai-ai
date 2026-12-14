"""Reproducible local catalog and ratings for THIRAI demonstrations."""

import sqlite3
from pathlib import Path

from werkzeug.security import generate_password_hash

DB_PATH = Path(__file__).with_name("thirai.db")

MOVIES = [
    (1, "Inception", "A skilled thief enters dreams to steal secrets and is offered one last chance to erase his past.", "Sci-Fi,Action,Thriller", "2010-07-16", "/oYuLEt3zVCKq57qu2F8dT7NIa6f.jpg", "/s3TBrRGB1iav7gFOCNx3H31MoES.jpg", "en", 8.8, 8200),
    (2, "Interstellar", "A team travels beyond this galaxy to discover whether mankind has a future among the stars.", "Sci-Fi,Drama,Adventure", "2014-11-07", "/gEU2QniE6E77NI6lCU6MxlNBvIx.jpg", "/xJHokMbljvjADYdit5fK5VQsXEG.jpg", "en", 8.7, 6500),
    (3, "The Dark Knight", "Batman faces a criminal mastermind who wants to plunge Gotham into anarchy.", "Action,Drama,Thriller", "2008-07-18", "/qJ2tW6WMUDux911r6m7haRef0WH.jpg", "/nMKdUUepR0i5zn0y1T4CsSB5chy.jpg", "en", 9.0, 9000),
    (4, "The Grand Budapest Hotel", "A legendary concierge and his protégé become entangled in a stolen painting and a family fortune.", "Comedy,Drama,Adventure", "2014-03-28", "/eWdyYQreja6JGCzqHWXpWHDrrPo.jpg", "/hZkgoQYus5vegHoetLkCJzb17zJ.jpg", "en", 8.1, 2800),
    (5, "Parasite", "A poor family schemes to become employed by a wealthy household, with unexpected consequences.", "Thriller,Drama,Comedy", "2019-10-11", "/7IiTTgloJzvGI1TAYymCfbfl3vT.jpg", "/TU9NIjwzjoKPwQHoHshkFcQUCG.jpg", "ko", 8.5, 5100),
    (6, "Spirited Away", "A young girl enters a world ruled by spirits and must find her way home.", "Animation,Adventure,Fantasy", "2001-07-20", "/39wmItIWsg5sZMyRUHLkWBcuVCM.jpg", "/Ab8mkHmkYADjU7wQiOkia9BzGvS.jpg", "ja", 8.6, 4800),
    (7, "La La Land", "A jazz musician and an aspiring actor fall in love while chasing their dreams in Los Angeles.", "Romance,Drama,Comedy", "2016-12-09", "/uDO8zWDhfWwoFdKS4fzkUJt0Rf0.jpg", "/qJeU7KM4nT2C1WpOrwPcSDGFUWE.jpg", "en", 8.0, 3200),
    (8, "Mad Max: Fury Road", "In a post-apocalyptic wasteland, a woman rebels against a tyrant with the help of a drifter.", "Action,Adventure,Sci-Fi", "2015-05-15", "/8tZYtuWezp8JbcsvHYO0O46tFbo.jpg", "/phszHPFVhPHhMZgo0fWTKBDQsJA.jpg", "en", 8.1, 3900),
    (9, "Get Out", "A young photographer's visit to his girlfriend's family estate turns into a chilling discovery.", "Horror,Thriller,Mystery", "2017-02-24", "/tFXcEccSQMf3lfhfXKSU9iRBpa3.jpg", "/mEoIDEiePnYj178H9znzbl9zvky.jpg", "en", 7.8, 3600),
    (10, "Coco", "A boy who dreams of music journeys to the Land of the Dead to uncover his family's history.", "Animation,Adventure,Family", "2017-11-22", "/gGEsBPAijhVUFoiNpgZXqRVWJt2.jpg", "/askg3SMvhqEl4OL52YuvdtY40Yb.jpg", "en", 8.4, 4200),
    (11, "Knives Out", "A detective investigates the death of a celebrated crime novelist and his eccentric family.", "Mystery,Comedy,Crime", "2019-11-27", "/pThyQovXQrw2m0s9x82twj48Jq4.jpg", "/q3mKN7JY6NmyO8dWWI3IxO7xH4Y.jpg", "en", 7.9, 2900),
    (12, "The Shawshank Redemption", "Two imprisoned men bond over years, finding solace and redemption through acts of decency.", "Drama,Crime", "1994-09-23", "/9cqNxx0GxF0bflZmeSMuL5tnGzr.jpg", "/kXfqcdQKsToO0OUXHcrrNCHDBzO.jpg", "en", 9.3, 9000),
    (13, "Everything Everywhere All at Once", "An exhausted laundromat owner is swept into an adventure across the multiverse.", "Sci-Fi,Adventure,Comedy", "2022-03-25", "/w3LxiVYdWWRvEVdn5RYq6jIqkb1.jpg", "/f7mGz5lUuU6Lx3Xx1Xab55p2UU5.jpg", "en", 7.8, 3300),
    (14, "The Princess Bride", "A farmhand sets out on an adventure to rescue his true love from an unwanted marriage.", "Adventure,Comedy,Romance", "1987-10-09", "/dvjqlp2sAhUeFjUOfQDgqwpphHj.jpg", "/8P4f2Z5E4X8s0x15vQF3dIY7KpA.jpg", "en", 8.0, 1800),
    (15, "Arrival", "A linguist works with the military to communicate with mysterious spacecraft visitors.", "Sci-Fi,Drama,Mystery", "2016-11-11", "/x2FJsf1ElAgr63Y3PNPtJrcmpoe.jpg", "/yIZ1xendyqKvY3FGeeUYUd5X9Mm.jpg", "en", 7.9, 2600),
    (16, "Whiplash", "A driven young drummer pushes himself to the limit under an exacting music instructor.", "Drama,Music", "2014-10-10", "/7fn624j5lj3xTme2SgiLCeuedmO.jpg", "/fRGxZuo7jJUWQsVg9PREb98Aclp.jpg", "en", 8.5, 3900),
    (17, "Amélie", "A shy Parisian decides to change the lives of those around her while seeking connection.", "Romance,Comedy", "2001-04-25", "/oTKduWL2tpIKEmkAqF4mFEAWAsv.jpg", "/8N6w9FqW7Yd0D7J7BzY4n9aGqXQ.jpg", "fr", 8.0, 1900),
    (18, "The Social Network", "The creation of a social networking site sparks a battle over ownership and friendship.", "Drama,History", "2010-10-01", "/n0ybibhJtQ5icDqTp8eRytcIHJx.jpg", "/qZ0K84eX0LxWvQ1i7qD6ZxF2v7X.jpg", "en", 7.7, 2500),
    (19, "Your Name.", "Two teenagers mysteriously begin swapping lives across time and distance.", "Animation,Romance,Fantasy", "2016-08-26", "/q719jXXEzOoYaps6babgKnONONX.jpg", "/8x9iKH8kWA0zdkgNdpAew7OstYe.jpg", "ja", 8.5, 3200),
    (20, "The Thing", "Researchers in Antarctica discover an alien life-form that can imitate its victims.", "Horror,Sci-Fi,Mystery", "1982-06-25", "/tzGY49kseSE9QAKk47uuDGwnSCu.jpg", "/nDM2M5t8a9V7g4aAkldJr0zUazC.jpg", "en", 8.2, 2100),
    (21, "Paddington 2", "A kind bear settles into life in London before an unusual gift leads to a mistaken arrest.", "Comedy,Family,Adventure", "2017-11-10", "/1OJ9vkD5xPt3skC6KguyXAgagRZ.jpg", "/3WnoZw50qIfXsFnKr0LddEh5Jnf.jpg", "en", 7.8, 1500),
    (22, "Portrait of a Lady on Fire", "An artist and her subject share a brief, intimate connection on a remote island.", "Romance,Drama", "2019-06-17", "/2LquGwEhbg3soxSCs9VNyh5VJd9.jpg", "/3NTEmuKs8s4LQ8mj7CCa8B7hG7a.jpg", "fr", 8.1, 1300),
    (23, "Moonlight", "A young man navigates identity, family, and love through three defining chapters.", "Drama,Romance", "2016-10-21", "/qLnfDKSWL2wAg6fz2M3GmDq0nJc.jpg", "/1ytaxWeVHDYTB9b0XOmj4Q4g8mJ.jpg", "en", 7.4, 1700),
    (24, "Dune: Part Two", "Paul Atreides unites with Chani and the Fremen while seeking revenge against conspirators.", "Sci-Fi,Adventure,Drama", "2024-03-01", "/1pdfLvkbY9ohJlCjQH2CZjjYVvJ.jpg", "/xOMo8BRK7PfcJv9JCnx7s5hj0PX.jpg", "en", 8.5, 4600),
    (25, "The Iron Giant", "A boy befriends a giant robot from outer space and helps him discover who he wants to be.", "Animation,Family,Sci-Fi", "1999-08-06", "/ct04FCFLPImNG5thcPLRnVsRmh5.jpg", "/mRZ1d6C8eO2A3R6w7YvL0nQV8lA.jpg", "en", 8.1, 1100),
    (26, "Before Sunrise", "Two strangers meet on a train and spend one unforgettable night exploring Vienna.", "Romance,Drama", "1995-01-27", "/kT8bDEAgEYBKh4wP0mLxT6I9mQy.jpg", "/9r5hQZx5PskYhXx1Xb0V7f1a9VJ.jpg", "en", 8.1, 1400),
    (27, "The Nice Guys", "A private eye and a hired enforcer team up to investigate a missing girl in 1970s Los Angeles.", "Comedy,Crime,Action", "2016-05-20", "/clq4So9spa9cXk3M8F0Gdb5Zy1y.jpg", "/8lL6a2v3Q1KMmWvW8rQ2mYd3s7Z.jpg", "en", 7.4, 1500),
    (28, "Her", "A lonely writer develops an unexpected bond with an advanced operating system.", "Romance,Sci-Fi,Drama", "2013-12-18", "/eCOtqtfvn7mxGl6nfmq4b1exJRc.jpg", "/r3Udo7X8P9yN2gFrvV8I0A.jpg", "en", 8.0, 2300),
    (29, "A Quiet Place", "A family must live in silence to survive creatures that hunt by sound.", "Horror,Thriller,Drama", "2018-04-06", "/nAU74GmpUk7t5iklEp3bufwDq4n.jpg", "/roYyPiQDQKmIKUEhO912693tSja.jpg", "en", 7.5, 2800),
    (30, "The Farewell", "A family returns to China under the guise of a wedding to say goodbye to their beloved matriarch.", "Drama,Comedy,Family", "2019-07-12", "/jv4tiXAgaArMQo57jFMjvBEjmoa.jpg", "/3GKa5vV6a38nqkYdD0X0O9h5m8W.jpg", "en", 7.6, 900),
    (31, "Anbe Sivam", "Two very different men are brought together on a journey that changes how they see kindness, fate, and one another.", "Drama,Comedy", "2003-01-14", "", "", "ta", 8.6, 5200),
    (32, "96", "Years after school, a travel photographer and his former classmate reunite and revisit a love left unfinished.", "Romance,Drama", "2018-10-04", "", "", "ta", 8.5, 4900),
    (33, "Jai Bhim", "A lawyer takes on a case for an Indigenous couple seeking justice after a man is unlawfully detained.", "Drama,Crime", "2021-11-02", "", "", "ta", 8.7, 6200),
    (34, "Soorarai Pottru", "Inspired by an ambitious pilot who sets out to make air travel affordable to ordinary people.", "Drama", "2020-11-12", "", "", "ta", 8.7, 6500),
    (35, "Vikram Vedha", "A determined police officer's pursuit of a notorious gangster becomes a story of shifting moral lines.", "Action,Thriller,Crime", "2017-07-21", "", "", "ta", 8.2, 6000),
    (36, "RRR", "Two revolutionaries and friends take on an extraordinary mission under British colonial rule.", "Action,Adventure,Drama", "2022-03-25", "", "", "te", 7.8, 8700),
    (37, "Baahubali: The Beginning", "A young man discovers his extraordinary past and becomes part of a struggle for a kingdom.", "Action,Adventure,Fantasy", "2015-07-10", "", "", "te", 8.0, 7900),
    (38, "Mahanati", "The life and career of celebrated Indian actor Savitri unfolds through the memories of those who knew her.", "Drama,History", "2018-05-09", "", "", "te", 8.4, 4700),
    (39, "Drishyam", "A resourceful father tries to protect his family after an unexpected event brings the police to their door.", "Thriller,Crime,Drama", "2013-12-19", "", "", "ml", 8.2, 6800),
    (40, "Premam", "A young man's experiences of love at three different stages of his life shape the person he becomes.", "Romance,Comedy,Drama", "2015-05-29", "", "", "ml", 8.3, 5700),
    (41, "Kumbalangi Nights", "Four brothers with very different personalities find their way toward understanding and belonging.", "Drama,Family", "2019-02-07", "", "", "ml", 8.5, 5100),
    (42, "Manjummel Boys", "A group of friends on a trip face a perilous rescue when one of them goes missing in a cavern.", "Thriller,Adventure,Drama", "2024-02-22", "", "", "ml", 8.2, 7600),
    (43, "3 Idiots", "Three engineering students challenge convention, follow their curiosity, and search for a missing friend.", "Comedy,Drama", "2009-12-25", "", "", "hi", 8.4, 8500),
    (44, "Dangal", "A former wrestler trains his daughters to compete in the sport against expectations and convention.", "Drama,Sport", "2016-12-23", "", "", "hi", 8.3, 7300),
    (45, "Taare Zameen Par", "A teacher helps a young student whose struggles at school hide a remarkable creative gift.", "Drama,Family", "2007-12-21", "", "", "hi", 8.3, 5900),
    (46, "Andhadhun", "A pianist's account of a crime draws him into a dangerous mystery where appearances keep changing.", "Thriller,Crime,Comedy", "2018-10-05", "", "", "hi", 8.2, 7000),
    (47, "Kantara", "A village guardian becomes caught in a conflict between its people, local power, and ancient traditions.", "Thriller,Drama,Fantasy", "2022-09-30", "", "", "kn", 8.2, 7100),
    (48, "K.G.F: Chapter 1", "A young man rises through the underworld of a gold-mining empire while pursuing a promise from his past.", "Action,Crime,Drama", "2018-12-21", "", "", "kn", 8.2, 7400),
    (49, "777 Charlie", "A solitary factory worker's life takes a new direction after an energetic dog finds its way into his home.", "Adventure,Drama,Comedy", "2022-06-10", "", "", "kn", 8.0, 5600),
    (50, "Sita Ramam", "A soldier's unanswered letters lead a young woman to uncover a moving love story from the past.", "Romance,Drama", "2022-08-05", "", "", "te", 8.0, 6100),
    (51, "Sairat", "Two teenagers from different social backgrounds fall in love and confront the prejudice around them.", "Romance,Drama", "2016-04-29", "", "", "mr", 8.2, 4300),
    (52, "Pather Panchali", "A boy grows up in a rural Bengali family facing hardship, change, and the small wonders of everyday life.", "Drama", "1955-08-26", "", "", "bn", 8.2, 3900),
]

# Each cohort has a clear taste, while the shared first six titles create
# overlap that makes user-to-user similarity meaningful in a fresh install.
USER_RATINGS = [
    [5, 5, 4, 0, 4, 0, 0, 5, 0, 0, 0, 0, 4, 0, 5, 0, 0, 0, 0, 0, 0, 0, 0, 5, 0, 0, 0, 4, 0, 0],
    [5, 4, 5, 0, 5, 0, 0, 4, 0, 0, 0, 0, 5, 0, 4, 0, 0, 0, 0, 0, 0, 0, 0, 5, 0, 0, 0, 4, 0, 0],
    [4, 5, 4, 0, 4, 0, 0, 5, 0, 0, 0, 0, 5, 0, 5, 0, 0, 0, 0, 0, 0, 0, 0, 5, 0, 0, 0, 5, 0, 0],
    [5, 4, 5, 0, 4, 0, 0, 5, 0, 0, 0, 0, 4, 0, 4, 0, 0, 0, 0, 0, 0, 0, 0, 4, 0, 0, 0, 4, 0, 0],
    [4, 5, 4, 0, 5, 0, 0, 4, 0, 0, 0, 0, 4, 0, 5, 0, 0, 0, 0, 0, 0, 0, 0, 5, 0, 0, 0, 5, 0, 0],
    [0, 0, 0, 5, 0, 5, 4, 0, 0, 5, 0, 0, 0, 5, 0, 0, 5, 0, 5, 0, 5, 0, 0, 0, 5, 0, 0, 0, 0, 4],
    [0, 0, 0, 4, 0, 5, 5, 0, 0, 4, 0, 0, 0, 5, 0, 0, 5, 0, 5, 0, 4, 0, 0, 0, 4, 0, 0, 0, 0, 5],
    [0, 0, 0, 5, 0, 4, 5, 0, 0, 5, 0, 0, 0, 4, 0, 0, 4, 0, 5, 0, 5, 0, 0, 0, 5, 0, 0, 0, 0, 4],
    [0, 0, 0, 4, 0, 5, 4, 0, 0, 5, 0, 0, 0, 5, 0, 0, 5, 0, 4, 0, 5, 0, 0, 0, 5, 0, 0, 0, 0, 5],
    [0, 0, 0, 5, 0, 4, 5, 0, 0, 4, 0, 0, 0, 5, 0, 0, 4, 0, 5, 0, 5, 0, 0, 0, 4, 0, 0, 0, 0, 5],
    [0, 0, 5, 0, 0, 0, 0, 5, 5, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 5, 0, 0, 0, 4, 0, 0, 5, 0, 5, 0],
    [0, 0, 4, 0, 0, 0, 0, 5, 4, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 5, 0, 0, 0, 4, 0, 0, 5, 0, 4, 0],
    [0, 0, 5, 0, 0, 0, 0, 4, 5, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 4, 0, 0, 0, 5, 0, 0, 4, 0, 5, 0],
    [0, 0, 4, 0, 0, 0, 0, 5, 5, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 5, 0, 0, 0, 4, 0, 0, 4, 0, 5, 0],
    [0, 0, 5, 0, 0, 0, 0, 4, 4, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 5, 0, 0, 0, 5, 0, 0, 5, 0, 4, 0],
    [0, 0, 0, 0, 5, 0, 0, 0, 0, 0, 5, 5, 0, 0, 0, 5, 0, 4, 0, 0, 0, 0, 5, 0, 0, 0, 4, 0, 0, 0],
    [0, 0, 0, 0, 4, 0, 0, 0, 0, 0, 5, 5, 0, 0, 0, 4, 0, 5, 0, 0, 0, 0, 4, 0, 0, 0, 5, 0, 0, 0],
    [0, 0, 0, 0, 5, 0, 0, 0, 0, 0, 4, 5, 0, 0, 0, 5, 0, 4, 0, 0, 0, 0, 5, 0, 0, 0, 4, 0, 0, 0],
    [0, 0, 0, 0, 4, 0, 0, 0, 0, 0, 5, 4, 0, 0, 0, 5, 0, 5, 0, 0, 0, 0, 4, 0, 0, 0, 5, 0, 0, 0],
    [0, 0, 0, 0, 5, 0, 0, 0, 0, 0, 4, 5, 0, 0, 0, 4, 0, 5, 0, 0, 0, 0, 5, 0, 0, 0, 4, 0, 0, 0],
]

# Stable taste cohorts give the additional catalog usable, cross-language rating
# overlap while keeping the seeded ratings reproducible on existing databases.
INDIAN_RATING_PATTERNS = [
    [4, 0, 4, 5, 5, 5, 5, 0, 4, 0, 0, 3, 4, 5, 0, 4, 4, 5, 3, 0, 0, 5],
    [5, 5, 0, 4, 3, 4, 4, 5, 4, 5, 5, 4, 5, 4, 5, 0, 0, 0, 4, 5, 5, 0],
    [0, 0, 5, 4, 5, 5, 4, 4, 5, 0, 3, 5, 4, 0, 0, 5, 5, 5, 4, 0, 0, 4],
    [5, 4, 5, 5, 4, 4, 4, 5, 5, 4, 5, 5, 5, 4, 5, 4, 4, 3, 5, 5, 5, 5],
]


def initialize_database(db_path=DB_PATH):
    """Create the schema and add deterministic catalog/demo data without overwrites."""
    db_path = Path(db_path)
    db_path.parent.mkdir(parents=True, exist_ok=True)
    connection = sqlite3.connect(db_path)
    connection.execute("PRAGMA foreign_keys = ON")
    connection.executescript(
        """
        CREATE TABLE IF NOT EXISTS users (
            user_id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT NOT NULL,
            email TEXT NOT NULL UNIQUE COLLATE NOCASE,
            password_hash TEXT NOT NULL,
            created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
        );
        CREATE TABLE IF NOT EXISTS movies (
            movie_id INTEGER PRIMARY KEY,
            title TEXT NOT NULL,
            description TEXT NOT NULL,
            genre TEXT NOT NULL,
            release_date TEXT NOT NULL,
            poster_path TEXT NOT NULL,
            backdrop_path TEXT NOT NULL,
            language TEXT NOT NULL,
            vote_average REAL NOT NULL,
            popularity REAL NOT NULL
        );
        CREATE TABLE IF NOT EXISTS ratings (
            rating_id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL REFERENCES users(user_id) ON DELETE CASCADE,
            movie_id INTEGER NOT NULL REFERENCES movies(movie_id) ON DELETE CASCADE,
            rating REAL NOT NULL CHECK (rating >= 1 AND rating <= 5),
            created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
            UNIQUE(user_id, movie_id)
        );
        CREATE TABLE IF NOT EXISTS watchlist (
            watchlist_id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL REFERENCES users(user_id) ON DELETE CASCADE,
            movie_id INTEGER NOT NULL REFERENCES movies(movie_id) ON DELETE CASCADE,
            created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
            UNIQUE(user_id, movie_id)
        );
        CREATE TABLE IF NOT EXISTS user_preferences (
            preference_id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL UNIQUE REFERENCES users(user_id) ON DELETE CASCADE,
            preferred_genres TEXT NOT NULL DEFAULT '[]'
        );
        CREATE TABLE IF NOT EXISTS recently_viewed (
            user_id INTEGER NOT NULL REFERENCES users(user_id) ON DELETE CASCADE,
            movie_id INTEGER NOT NULL REFERENCES movies(movie_id) ON DELETE CASCADE,
            viewed_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
            PRIMARY KEY(user_id, movie_id)
        );
        """
    )
    connection.executemany(
        """INSERT OR IGNORE INTO movies
        (movie_id,title,description,genre,release_date,poster_path,backdrop_path,language,vote_average,popularity)
        VALUES (?,?,?,?,?,?,?,?,?,?)""",
        MOVIES,
    )
    for index in range(1, 21):
        username = "cinephile{:02d}".format(index)
        email = "{}@demo.thirai.app".format(username)
        user = connection.execute("SELECT user_id FROM users WHERE email=? COLLATE NOCASE", (email,)).fetchone()
        if user:
            user_id = user[0]
        else:
            cursor = connection.execute(
                "INSERT INTO users (username,email,password_hash) VALUES (?,?,?)",
                (username, email, generate_password_hash("thirai-demo")),
            )
            user_id = cursor.lastrowid
        connection.execute(
            """INSERT OR IGNORE INTO user_preferences (user_id,preferred_genres)
               VALUES (?,?)""",
            (user_id, '["Sci-Fi","Drama","Adventure"]' if index <= 5 else '["Comedy","Animation","Romance"]'),
        )
        indian_ratings = INDIAN_RATING_PATTERNS[(index - 1) // 5]
        for movie_id, rating in enumerate(USER_RATINGS[index - 1], start=1):
            if rating:
                connection.execute(
                    "INSERT OR IGNORE INTO ratings (user_id,movie_id,rating) VALUES (?,?,?)",
                    (user_id, movie_id, rating),
                )
        for offset, rating in enumerate(indian_ratings, start=31):
            if rating:
                connection.execute(
                    "INSERT OR IGNORE INTO ratings (user_id,movie_id,rating) VALUES (?,?,?)",
                    (user_id, offset, rating),
                )
    connection.commit()
    connection.close()


if __name__ == "__main__":
    initialize_database()
    print("THIRAI demo database ready at {}".format(DB_PATH))
