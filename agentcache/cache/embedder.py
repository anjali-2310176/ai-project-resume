"""Turns text into vectors, locally.

Model choice: minishlab/potion-base-32M, a *static* embedding model. Static
means each token has a fixed vector that is looked up and averaged, with no
transformer forward pass. That matters twice here:

1. Storage. A transformer model pulls in PyTorch, roughly 1-2 GB installed.
   This model is about 128 MB and needs only NumPy. On a machine that is 91%
   full, that is the difference between the project running and not.
2. Speed. The cache only pays off if a lookup is far cheaper than the API call
   it replaces. Static embedding takes ~1ms per prompt; a transformer takes
   15-30ms on CPU. Against an 800ms API call both look fast, but the cheaper
   one leaves more headroom.

The tradeoff is quality, and it was measured rather than assumed. See
docs/architecture.md decision D8.
"""

import numpy as np

MODEL_NAME = "minishlab/potion-base-32M"
TRANSFORMER_MODEL = "BAAI/bge-small-en-v1.5"


def _normalise(vectors: np.ndarray) -> np.ndarray:
    """Scale every row to length 1.

    Once vectors are unit length, cosine similarity is just a dot product,
    which turns the whole cache search into one matrix multiply.
    """
    vectors = np.asarray(vectors, dtype=np.float32)
    norms = np.linalg.norm(vectors, axis=1, keepdims=True)
    norms[norms == 0] = 1.0  # guard against empty strings
    return vectors / norms


class Embedder:
    """Static embeddings. Fast and tiny, no PyTorch."""

    def __init__(self, model_name: str = MODEL_NAME) -> None:
        from model2vec import StaticModel

        self.model_name = model_name
        self._model = StaticModel.from_pretrained(model_name)
        self.dim = int(self._model.dim)

    def encode(self, texts: list[str]) -> np.ndarray:
        """Return unit-length vectors, one row per text.

        Vectors are normalised to length 1 so that cosine similarity becomes a
        plain dot product. That lets the whole search be one matrix multiply.
        """
        return _normalise(self._model.encode(texts))

    def encode_one(self, text: str) -> np.ndarray:
        return self.encode([text])[0]


class TransformerEmbedder:
    """A real transformer encoder, run through ONNX rather than PyTorch.

    Slower and larger than the static model, but it understands context, so it
    should handle cases the static model misses - for example connecting the
    digits in "12 * (3 + 4)" to the words "12 times the sum of 3 and 4".

    Kept behind the same interface as Embedder so the two can be swapped and
    compared without touching the cache.
    """

    def __init__(self, model_name: str = TRANSFORMER_MODEL) -> None:
        from fastembed import TextEmbedding

        self.model_name = model_name
        self._model = TextEmbedding(model_name)
        self.dim = len(next(iter(self._model.embed(["probe"]))))

    def encode(self, texts: list[str]) -> np.ndarray:
        return _normalise(np.array(list(self._model.embed(texts))))

    def encode_one(self, text: str) -> np.ndarray:
        return self.encode([text])[0]


def get_embedder(name: str = "static"):
    """Pick an embedder by short name: 'static' or 'transformer'."""
    if name == "static":
        return Embedder()
    if name == "transformer":
        return TransformerEmbedder()
    raise ValueError(f"unknown embedder '{name}'. Use 'static' or 'transformer'.")
