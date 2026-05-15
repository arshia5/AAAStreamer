import os

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from .routers import auth, interactions, lookups, movie_links, movies, recommendations, stats, statuses, users, vectors

app = FastAPI(title="AAA Streamer API")

default_cors_origins = "http://localhost:5173,http://127.0.0.1:5173"

cors_origins = [
    origin.strip()
    for origin in os.getenv("CORS_ALLOW_ORIGINS", default_cors_origins).split(",")
    if origin.strip()
]

app.add_middleware(
    CORSMiddleware,
    allow_origins=cors_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(auth.router)
app.include_router(users.router)
app.include_router(movies.router)
for lookup_router in lookups.lookup_routers:
    app.include_router(lookup_router)
app.include_router(movie_links.router)
app.include_router(interactions.router)
app.include_router(statuses.router)
app.include_router(vectors.router)
app.include_router(recommendations.router)
app.include_router(stats.router)
