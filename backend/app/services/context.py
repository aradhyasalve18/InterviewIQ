"""Process-wide singletons created once at start-up (model, engine, NLP)."""
from ..interview.adaptive_engine import AdaptiveEngine

engine = AdaptiveEngine()
