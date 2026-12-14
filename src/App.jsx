import { useCallback, useEffect, useMemo, useState } from "react";
import { Link, NavLink, Route, Routes, useLocation, useNavigate, useParams, useSearchParams } from "react-router-dom";
import { AnimatePresence, motion } from "framer-motion";
import {
  ArrowDown, ArrowLeft, ArrowRight, Bookmark, Check, ChevronDown, Clapperboard,
  Compass, Film, Heart, Info, LogIn, Menu, Play, Search, Sparkles, Star,
  TrendingUp, UserRound, X,
} from "lucide-react";

const api = async (path, options = {}) => {
  const response = await fetch(`/api${path}`, {
    credentials: "include",
    headers: { "Content-Type": "application/json", ...(options.headers || {}) },
    ...options,
  });
  const body = await response.json();
  if (!response.ok) throw new Error(body.error || "Something went wrong. Please try again.");
  return body;
};

const posterUrl = (path, size = "w500") => path?.startsWith("http") ? path : `https://image.tmdb.org/t/p/${size}${path}`;
const moods = [
  { label: "Mind-bending", genre: "Sci-Fi", icon: "◉" },
  { label: "Need a laugh", genre: "Comedy", icon: "☻" },
  { label: "Big feelings", genre: "Drama", icon: "♡" },
  { label: "On the edge", genre: "Thriller", icon: "⌁" },
  { label: "A little magic", genre: "Fantasy", icon: "✧" },
];

function Logo({ small = false }) {
  return <Link className={`brand ${small ? "brand-small" : ""}`} to="/" aria-label="THIRAI home">
    <span className="brand-mark"><span /></span>
    <span className="brand-word">THIRAI<small>திரை</small></span>
  </Link>;
}

function Poster({ movie, className = "" }) {
  const [failed, setFailed] = useState(false);
  return <div className={`poster ${className}`}>
    {movie.poster_path && !failed && <img src={posterUrl(movie.poster_path)} alt={`${movie.title} poster`} loading="lazy" onError={() => setFailed(true)} />}
    {(!movie.poster_path || failed) && <div className="poster-fallback"><Film size={24} /><span>{movie.title}</span></div>}
  </div>;
}

function MovieCard({ movie, index = 0, onRated, onWatchlistChanged, compact = false }) {
  const [rating, setRating] = useState(movie.user_rating || 0);
  const [saved, setSaved] = useState(false);
  const [busy, setBusy] = useState(false);
  const [notice, setNotice] = useState("");
  const genres = movie.genres || [];
  async function toggleWatchlist(event) {
    event.preventDefault();
    event.stopPropagation();
    setBusy(true);
    try {
      const current = await api("/watchlist");
      const isSaved = current.items.some((item) => item.movie_id === movie.movie_id);
      if (isSaved) await api(`/watchlist/${movie.movie_id}`, { method: "DELETE" });
      else await api("/watchlist", { method: "POST", body: JSON.stringify({ movie_id: movie.movie_id }) });
      setSaved(!isSaved);
      setNotice(isSaved ? "Removed from watchlist" : "Added to watchlist");
      onWatchlistChanged?.();
    } catch (error) { setNotice(error.message); }
    finally { setBusy(false); window.setTimeout(() => setNotice(""), 2200); }
  }
  async function rate(value) {
    try {
      await api("/ratings", { method: "POST", body: JSON.stringify({ movie_id: movie.movie_id, rating: value }) });
      setRating(value);
      onRated?.();
      setNotice("Rating saved · recommendations updated");
    } catch (error) { setNotice(error.message); }
    window.setTimeout(() => setNotice(""), 2400);
  }
  return <motion.article className={`movie-card ${compact ? "movie-card-compact" : ""}`} initial={{ opacity: 0, y: 14 }} animate={{ opacity: 1, y: 0 }} transition={{ delay: Math.min(index * .035, .3) }}>
    <Link to={`/movie/${movie.movie_id}`} className="poster-link" aria-label={`View ${movie.title}`}>
      <Poster movie={movie} />
      <div className="poster-shade" />
      <span className="poster-rating"><Star size={12} fill="currentColor" /> {Number(movie.vote_average || 0).toFixed(1)}</span>
      <button className={`save-button ${saved ? "saved" : ""}`} onClick={toggleWatchlist} disabled={busy} aria-label={saved ? "Remove from watchlist" : "Add to watchlist"}><Bookmark size={16} fill={saved ? "currentColor" : "none"} /></button>
      <span className="poster-hover"><Play size={16} fill="currentColor" /> Discover</span>
    </Link>
    <div className="card-copy">
      <Link to={`/movie/${movie.movie_id}`} className="movie-title">{movie.title}</Link>
      <div className="movie-meta"><span>{movie.release_date?.slice(0, 4)}</span><i /> <span>{genres.slice(0, 2).join(" · ")}</span></div>
      {movie.predicted_rating != null && <div className="prediction-note"><span><Sparkles size={11} /> THIRAI PREDICTS <b>{Number(movie.predicted_rating).toFixed(1)} / 5</b></span><p>{movie.reason}</p></div>}
      {!compact && <div className="card-stars" aria-label="Rate this movie">
        <span className="rate-label">{rating ? "YOUR RATING" : "QUICK RATE"}</span>
        <div>{[1, 2, 3, 4, 5].map((value) => <button key={value} onClick={() => rate(value)} title={`Rate ${value} stars`} className={value <= rating ? "active" : ""}><Star size={14} fill={value <= rating ? "currentColor" : "none"} /></button>)}</div>
      </div>}
      {notice && <span className="card-notice">{notice}</span>}
    </div>
  </motion.article>;
}

function MovieRow({ title, eyebrow, movies = [], action, onRated, variant = "" }) {
  if (!movies.length) return null;
  return <section className={`content-section ${variant}`}>
    <div className="section-heading">
      <div><p className="eyebrow">{eyebrow}</p><h2>{title}</h2></div>
      {action && <Link to={action.to} className="text-link">{action.label}<ArrowRight size={15} /></Link>}
    </div>
    <div className="movie-grid">{movies.map((movie, index) => <MovieCard key={movie.movie_id} movie={movie} index={index} onRated={onRated} compact={variant === "compact"} />)}</div>
  </section>;
}

function Header({ user, onLogout }) {
  const [open, setOpen] = useState(false);
  const [scrolled, setScrolled] = useState(false);
  useEffect(() => {
    const scroll = () => setScrolled(window.scrollY > 24);
    window.addEventListener("scroll", scroll);
    return () => window.removeEventListener("scroll", scroll);
  }, []);
  const links = [["Explore", "/explore"], ["For you", "/recommendations"], ["Movie lab", "/movie-lab"], ["How it works", "/about-ai"]];
  return <header className={`site-header ${scrolled ? "header-scrolled" : ""}`}>
    <div className="nav-wrap">
      <Logo />
      <nav className={open ? "nav-open" : ""}>
        {links.map(([label, to]) => <NavLink key={to} to={to} onClick={() => setOpen(false)}>{label}</NavLink>)}
      </nav>
      <div className="nav-actions">
        <Link className="nav-search" to="/explore" aria-label="Search movies"><Search size={18} /></Link>
        {user ? <div className="user-nav">
          <Link to="/profile" className="avatar">{user.username?.slice(0, 1).toUpperCase()}</Link>
          <button className="logout-button" onClick={onLogout}>Sign out</button>
        </div> : <Link to="/login" className="button button-outline button-small"><LogIn size={15} /> Sign in</Link>}
        <button className="menu-toggle" onClick={() => setOpen(!open)} aria-label="Toggle navigation">{open ? <X /> : <Menu />}</button>
      </div>
    </div>
  </header>;
}

function Hero({ featured }) {
  const movie = featured || { title: "Interstellar", description: "The next great adventure is not on this planet.", backdrop_path: "/xJHokMbljvjADYdit5fK5VQsXEG.jpg", movie_id: 2, genres: ["Sci-Fi", "Adventure"] };
  return <section className="hero">
    <div className="hero-backdrop" style={{ backgroundImage: `url("${posterUrl(movie.backdrop_path, "original")}")` }} />
    <div className="hero-vignette" />
    <div className="hero-content">
      <div className="hero-kicker"><span className="live-dot" /> YOUR NEXT FAVORITE IS WAITING</div>
      <p className="hero-overline">DISCOVER YOUR KIND OF CINEMA</p>
      <h1>Not just movies.<br /><span>Movies that match you.</span></h1>
      <p className="hero-desc">A better kind of movie night starts with a better kind of recommendation. Find stories that feel like they were picked just for you.</p>
      <div className="hero-cta"><Link to="/explore" className="button button-primary">Explore movies <ArrowRight size={17} /></Link>
        <Link to="/recommendations" className="button button-glass"><Sparkles size={16} /> Find my next watch</Link></div>
      <div className="hero-movie-note"><span className="note-line" /><div><b>TONIGHT'S SPOTLIGHT</b><span>{movie.title} <i>·</i> {movie.genres?.slice(0, 2).join(" / ")}</span></div></div>
    </div>
    <div className="hero-side-note">A LITTLE LESS SCROLLING. A LOT MORE FEELING.</div>
    <div className="hero-bottom"><span>01 — 04</span><span className="hero-progress"><i /></span><span>CURATED FOR THE CURIOUS</span></div>
  </section>;
}

function Home({ user, onRated }) {
  const [groups, setGroups] = useState({ trending: [], popular: [], top: [] });
  useEffect(() => {
    Promise.all([
      api("/movies?sort=popular&limit=8"),
      api("/movies?sort=newest&limit=8"),
      api("/movies?sort=rating&limit=8"),
    ]).then(([popular, trending, top]) => setGroups({ trending: trending.items, popular: popular.items, top: top.items }))
      .catch(console.error);
  }, []);
  return <>
    <Hero featured={groups.popular[0]} />
    <main>
      <div className="welcome-strip"><span>GOOD STORIES, BETTER DISCOVERED.</span><span className="strip-line" /><span><Sparkles size={14} /> A LITTLE MAGIC, POWERED BY YOUR TASTE</span></div>
      <MovieRow title="Right now, everyone's watching" eyebrow="THE CURRENT CUT" movies={groups.popular} action={{ to: "/explore", label: "See all movies" }} onRated={onRated} />
      <MoodSection />
      {user && <RecommendationsPreview user={user} onRated={onRated} />}
      <HiddenGemsPreview />
      <MovieLabPreview />
      <MovieRow title="Fresh frames" eyebrow="NEW TO THE REEL" movies={groups.trending} action={{ to: "/explore?sort=newest", label: "Explore new releases" }} onRated={onRated} variant="compact" />
      <div className="about-banner">
        <div className="about-orb orb-one" /><div className="about-orb orb-two" />
        <div><p className="eyebrow">A LITTLE ABOUT OUR ALGORITHM</p><h2>Good taste finds<br /><span>good company.</span></h2>
          <p>THIRAI looks for movie fans who see stories the way you do — then surfaces the films they loved that you haven't found yet.</p>
          <Link to="/about-ai" className="button button-outline">Meet the matchmaker <ArrowRight size={16} /></Link></div>
        <div className="about-stamp"><span>BUILT ON</span><b>SHARED<br />TASTE</b><span>NOT GUESSWORK</span></div>
      </div>
      <MovieRow title="The ones that stay with you" eyebrow="TIMELESS, BY THE NUMBERS" movies={groups.top} action={{ to: "/explore?sort=rating", label: "See top rated" }} onRated={onRated} />
    </main>
  </>;
}

function MoodSection() {
  const navigate = useNavigate();
  return <section className="mood-section">
    <div className="section-heading"><div><p className="eyebrow">PICK A FEELING, FIND A FILM</p><h2>What's your mood tonight?</h2></div></div>
    <div className="mood-list">{moods.map((mood, index) => <button key={mood.label} className={`mood-card mood-${index}`} onClick={() => navigate(`/explore?genre=${encodeURIComponent(mood.genre)}`)}>
      <span className="mood-icon">{mood.icon}</span><span>{mood.label}</span><ArrowRight size={16} /></button>)}</div>
  </section>;
}

function HiddenGemsPreview() {
  const [gems, setGems] = useState([]);
  useEffect(() => {
    api("/movies?sort=rating&limit=50").then((data) => setGems(
      data.items.filter((movie) => movie.popularity <= 2800 && movie.vote_average >= 7.5).slice(0, 4),
    )).catch(() => {});
  }, []);
  return gems.length ? <MovieRow title="A little off the beaten reel" eyebrow="HIDDEN GEMS · HIGHLY LOVED, LESS DISCOVERED" movies={gems} action={{ to: "/movie-lab", label: "Find a hidden gem" }} variant="compact" /> : null;
}

function MovieLabPreview() {
  return <section className="lab-preview"><div><p className="eyebrow">A SIDE QUEST FOR YOUR NEXT MOVIE NIGHT</p><h2>Curious about your<br /><span>movie personality?</span></h2></div><Link to="/movie-lab" className="button button-outline">Enter the movie lab <ArrowRight size={16} /></Link><div className="lab-preview-orb" /></section>;
}

function RecommendationsPreview({ user, onRated }) {
  const [data, setData] = useState(null);
  useEffect(() => { api("/recommendations?limit=4").then(setData).catch(() => {}); }, [user]);
  if (!data?.items?.length) return null;
  return <section className="content-section recommendation-preview">
    <div className="section-heading"><div><p className="eyebrow">A LITTLE MORE YOU, {user.username?.toUpperCase()}</p><h2>Your next great watch</h2></div><Link to="/recommendations" className="text-link">All your picks <ArrowRight size={15} /></Link></div>
    <div className="recommendation-callout"><Sparkles size={15} /> {data.message}</div>
    <div className="movie-grid">{data.items.map((movie, index) => <MovieCard key={movie.movie_id} movie={movie} index={index} onRated={onRated} />)}</div>
  </section>;
}

function Explore({ user, onRated }) {
  const [searchParams, setSearchParams] = useSearchParams();
  const [movies, setMovies] = useState([]);
  const [total, setTotal] = useState(0);
  const [genres, setGenres] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const query = searchParams.get("q") || "";
  const genre = searchParams.get("genre") || "";
  const sort = searchParams.get("sort") || "popular";
  const [localQuery, setLocalQuery] = useState(query);
  useEffect(() => { api("/genres").then((data) => setGenres(data.items)).catch(() => {}); }, []);
  useEffect(() => {
    setLoading(true);
    const values = new URLSearchParams({ page: "1", limit: "50", sort });
    if (query) values.set("search", query);
    if (genre) values.set("genre", genre);
    if (searchParams.get("language")) values.set("language", searchParams.get("language"));
    if (searchParams.get("year")) values.set("year", searchParams.get("year"));
    if (searchParams.get("rating")) values.set("min_rating", searchParams.get("rating"));
    api(`/movies?${values}`).then((data) => { setMovies(data.items); setTotal(data.total); setError(""); })
      .catch((e) => setError(e.message)).finally(() => setLoading(false));
  }, [query, genre, sort, searchParams]);
  function update(key, value) {
    const next = new URLSearchParams(searchParams);
    if (value) next.set(key, value); else next.delete(key);
    setSearchParams(next);
  }
  return <main className="page-shell">
    <div className="page-intro"><p className="eyebrow">THE WHOLE WIDE REEL</p><h1>Find your <span>next thing.</span></h1><p>Big feelings, obscure gems, all-time favorites. It's all in here.</p></div>
    <div className="search-bar"><Search size={19} /><input value={localQuery} onChange={(e) => setLocalQuery(e.target.value)} onKeyDown={(e) => e.key === "Enter" && update("q", localQuery)} placeholder="Search a title, a feeling, a Friday night..." aria-label="Search movies" /><button onClick={() => update("q", localQuery)}>Search <ArrowRight size={15} /></button></div>
    <div className="filter-row">
      <select value={genre} onChange={(e) => update("genre", e.target.value)} aria-label="Filter by genre"><option value="">All genres</option>{genres.map((item) => <option key={item}>{item}</option>)}</select>
      <select value={searchParams.get("language") || ""} onChange={(e) => update("language", e.target.value)} aria-label="Filter by language"><option value="">All languages</option><option value="en">English</option><option value="ta">Tamil</option><option value="te">Telugu</option><option value="ml">Malayalam</option><option value="hi">Hindi</option><option value="kn">Kannada</option><option value="mr">Marathi</option><option value="bn">Bengali</option><option value="ja">Japanese</option><option value="ko">Korean</option><option value="fr">French</option></select>
      <input className="year-filter" value={searchParams.get("year") || ""} onChange={(e) => update("year", e.target.value.replace(/\D/g, "").slice(0, 4))} placeholder="Year" aria-label="Filter by release year" />
      <select value={searchParams.get("rating") || ""} onChange={(e) => update("rating", e.target.value)} aria-label="Minimum rating"><option value="">Any rating</option><option value="7">7+ audience score</option><option value="8">8+ audience score</option></select>
      <select value={sort} onChange={(e) => update("sort", e.target.value)} aria-label="Sort movies"><option value="popular">Most popular</option><option value="newest">Recently released</option><option value="rating">Highest rated</option></select>
    </div>
    <div className="results-caption"><span>{loading ? "Finding your films..." : `${total} films in the frame`}</span>{genre && <button className="clear-filter" onClick={() => update("genre", "")}>{genre} <X size={13} /></button>}</div>
    {error && <div className="notice-box">{error}</div>}
    {loading ? <div className="loading-state"><div className="spinner" /> Setting the scene...</div> : movies.length ? <div className="movie-grid explore-grid">{movies.map((movie, index) => <MovieCard key={movie.movie_id} movie={movie} index={index} onRated={onRated} />)}</div> : <div className="empty-state"><Film /><h3>No movies in this frame.</h3><p>Try a different title or loosen up those filters.</p><button className="button button-outline" onClick={() => setSearchParams({})}>Clear filters</button></div>}
  </main>;
}

function Recommendations({ user, onRated, refreshKey }) {
  const [data, setData] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [refresh, setRefresh] = useState(0);
  useEffect(() => {
    setLoading(true);
    api("/recommendations?limit=18").then(setData).catch((e) => setError(e.message)).finally(() => setLoading(false));
  }, [user, refresh, refreshKey]);
  if (!user) return <AuthGate title="Your taste, your picks." />;
  return <main className="page-shell">
    <div className="recommend-head"><div className="page-intro"><p className="eyebrow"><Sparkles size={13} /> YOUR PERSONAL CUT</p><h1>Picked for <span>you.</span></h1><p>Stories loved by people whose taste feels a little like yours.</p></div><button className="button button-outline" onClick={() => setRefresh(refresh + 1)}><Sparkles size={15} /> Refresh picks</button></div>
    {data && <div className={`algorithm-banner ${data.mode === "popularity" ? "fallback-banner" : ""}`}><div className="algorithm-icon"><Sparkles size={17} /></div><div><b>{data.mode === "popularity" ? "A good place to start" : "Your taste has found its people"}</b><span>{data.message}</span></div><span className="algorithm-chip">{data.mode === "popularity" ? "POPULARITY FALLBACK" : "USER-BASED CF"}</span></div>}
    {error && <div className="notice-box">{error}</div>}
    {loading ? <div className="loading-state"><div className="spinner" /> Finding your people...</div> : data?.items?.length ? <>
      {data.mode === "popularity" && <div className="cold-start-note"><Info size={16} /><span>Rate at least <b>3 movies</b> to unlock personalized, similarity-based picks. Your ratings power every recommendation.</span><Link to="/explore">Rate movies <ArrowRight size={14} /></Link></div>}
      <div className="movie-grid explore-grid">{data.items.map((movie, index) => <MovieCard key={movie.movie_id} movie={movie} index={index} onRated={onRated} />)}</div>
    </> : <div className="empty-state"><Sparkles /><h3>You've seen the whole reel.</h3><p>Rate more titles or check back when new films join.</p></div>}
  </main>;
}

function MovieDetail({ user, onRated }) {
  const { id } = useParams();
  const navigate = useNavigate();
  const [movie, setMovie] = useState(null);
  const [error, setError] = useState("");
  const [rating, setRating] = useState(null);
  const [saved, setSaved] = useState(false);
  useEffect(() => { setMovie(null); api(`/movies/${id}`).then((item) => { setMovie(item); setRating(item.user_rating); }).catch((e) => setError(e.message)); }, [id]);
  useEffect(() => {
    if (user) api("/watchlist").then((data) => setSaved(data.items.some((item) => item.movie_id === Number(id)))).catch((e) => setError(e.message));
  }, [id, user]);
  async function saveRating(value) {
    try { await api("/ratings", { method: "POST", body: JSON.stringify({ movie_id: movie.movie_id, rating: value }) }); setRating(value); onRated(); }
    catch (e) { setError(e.message); }
  }
  async function toggleWatchlist() {
    try {
      const current = await api("/watchlist");
      const isSaved = current.items.some((item) => item.movie_id === movie.movie_id);
      if (isSaved) await api(`/watchlist/${movie.movie_id}`, { method: "DELETE" });
      else await api("/watchlist", { method: "POST", body: JSON.stringify({ movie_id: movie.movie_id }) });
      setSaved(!isSaved);
    } catch (e) { setError(e.message); }
  }
  if (error && !movie) return <main className="page-shell"><div className="notice-box">{error}</div><button onClick={() => navigate(-1)} className="text-link"><ArrowLeft /> Back</button></main>;
  if (!movie) return <div className="loading-state detail-loading"><div className="spinner" /> The opening credits...</div>;
  return <main className="detail-page">
    <div className="detail-backdrop" style={{ backgroundImage: `url("${posterUrl(movie.backdrop_path, "original")}")` }} /><div className="detail-scrim" />
    <div className="detail-content"><button className="back-link" onClick={() => navigate(-1)}><ArrowLeft size={16} /> Back to browsing</button>
      <div className="detail-layout"><Poster movie={movie} className="detail-poster" /><div className="detail-copy">
        <p className="eyebrow">{movie.genres?.join(" · ")}</p><h1>{movie.title}</h1>
        <div className="detail-stats"><span><Star size={16} fill="currentColor" /> {movie.vote_average.toFixed(1)} <small>COMMUNITY</small></span><i /><span>{movie.release_date}</span><i /><span>{movie.language?.toUpperCase()}</span></div>
        <p className="detail-overview">{movie.description}</p>
        <div className="detail-actions"><button className="button button-primary" onClick={toggleWatchlist}><Bookmark size={16} fill={saved ? "currentColor" : "none"} /> {saved ? "In your watchlist" : "Add to watchlist"}</button><span className="detail-rating">Your rating <span>{[1, 2, 3, 4, 5].map((value) => <button key={value} onClick={() => saveRating(value)} aria-label={`Rate ${value}`} className={value <= (rating || 0) ? "active" : ""}><Star size={19} fill={value <= (rating || 0) ? "currentColor" : "none"} /></button>)}</span></span></div>
        {error && <div className="notice-box">{error}</div>}
        <div className="detail-footnote"><Clapperboard size={15} /> A THIRAI pick from the local movie collection.</div>
      </div></div></div>
  </main>;
}

function Watchlist({ user }) {
  const [items, setItems] = useState([]);
  const [error, setError] = useState("");
  const load = useCallback(() => api("/watchlist").then((data) => setItems(data.items)).catch((e) => setError(e.message)), []);
  useEffect(() => { if (user) load(); }, [user, load]);
  if (!user) return <AuthGate title="Keep your watchlist close." />;
  return <main className="page-shell"><div className="page-intro"><p className="eyebrow">YOUR LITTLE BLACK BOOK</p><h1>Saved for <span>later.</span></h1><p>All the stories you mean to get around to.</p></div>
    {error && <div className="notice-box">{error}</div>}
    {items.length ? <div className="movie-grid explore-grid">{items.map((movie, index) => <MovieCard key={movie.movie_id} movie={movie} index={index} onWatchlistChanged={load} />)}</div> : <div className="empty-state"><Bookmark /><h3>Your next movie night starts here.</h3><p>Save a film while exploring and it will be waiting right here.</p><Link className="button button-primary" to="/explore">Browse the collection <ArrowRight size={16} /></Link></div>}
  </main>;
}

function Profile({ user }) {
  const [profile, setProfile] = useState(null);
  const [genres, setGenres] = useState([]);
  const [allGenres, setAllGenres] = useState([]);
  const [message, setMessage] = useState("");
  useEffect(() => {
    if (!user) return;
    api("/profile").then((data) => { setProfile(data); setGenres(data.genres); });
    api("/genres").then((data) => setAllGenres(data.items));
  }, [user]);
  if (!user) return <AuthGate title="Your movie universe." />;
  async function savePreferences() {
    try { await api("/profile/preferences", { method: "PUT", body: JSON.stringify({ genres }) }); setMessage("Your taste profile is updated."); }
    catch (e) { setMessage(e.message); }
    setTimeout(() => setMessage(""), 3000);
  }
  return <main className="page-shell profile-shell"><div className="profile-hero"><div className="profile-avatar">{user.username?.slice(0, 1).toUpperCase()}</div><div><p className="eyebrow">YOUR THIRAI PROFILE</p><h1>Hey, {user.username}.</h1><p>Your next favorite is one good match away.</p></div></div>
    <section className="profile-panel"><div className="section-heading"><div><p className="eyebrow">YOUR TASTE, IN A NUTSHELL</p><h2>Genres you gravitate to</h2></div><button className="button button-outline button-small" onClick={savePreferences}>Save taste</button></div>
      <div className="genre-pills">{allGenres.map((genre) => <button key={genre} onClick={() => setGenres(genres.includes(genre) ? genres.filter((g) => g !== genre) : [...genres, genre])} className={genres.includes(genre) ? "selected" : ""}>{genres.includes(genre) && <Check size={13} />}{genre}</button>)}</div>{message && <p className="inline-message">{message}</p>}
    </section>
    {profile && <><MovieRow title="The films you've rated" eyebrow={`${profile.ratings.length} LITTLE OPINIONS, ALL YOURS`} movies={profile.ratings} variant="compact" />
      <MovieRow title="Back where you left off" eyebrow="RECENTLY ON YOUR SCREEN" movies={profile.recently_viewed} variant="compact" /></>}
  </main>;
}

function AboutAI() {
  return <main className="page-shell article-shell">
    <div className="page-intro"><p className="eyebrow"><Sparkles size={13} /> THE THIRAI MATCHMAKER</p><h1>Good taste is <span>shared.</span></h1><p>A small, transparent look at the math behind your next movie night.</p></div>
    <div className="article-hero"><div className="matrix-art"><span>4.5</span><span>·</span><span>5.0</span><span>3.0</span><span>4.0</span><span>·</span><span>·</span><span>4.5</span><span>5.0</span></div><div><p className="eyebrow">THE SHORT VERSION</p><h2>People like you<br />liked this.</h2><p>THIRAI uses user-based collaborative filtering. It finds viewers who rated some of the same movies you did, measures how closely your ratings line up, then predicts how you might rate movies they enjoyed.</p></div></div>
    <div className="concept-grid">
      <article><span className="concept-number">01</span><h3>The rating matrix</h3><p>Rows are viewers. Columns are movies. A cell is a rating — or empty if that viewer hasn't seen that film. Missing ratings stay missing; they are never treated as zero.</p><div className="mini-matrix"><b>VIEWER / FILM</b><b>INCEPTION</b><b>COCO</b><b>YOU</b><span>5 ★</span><span>—</span><span>SIMILAR</span><span>4 ★</span><span>5 ★</span></div></article>
      <article><span className="concept-number">02</span><h3>Finding your people</h3><p>Cosine similarity compares two viewers only across films both have rated. A score closer to 1 means their rating patterns point in a similar direction.</p><div className="formula">similarity = <span>A · B</span><i>‾‾‾‾‾‾‾</i><span>‖A‖ × ‖B‖</span></div></article>
      <article><span className="concept-number">03</span><h3>Predicting the next one</h3><p>For each unseen movie, THIRAI starts with your average rating and adjusts it by similar viewers' rating differences from their own averages, weighted by similarity. Scores are bounded from 1 to 5.</p><div className="formula formula-long">your average + <span>similarity × (their rating − their average)</span><i>‾‾‾‾‾‾‾‾‾‾‾‾‾‾‾‾‾‾‾‾‾‾‾‾‾‾‾‾‾</i><span>total similarity weight</span></div></article>
    </div>
    <section className="article-section"><p className="eyebrow">WHEN WE'RE JUST GETTING TO KNOW YOU</p><h2>Every great match starts somewhere.</h2><p>With fewer than three ratings, or no overlapping taste-mates, there isn't enough evidence for collaborative filtering. THIRAI says so clearly and shows a popularity-based fallback instead. Rate more movies and your personal recommendations take over as soon as the data supports them.</p></section>
    <Evaluation />
    <section className="article-section two-col"><div><p className="eyebrow">WHAT'S IN THE REEL</p><h2>A small, seeded collection.</h2></div><p>THIRAI ships with 52 catalog films, including Indian cinema in Tamil, Telugu, Malayalam, Hindi, Kannada, Marathi and Bengali, alongside international films. Twenty reproducible demo viewers have overlapping ratings across languages. The dataset is local and works without a TMDB key or network access for the API. Poster art is loaded from TMDB image URLs when available.</p></section>
    <section className="article-section limitations"><p className="eyebrow">THE HONEST BIT</p><h2>Useful, not magic.</h2><div className="pros-cons"><div><h3>Why it works</h3><p>Recommendations come from real rating patterns, can surface unexpected genres, and have a human-readable explanation.</p></div><div><h3>What it misses</h3><p>New viewers and rare titles have little signal. A small demo dataset means fewer taste-mates than a real streaming service. Shared taste is not the same as certainty.</p></div></div></section>
  </main>;
}

function AboutThirai() {
  return <main className="page-shell article-shell">
    <div className="page-intro"><p className="eyebrow">ABOUT THIRAI · திரை</p><h1>For the love of a <span>good story.</span></h1><p>Not another endless catalog. A more thoughtful way to find the movie that feels right.</p></div>
    <div className="article-hero about-thirai-hero"><div className="about-thirai-mark"><span className="brand-mark"><span /></span><b>திரை</b></div><div><p className="eyebrow">THE IDEA BEHIND THE SCREEN</p><h2>Less searching.<br />More feeling.</h2><p>THIRAI — Tamil for “screen” — is a movie discovery project built on a simple belief: the best recommendations come from people who love the same kinds of stories you do.</p></div></div>
    <div className="concept-grid about-values">
      <article><span className="concept-number">01 · PERSONAL</span><h3>Your taste is the signal.</h3><p>Rate a few films and THIRAI looks for viewers with similar rating patterns. Your preferences shape a recommendation, not a one-size-fits-all chart.</p></article>
      <article><span className="concept-number">02 · EXPLAINABLE</span><h3>No mystery algorithm.</h3><p>Every personal pick includes a predicted score and a plain-language explanation. If there is not enough data, THIRAI tells you and labels the popularity fallback.</p></article>
      <article><span className="concept-number">03 · APPROACHABLE</span><h3>Built to learn by doing.</h3><p>The local sample dataset, transparent evaluation, and visual AI guide make THIRAI easy to explore, demonstrate, and extend.</p></article>
    </div>
    <section className="about-cta"><p className="eyebrow">YOUR NEXT WATCH IS OUT THERE</p><h2>Let's find your kind of cinema.</h2><div><Link to="/explore" className="button button-primary">Explore the collection <ArrowRight size={15} /></Link><Link to="/about-ai" className="button button-outline">See how it works <Sparkles size={15} /></Link></div></section>
  </main>;
}

const quizQuestions = [
  { prompt: "What do you want to feel when the credits roll?", answers: [
    { label: "Like my mind just expanded", genre: "Sci-Fi" },
    { label: "A little lighter than before", genre: "Comedy" },
    { label: "Like I felt everything", genre: "Drama" },
    { label: "Still looking over my shoulder", genre: "Thriller" },
  ] },
  { prompt: "Pick the world you'd spend an evening in.", answers: [
    { label: "Somewhere beyond the stars", genre: "Sci-Fi" },
    { label: "A bright, animated universe", genre: "Animation" },
    { label: "A winding mystery", genre: "Mystery" },
    { label: "A grand adventure", genre: "Adventure" },
  ] },
  { prompt: "Your ideal movie-night energy?", answers: [
    { label: "Big laughs, no overthinking", genre: "Comedy" },
    { label: "Heart-on-sleeve romance", genre: "Romance" },
    { label: "Edge-of-my-seat suspense", genre: "Thriller" },
    { label: "Epic and otherworldly", genre: "Fantasy" },
  ] },
];

function MovieLab() {
  const [catalog, setCatalog] = useState([]);
  const [answers, setAnswers] = useState([]);
  const [quizGenre, setQuizGenre] = useState("");
  const [leftId, setLeftId] = useState("");
  const [rightId, setRightId] = useState("");
  const navigate = useNavigate();
  useEffect(() => { api("/movies?limit=50&sort=rating").then((data) => setCatalog(data.items)).catch(() => {}); }, []);
  const first = catalog.find((movie) => String(movie.movie_id) === leftId);
  const second = catalog.find((movie) => String(movie.movie_id) === rightId);
  const gems = useMemo(() => catalog.filter((movie) => movie.popularity <= 2800 && movie.vote_average >= 7.5)
    .sort((a, b) => a.popularity - b.popularity || b.vote_average - a.vote_average).slice(0, 8), [catalog]);
  function chooseAnswer(genre) {
    const updated = [...answers, genre];
    setAnswers(updated);
    if (updated.length === quizQuestions.length) {
      const counts = updated.reduce((all, item) => ({ ...all, [item]: (all[item] || 0) + 1 }), {});
      setQuizGenre(Object.entries(counts).sort((a, b) => b[1] - a[1] || a[0].localeCompare(b[0]))[0][0]);
    }
  }
  function resetQuiz() { setAnswers([]); setQuizGenre(""); }
  return <main className="page-shell movie-lab">
    <div className="page-intro"><p className="eyebrow"><Sparkles size={13} /> THE THIRAI MOVIE LAB</p><h1>Play with your <span>next watch.</span></h1><p>A tiny taste test, a couple of friendly face-offs, and films worth finding.</p></div>
    <div className="lab-grid">
      <section className="lab-panel quiz-panel"><div className="lab-panel-heading"><span className="lab-icon"><Heart size={17} /></span><div><p className="eyebrow">3 QUESTIONS · NO WRONG ANSWERS</p><h2>Your movie personality</h2></div></div>
        {quizGenre ? <div className="quiz-result"><span className="quiz-result-icon"><Sparkles /></span><p className="eyebrow">YOUR TONIGHT GENRE</p><h3>{quizGenre}</h3><p>Your answers lean {quizGenre.toLowerCase()}. Let’s find a story in that mood.</p><div className="quiz-result-actions"><button className="button button-primary button-small" onClick={() => navigate(`/explore?genre=${encodeURIComponent(quizGenre)}`)}>See your matches <ArrowRight size={14} /></button><button className="text-link" onClick={resetQuiz}>Take it again</button></div></div>
          : <div className="quiz-question"><div className="quiz-progress"><span style={{ width: `${(answers.length / quizQuestions.length) * 100}%` }} /></div><p className="quiz-step">QUESTION {answers.length + 1} OF {quizQuestions.length}</p><h3>{quizQuestions[answers.length].prompt}</h3><div className="quiz-answers">{quizQuestions[answers.length].answers.map((answer) => <button key={answer.label} onClick={() => chooseAnswer(answer.genre)}>{answer.label}<ArrowRight size={14} /></button>)}</div></div>}
      </section>
      <section className="lab-panel compare-panel"><div className="lab-panel-heading"><span className="lab-icon"><Clapperboard size={17} /></span><div><p className="eyebrow">THE FRIENDLY FACE-OFF</p><h2>Compare two films</h2></div></div><p className="compare-intro">Two contenders. One movie night. You decide.</p>
        <div className="compare-selects"><select aria-label="First film" value={leftId} onChange={(e) => setLeftId(e.target.value)}><option value="">Pick a film</option>{catalog.map((movie) => <option key={movie.movie_id} value={movie.movie_id}>{movie.title}</option>)}</select><span>VS</span><select aria-label="Second film" value={rightId} onChange={(e) => setRightId(e.target.value)}><option value="">Pick a film</option>{catalog.map((movie) => <option key={movie.movie_id} value={movie.movie_id}>{movie.title}</option>)}</select></div>
        {first && second ? <div className="compare-results">{[first, second].map((movie) => <div key={movie.movie_id} className="compare-film"><Poster movie={movie} /><div><b>{movie.title}</b><span>{movie.release_date.slice(0, 4)} · {movie.genres.slice(0, 2).join(", ")}</span><strong><Star size={13} fill="currentColor" /> {movie.vote_average.toFixed(1)} <small>community</small></strong><p>{movie.description}</p><Link to={`/movie/${movie.movie_id}`}>Movie details <ArrowRight size={13} /></Link></div></div>)}</div>
          : <div className="compare-empty"><Film size={19} /><span>Choose two films to compare their story, genres, year, and audience rating.</span></div>}
      </section>
    </div>
    <section className="content-section lab-gems"><div className="section-heading"><div><p className="eyebrow">THE HIDDEN GEM FINDER</p><h2>Quiet favorites, waiting to be found.</h2></div><span className="gems-definition">HIGHLY RATED · LESS POPULAR</span></div>
      <p className="gems-intro">These picks pair strong community ratings with lower popularity in THIRAI's catalog. A small nudge toward something you may have missed.</p>
      <div className="movie-grid explore-grid">{gems.map((movie, index) => <MovieCard key={movie.movie_id} movie={movie} index={index} compact />)}</div>
    </section>
  </main>;
}

function Evaluation() {
  const [data, setData] = useState(null);
  useEffect(() => { api("/evaluation").then(setData).catch(() => setData({ error: true })); }, []);
  return <section className="evaluation-panel"><div><p className="eyebrow">MEASURED, NOT MADE UP</p><h2>A real holdout test.</h2><p>We hide a portion of known ratings, ask the model to predict them, then compare its guesses with what viewers actually rated.</p></div>
    {data?.error ? <div className="notice-box">Evaluation is unavailable right now.</div> : data ? <div className="metric-grid">
      <div><strong>{data.rmse ?? "—"}</strong><span>RMSE <small>lower is better</small></span></div>
      <div><strong>{data.mae ?? "—"}</strong><span>MAE <small>average star error</small></span></div>
      <div><strong>{data.precision_at_5 != null ? `${Math.round(data.precision_at_5 * 100)}%` : "—"}</strong><span>Precision@5 <small>relevant picks in top 5</small></span></div>
      <div><strong>{data.test_ratings}</strong><span>Predictions tested <small>{data.users_evaluated} viewers</small></span></div>
    </div> : <div className="loading-state"><div className="spinner" /> Running the holdout...</div>}
    {data?.note && <p className="evaluation-note">{data.note} A relevant pick is a held-out rating of 4 or 5; precision uses five recommendation slots.</p>}
  </section>;
}

function AuthGate({ title }) {
  return <div className="empty-state auth-gate"><UserRound /><h3>{title}</h3><p>Sign in to make this corner of THIRAI yours.</p><Link className="button button-primary" to="/login">Sign in <ArrowRight size={15} /></Link></div>;
}

function Auth({ onAuthenticated }) {
  const [params] = useSearchParams();
  const location = useLocation();
  const navigate = useNavigate();
  const [register, setRegister] = useState(location.pathname === "/register" || params.get("mode") === "register");
  const [form, setForm] = useState({ username: "", email: "", password: "" });
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);
  async function submit(event) {
    event.preventDefault();
    setError(""); setBusy(true);
    try {
      const result = await api(`/auth/${register ? "register" : "login"}`, { method: "POST", body: JSON.stringify(form) });
      await onAuthenticated();
      navigate(result.onboarding ? "/onboarding" : "/recommendations");
    } catch (e) { setError(e.message); } finally { setBusy(false); }
  }
  return <main className="auth-page"><div className="auth-art"><div className="auth-art-glow" /><div className="auth-art-copy"><p className="eyebrow">THIRAI · திரை</p><h2>Some stories<br />just <span>get you.</span></h2><p>Find the films that feel like they found you.</p></div><span className="auth-art-caption">NOT JUST MOVIES. MOVIES THAT MATCH YOU.</span></div>
    <div className="auth-form-wrap"><Link to="/" className="auth-back"><ArrowLeft size={15} /> Back to THIRAI</Link><div className="auth-form"><p className="eyebrow">{register ? "START YOUR STORY" : "WELCOME BACK"}</p><h1>{register ? "Join the reel." : "Good to see you."}</h1><p>{register ? "A couple of details, then we'll get to know your taste." : "Your next favorite is right where you left it."}</p>
      <form onSubmit={submit}>{register && <label>Your name<input value={form.username} onChange={(e) => setForm({ ...form, username: e.target.value })} minLength="2" required placeholder="What should we call you?" /></label>}
        <label>Email address<input type="email" autoComplete="email" value={form.email} onChange={(e) => setForm({ ...form, email: e.target.value })} required placeholder="you@example.com" /></label>
        <label>Password<input type="password" autoComplete={register ? "new-password" : "current-password"} minLength={register ? 8 : undefined} value={form.password} onChange={(e) => setForm({ ...form, password: e.target.value })} required placeholder={register ? "At least 8 characters" : "Your password"} /></label>
        {error && <div className="notice-box">{error}</div>}
        <button className="button button-primary auth-submit" disabled={busy}>{busy ? "One moment..." : register ? "Create your account" : "Sign in"} <ArrowRight size={16} /></button>
      </form><p className="auth-switch">{register ? "Already found us?" : "New around here?"} <button onClick={() => { setRegister(!register); setError(""); }}>{register ? "Sign in" : "Create an account"}</button></p>
      <div className="demo-login"><Info size={14} /><span>For a demo, try <b>cinephile01@demo.thirai.app</b><br />Password: <b>thirai-demo</b></span></div>
    </div></div>
  </main>;
}

const onboardingMovies = [1, 2, 3, 4, 5, 6, 8, 10, 12, 15, 19, 20, 31, 32, 33, 36, 39, 40, 43, 47, 50, 51];
function Onboarding({ user, onRated }) {
  const navigate = useNavigate();
  const [genres, setGenres] = useState([]);
  const [movies, setMovies] = useState([]);
  const [ratings, setRatings] = useState({});
  const [step, setStep] = useState(0);
  const [error, setError] = useState("");
  useEffect(() => {
    api("/movies?limit=50").then((data) => setMovies(data.items.filter((movie) => onboardingMovies.includes(movie.movie_id))));
  }, []);
  if (!user) return <AuthGate title="Let's find your kind of cinema." />;
  async function finish() {
    if (Object.keys(ratings).length < 5) { setError("Rate at least five movies so THIRAI can start finding your people."); return; }
    try {
      await api("/profile/preferences", { method: "PUT", body: JSON.stringify({ genres }) });
      onRated();
      navigate("/recommendations");
    } catch (e) { setError(e.message); }
  }
  return <main className="page-shell onboarding-shell"><div className="onboarding-top"><Logo small /><span>YOUR THIRAI, YOUR TASTE <span>·</span> {step + 1} OF 2</span></div>
    {step === 0 ? <div className="onboarding-step"><p className="eyebrow">FIRST, THE VIBE</p><h1>What do you <span>love watching?</span></h1><p>Pick all the genres that feel like you. You can always change these later.</p><div className="genre-pills onboarding-genres">{["Action", "Comedy", "Romance", "Thriller", "Horror", "Sci-Fi", "Drama", "Animation", "Adventure", "Mystery", "Family", "Fantasy"].map((genre) => <button key={genre} className={genres.includes(genre) ? "selected" : ""} onClick={() => setGenres(genres.includes(genre) ? genres.filter((g) => g !== genre) : [...genres, genre])}>{genres.includes(genre) && <Check size={13} />}{genre}</button>)}</div><button className="button button-primary" onClick={() => setStep(1)}>Next, let's talk movies <ArrowRight size={16} /></button></div>
      : <div className="onboarding-step"><p className="eyebrow">NOW, A FEW FAMILIAR FACES</p><h1>Rate at least <span>five films.</span></h1><p>We use this to find viewers whose taste overlaps with yours. {Object.keys(ratings).length} of 5 rated.</p><div className="onboarding-movies">{movies.map((movie) => <div className="onboard-movie" key={movie.movie_id}><Poster movie={movie} /><div><b>{movie.title}</b><span>{movie.release_date.slice(0, 4)}</span><div className="onboard-stars">{[1, 2, 3, 4, 5].map((n) => <button key={n} className={n <= (ratings[movie.movie_id] || 0) ? "active" : ""} onClick={async () => { try { await api("/ratings", { method: "POST", body: JSON.stringify({ movie_id: movie.movie_id, rating: n }) }); setRatings({ ...ratings, [movie.movie_id]: n }); setError(""); } catch (e) { setError(e.message); } }} aria-label={`${movie.title}: ${n} stars`}><Star size={16} fill={n <= (ratings[movie.movie_id] || 0) ? "currentColor" : "none"} /></button>)}</div></div></div>)}</div>
        {error && <div className="notice-box">{error}</div>}<div className="onboarding-actions"><button className="text-link" onClick={() => setStep(0)}><ArrowLeft size={15} /> Back</button><button className="button button-primary" onClick={finish}>Find my matches <Sparkles size={15} /></button></div></div>}
    <p className="onboarding-foot">THIRAI GETS BETTER WITH EVERY RATING. YOURS STAY YOURS.</p>
  </main>;
}

function Footer() {
  return <footer className="site-footer"><div className="footer-main"><div><Logo /><p>A little less scrolling.<br />A lot more feeling.</p></div><div className="footer-links"><div><b>THE COLLECTION</b><Link to="/explore">Explore</Link><Link to="/recommendations">For you</Link><Link to="/watchlist">Watchlist</Link></div>  <div><b>THE STORY</b><Link to="/about-ai">How it works</Link><Link to="/about">About THIRAI</Link></div></div></div>
    <div className="footer-bottom"><span>© 2026 THIRAI · திரை</span><span>MADE FOR PEOPLE WHO LOVE A GOOD STORY.</span><a href="#top" onClick={() => window.scrollTo({ top: 0, behavior: "smooth" })}>BACK TO TOP ↑</a></div></footer>;
}

export default function App() {
  const [user, setUser] = useState(null);
  const [ready, setReady] = useState(false);
  const [refreshKey, setRefreshKey] = useState(0);
  const [toast, setToast] = useState("");
  const refreshUser = useCallback(async () => {
    try { const data = await api("/auth/me"); setUser(data.user); }
    catch { setUser(null); }
    finally { setReady(true); }
  }, []);
  useEffect(() => { refreshUser(); }, [refreshUser]);
  useEffect(() => { setRefreshKey((key) => key + 1); }, [user]);
  useEffect(() => { if (toast) { const timer = window.setTimeout(() => setToast(""), 2800); return () => clearTimeout(timer); } }, [toast]);
  async function logout() {
    try { await api("/auth/logout", { method: "POST" }); setUser(null); setToast("Signed out. See you at the next screening."); }
    catch (e) { setToast(e.message); }
  }
  function onRated() { setRefreshKey((key) => key + 1); setToast("Your rating is in. Your recommendations just got smarter."); }
  if (!ready) return <div className="boot-screen"><Logo /><div className="spinner" /><span>SETTING THE SCENE</span></div>;
  return <div id="top" className="app-shell"><Header user={user} onLogout={logout} />
    <AnimatePresence mode="wait"><Routes>
      <Route path="/" element={<Home user={user} onRated={onRated} />} />
      <Route path="/explore" element={<Explore user={user} onRated={onRated} />} />
      <Route path="/recommendations" element={<Recommendations user={user} onRated={onRated} refreshKey={refreshKey} />} />
      <Route path="/movie-lab" element={<MovieLab />} />
      <Route path="/movie/:id" element={<MovieDetail user={user} onRated={onRated} />} />
      <Route path="/watchlist" element={<Watchlist user={user} />} />
      <Route path="/profile" element={<Profile user={user} />} />
      <Route path="/about" element={<AboutThirai />} />
      <Route path="/about-ai" element={<AboutAI />} />
      <Route path="/login" element={<Auth onAuthenticated={refreshUser} />} />
      <Route path="/register" element={<Auth onAuthenticated={refreshUser} />} />
      <Route path="/onboarding" element={<Onboarding user={user} onRated={onRated} />} />
      <Route path="*" element={<main className="empty-state"><Film /><h3>That frame isn't in this reel.</h3><Link to="/" className="button button-primary">Back home</Link></main>} />
    </Routes></AnimatePresence>
    <Footer /><AnimatePresence>{toast && <motion.div className="toast" initial={{ opacity: 0, y: 15 }} animate={{ opacity: 1, y: 0 }} exit={{ opacity: 0, y: 8 }}><Check size={16} />{toast}</motion.div>}</AnimatePresence>
  </div>;
}
