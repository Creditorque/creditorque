"""Vercel entry point: one FastAPI app serves every path (vercel.json rewrites to it)."""

from context_layer import config
from context_layer.app import create_app
from context_layer.store import Store

app = create_app(Store(config.load()))
